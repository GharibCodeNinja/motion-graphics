"""Extract and classify the music and the sound effects of a reference video.

    python scripts/extract_audio.py <ref-id> [--force]      one reference (also runs inside ingest.py)
    python scripts/extract_audio.py --all [--force]         every raw/<ref-id>/ that has a video

What it writes (heavy files are git-ignored, the two catalogs are committed):
  raw/<ref>/audio/full.wav                 the whole soundtrack
  music/refs/files/<ref>.mp3               the soundtrack (the "reference music")
  music/refs/files/<ref>-bed.mp3           an estimate of the music with the detected sound effects taken out
  music/refs/catalog.json                  classification: tempo, key and mode, energy, mood tags, build/drop, closest licensed tracks
  sfx/refs/files/<ref>-NN.wav              each extracted sound effect (cleaned: the music under it is subtracted) and -raw.wav (untouched)
  sfx/refs/catalog.json                    role, timing, which picture event it sits on, quality, closest licensed effects

How it works, in plain terms:
  1. Music estimate: for every frequency, the median over a 0.9 s window. What is sustained or repeats often (pads, bass,
     steady rhythm) survives the median; short events do not. Mix minus that estimate is the "residual".
  2. Sound effects: events in the residual (broadband bursts, swishes, clicks, booms). Events that belong to the rhythm
     section (many similar hits on the beat grid) are music and are dropped; the others are candidates, ranked by how well
     they stand out of the music and whether they land on a cut or a motion burst of the picture.
  3. Speech: if the video has a voice, a source-separation model is needed to get the music out cleanly. If `demucs` is
     installed in the venv it is used automatically; otherwise only the non-speech parts are analysed and the entry is
     marked low-confidence.

Licence: music and effects taken from other people's videos are almost always copyrighted. They are kept locally as
REFERENCE material (to study, to match against, to hear what a style sounds like) and are never used by the video flow
unless you opt in; every entry lists the closest licensed (Mixkit) alternatives.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

from audio_features import decode, istft, music_features, stft, time_median_background
from common import RAW, ROOT, ref_dir, video_path

MUSIC_REFS = ROOT / "music" / "refs"
SFX_REFS = ROOT / "sfx" / "refs"
SR = 44100
NFFT, HOP = 2048, 512
DT = HOP / SR
LICENSE_NOTE = ("Taken from a third-party video: treat as copyrighted reference material. Do not publish or redistribute; "
                "use the licensed matches listed in 'similar_licensed' for real videos.")
MAX_SFX = 14


# ------------------------------------------------------------------ small helpers
def write_wav(path: Path, x: np.ndarray, sr: int = SR) -> None:
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def to_mp3(src: Path, dst: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-b:a", "192k", str(dst)], check=True)


def read_json(p: Path):
    return json.loads(p.read_text()) if p.exists() else {}


def lufs_of(path: Path) -> float | None:
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-filter_complex", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    import re
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def have_demucs() -> bool:
    import importlib.util
    return importlib.util.find_spec("demucs") is not None


def demucs_music(wav: Path, out_dir: Path) -> np.ndarray | None:
    """Music without the voice using demucs (if installed). Returns mono 44.1 kHz audio or None."""
    r = subprocess.run([sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals", "-o", str(out_dir), str(wav)], capture_output=True, text=True)
    stem = next(out_dir.glob("**/no_vocals.wav"), None)
    if r.returncode != 0 or stem is None:
        return None
    return decode(str(stem), None, SR)


# ------------------------------------------------------------------ sound-effect detection
def band_ratio(R: np.ndarray, bg: np.ndarray, freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    sel = (freqs >= lo) & (freqs <= hi)
    return R[:, sel].sum(1) / (bg[:, sel].sum(1) + 1e-3 * R[:, sel].sum(1).max() + 1e-9)


def regions_of(env: np.ndarray, thr: float, gap: int) -> list[tuple[int, int, int]]:
    above = env > thr
    out, i, n = [], 0, len(env)
    while i < n:
        if not above[i]:
            i += 1
            continue
        j = i
        last = i
        while j < n and (above[j] or j - last <= gap):
            if above[j]:
                last = j
            j += 1
        a, b = i, last + 1
        pk = a + int(np.argmax(env[a:b]))
        lo = 0.22 * env[pk]
        while a > 0 and env[a - 1] > lo and pk - a < 60:
            a -= 1
        while b < n and env[b] > lo and b - pk < 260:
            b += 1
        out.append((a, b, pk))
        i = b
    return out


def band_signature(R: np.ndarray, a: int, b: int, freqs: np.ndarray) -> np.ndarray:
    edges = [40, 120, 300, 700, 1500, 3000, 6000, 12000, 20000]
    v = np.array([R[a:b][:, (freqs >= lo) & (freqs < hi)].sum() for lo, hi in zip(edges[:-1], edges[1:])])
    v = np.log1p(v)
    return v / (np.linalg.norm(v) + 1e-9)


def rhythm_flags(events: list[dict], bpm: float | None) -> None:
    """Mark the events that belong to the rhythm section.

    Events with a similar spectrum form a cluster (all the kicks, all the hats). A cluster of at least four is a rhythm
    instrument when its members line up on a beat subdivision: the phases of the members on that grid cluster tightly
    (coherence of at least 0.85); the coarsest grid that does so is used. Inside such a cluster an event is rhythm only if it
    sits on the grid itself (within 35 ms), so an off-grid click that looks like a hat stays a sound-effect candidate."""
    for e in events:
        e["rhythm"], e["repeats"], e["group_size"], e["cluster"] = False, 0, 1, -1
    if len(events) < 4:
        return
    clusters: list[list[int]] = []
    reps: list[int] = []
    for i, e in enumerate(events):
        for g, r in enumerate(reps):
            if float(events[r]["sig"] @ e["sig"]) > 0.9:
                clusters[g].append(i)
                events[i]["cluster"] = g
                break
        else:
            reps.append(i)
            clusters.append([i])
            events[i]["cluster"] = len(reps) - 1
    if not bpm:
        for idx in clusters:
            for i in idx:
                events[i]["group_size"] = len(idx)
        return
    P = 60.0 / bpm
    bases = [2 * P, P, P / 2, P / 3, P / 4]
    span = max(e["t"] for e in events) - min(e["t"] for e in events) + 1e-6
    for idx in clusters:
        for i in idx:
            events[i]["group_size"] = len(idx)
        if len(idx) < 4:
            continue
        t = np.array([events[i]["t"] for i in idx])
        for b in bases:
            mean = np.exp(2j * np.pi * t / b).mean()                  # unweighted, so one loud member cannot drag the grid
            coverage = len(idx) / max(1.0, span / b)                   # how many of the grid slots this sound fills
            if abs(mean) >= 0.85 and coverage >= 0.4:
                center = (np.angle(mean) / (2 * np.pi)) * b
                for i in idx:
                    d = (events[i]["t"] - center) % b
                    d = min(d, b - d)
                    events[i]["repeats"] = len(idx) - 1
                    events[i]["rhythm"] = bool(d < 0.035)
                break


def role_of(f: dict) -> str:
    dur, flat, f0, clar = f.get("dur_s", 0), f.get("flatness", 0), f.get("f0"), f.get("clarity", 0)
    lo, hi, bright, peak, tail = f.get("low_ratio", 0), f.get("high_ratio", 0), f.get("bright", 0), f.get("peak_s", 0), f.get("tail_s", 0)
    if lo > 0.5 or (f0 and f0 < 180 and lo > 0.3):          # deep and short = a boom; deep and long = a bass hit (checked before "tonal")
        return "bass" if dur > 1.2 else "impact"
    if f0 and clar >= 0.7 and dur <= 3.0:
        return "sparkle" if bright > 2200 else "notify"
    if dur >= 1.2 and peak > 0.7 * dur and flat > 0.02:
        return "riser"
    if dur >= 0.3 and flat > 0.05:
        return "whoosh"
    if dur < 0.3 and hi > 0.35:
        return "click"
    if dur < 0.45 and bright < 2200:
        return "pop"
    if flat > 0.2 and dur < 1.0:
        return "glitch"
    return "other"


# ------------------------------------------------------------------ the main routine
def extract_audio(ref_id: str, force: bool = False) -> dict:
    d = ref_dir(ref_id)
    out = d / "audio"
    cat_m = read_json(MUSIC_REFS / "catalog.json") or {"license": LICENSE_NOTE, "tracks": []}
    if not force and any(t["id"] == ref_id for t in cat_m["tracks"]):
        print(f"[audio] {ref_id}: already extracted (use --force to redo)")
        return next(t for t in cat_m["tracks"] if t["id"] == ref_id)
    out.mkdir(exist_ok=True)
    (MUSIC_REFS / "files").mkdir(parents=True, exist_ok=True)
    (SFX_REFS / "files").mkdir(parents=True, exist_ok=True)

    vid = video_path(ref_id)
    has_audio = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(vid)], capture_output=True, text=True).stdout.strip()
    if not has_audio:
        print(f"[audio] {ref_id}: no audio stream")
        return {}
    full_wav = out / "full.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-vn", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", str(full_wav)], check=True)
    meas, tr = read_json(d / "measurements.json"), read_json(d / "transcript.json")
    x = decode(str(full_wav), 150, SR)
    dur = len(x) / SR
    speech = [(s["start"], s["end"]) for s in tr.get("segments", [])] if tr.get("text") else []
    speech_s = sum(b - a for a, b in speech)

    # ---- music used for classification
    separation, music_x, music_conf = "none", x, "high"
    if speech_s > 0.5:
        if have_demucs():
            mx = demucs_music(full_wav, out / "demucs")
            if mx is not None:
                separation, music_x = "demucs", mx
            else:
                separation = "demucs-failed"
        if separation != "demucs":
            keep = np.ones(len(x), bool)
            for a, b in speech:
                keep[int(max(0, a - 0.2) * SR): int((b + 0.2) * SR)] = False
            music_x = x[keep]
            music_conf = "low" if len(music_x) / SR >= 4 else "none"
            separation = "speech-gaps-only"
    elif speech:
        separation = "none"

    # ---- sound-effect events
    X = stft(x, NFFT, HOP)
    mag = np.abs(X)
    freqs = np.fft.rfftfreq(NFFT, 1 / SR)
    bg = time_median_background(mag, round(0.9 / DT))
    R = np.maximum(mag - bg, 0)
    r_hi, r_mid, r_lo = band_ratio(R, bg, freqs, 1200, 16000), band_ratio(R, bg, freqs, 300, 1200), band_ratio(R, bg, freqs, 40, 220)
    sm = lambda v: np.convolve(v, np.ones(3) / 3, mode="same")
    events: list[dict] = []
    for env, name, floor in ((sm(r_hi), "air", 1.0), (sm(r_mid), "mid", 1.6), (sm(r_lo), "low", 2.2)):
        med = float(np.median(env))
        mad = float(np.median(np.abs(env - med))) * 1.4826
        thr = max(floor, med + 5 * mad)
        for a, b, pk in regions_of(env, thr, gap=int(0.06 / DT)):
            if (b - a) * DT < 0.03 or (b - a) * DT > 3.2:
                continue
            events.append({"a": a, "b": b, "pk": pk, "band": name, "strength": float(env[pk]), "t": pk * DT, "sig": band_signature(R, a, b, freqs)})
    # merge events of different bands that overlap in time (keep the stronger)
    events.sort(key=lambda e: e["a"])
    merged: list[dict] = []
    for e in events:
        if merged and e["a"] <= merged[-1]["b"] and abs(e["t"] - merged[-1]["t"]) < 0.12:
            if e["strength"] > merged[-1]["strength"]:
                e["a"], e["b"] = min(e["a"], merged[-1]["a"]), max(e["b"], merged[-1]["b"])
                merged[-1] = e
            else:
                merged[-1]["a"], merged[-1]["b"] = min(e["a"], merged[-1]["a"]), max(e["b"], merged[-1]["b"])
        else:
            merged.append(e)
    events = [e for e in merged if not any(a - 0.1 <= e["t"] <= b + 0.1 for a, b in speech)]
    bpm_guess = meas.get("audio", {}).get("bpm_estimate")
    if not bpm_guess:
        from audio_features import tempo_of
        bpm_guess = tempo_of(mag, DT)[0]
    rhythm_flags(events, bpm_guess)
    if os.environ.get("AUDIO_DEBUG"):
        for e in events:
            print(f"[audio:debug] ev t={e['t']:.3f} {e['band']:4} str {e['strength']:5.1f} rhythm {e['rhythm']!s:5} cluster {e['group_size']}")
        print(f"[audio:debug] events after merge {len(events)}; rhythm {sum(e['rhythm'] for e in events)}; groups {len({e['group'] for e in events})}")

    # ---- visual events to compare with
    cuts = meas.get("cuts", [])
    bursts = [b["start"] for b in read_json(d / "motion.json").get("bursts", [])]
    for e in events:
        def near(ts):
            if not ts:
                return None
            j = int(np.argmin([abs(t - e["t"]) for t in ts]))
            return round(e["t"] - ts[j], 3) if abs(e["t"] - ts[j]) <= 0.12 else None
        cd, bd = near(cuts), near(bursts)
        e["sync"] = "cut" if cd is not None else ("motion" if bd is not None else None)
        e["sync_delta_s"] = cd if cd is not None else bd
        seg = R[e["a"]: e["b"]].sum()
        e["snr_db"] = round(float(10 * np.log10(seg / (bg[e["a"]: e["b"]].sum() + 1e-9) + 1e-9)), 1)   # how far it stands out of the music
    # a hit that lands on a cut or a motion burst is kept even when it sits on the beat grid (a designed accent), marked as such
    cand = [e for e in events if e["sync"] or not e.get("rhythm")]
    # a sound that repeats 8 or more times (a groove, or a typing / pop series) is stored once, as a representative of its series;
    # members that land on a cut or a motion burst are kept individually
    by_cluster: dict[int, list[dict]] = {}
    for e in cand:
        by_cluster.setdefault(e["cluster"], []).append(e)
    cand = []
    for cl, members in by_cluster.items():
        size = members[0]["group_size"]
        if size < 8:
            cand += members
            continue
        synced = [m for m in members if m["sync"]]
        free = [m for m in members if not m["sync"]]
        cand += synced
        if free:
            rep_e = max(free, key=lambda m: m["snr_db"])
            rep_e["series_count"] = size
            cand.append(rep_e)
    for e in cand:
        e["score"] = (min(e["snr_db"], 12) / 6 + (2.0 if e["sync"] == "cut" else 1.2 if e["sync"] else 0.0) + (0.6 if e["band"] == "air" else 0.0)
                      - (0.5 if e.get("group_size", 1) >= 3 else 0.0) - (0.8 if e.get("rhythm") else 0.0))
    cand.sort(key=lambda e: -e["score"])
    picked: list[dict] = []
    for e in cand:                                          # non-maximum suppression: one sound = one event (no fragments, no second band of the same hit)
        if e["t"] > dur - 0.15:
            continue
        if any(e["a"] * DT - 0.05 <= p["t"] <= e["b"] * DT + 0.05 or p["a"] * DT - 0.05 <= e["t"] <= p["b"] * DT + 0.05 or abs(e["t"] - p["t"]) < 0.3 for p in picked):
            continue
        picked.append(e)
    kept = sorted(picked[:MAX_SFX], key=lambda e: e["t"])
    if os.environ.get("AUDIO_DEBUG"):
        for e in sorted(cand, key=lambda e: e["t"])[:40]:
            print(f"[audio:debug] cand t={e['t']:.2f} a={e['a'] * DT:.2f} b={e['b'] * DT:.2f} {e['band']:4} snr {e['snr_db']:5.1f} score {e['score']:.2f} rhythm {e.get('rhythm')} grp {e.get('group_size')} {'PICKED' if e in picked else ''}")

    # ---- cut the clips (cleaned and raw) and classify them
    from sfx_kit import analyse as analyse_sfx
    sfx_entries = []
    for n, e in enumerate(kept, 1):
        a, b = max(0, e["a"] - 3), min(len(X), e["b"] + int(0.12 / DT))
        Y = np.maximum(mag[a:b] - 1.0 * bg[a:b], 0.06 * mag[a:b]) * np.exp(1j * np.angle(X[a:b]))
        y = istft(Y, NFFT, HOP)
        start_s = max(0.0, (e["a"] - a) * DT - 0.02)
        y = y[int(start_s * SR): int(start_s * SR) + int(min(3.6, (e["b"] - e["a"]) * DT + 0.2) * SR)]
        raw0 = max(0, int((e["a"] * HOP - 0.03 * SR)))
        raw = x[raw0: raw0 + len(y)]
        if len(y) < 0.05 * SR:
            continue
        fade = np.ones(len(y))
        fi, fo = int(0.004 * SR), min(len(y) // 3, int(0.04 * SR))
        fade[:fi] = np.linspace(0, 1, fi)
        fade[-fo:] = np.linspace(1, 0, fo)
        y = y * fade
        gain = 0.7 / (np.abs(y).max() + 1e-9)
        sid = f"{ref_id}-{n:02d}"
        wav = SFX_REFS / "files" / f"{sid}.wav"
        write_wav(wav, y * gain)
        write_wav(SFX_REFS / "files" / f"{sid}-raw.wav", raw * (0.7 / (np.abs(raw).max() + 1e-9)))
        f = analyse_sfx(wav)
        if not f:
            if os.environ.get("AUDIO_DEBUG"):
                print(f"[audio:debug] clip {sid} rejected by analysis (len {len(y) / SR:.2f}s, peak {np.abs(y).max():.3f})")
            continue
        role = role_of(f)
        sfx_entries.append({"id": sid, "title": f"{ref_id} {e['t']:.2f}s {role}", "foley": False, "role": role, "file": f"sfx/refs/files/{sid}.wav",
                            "file_raw": f"sfx/refs/files/{sid}-raw.wav", **f, "source": "reference", "ref_id": ref_id, "t_in_source": round(e["t"], 3),
                            "band": e["band"], "sync": e["sync"], "sync_delta_s": e["sync_delta_s"], "snr_db": e["snr_db"],
                            "quality": "clean" if e["snr_db"] >= 6 else "mixed", "confidence": "high" if e["sync"] and e["snr_db"] >= 4 else "medium",
                            "on_beat_grid": bool(e.get("rhythm")), "series_count": e.get("series_count"),
                            "license": "reference-only"})
        e["kept_id"] = sid

    # ---- music bed estimate: the mix with the detected sound effects removed
    bed_x = None
    if separation == "demucs":
        bed_x = music_x
    elif speech_s <= 0.5:
        Xb = X.copy()
        for e in picked[:MAX_SFX]:
            a, b = max(0, e["a"] - 3), min(len(X), e["b"] + int(0.12 / DT))
            capped = np.minimum(mag[a:b], bg[a:b] * 1.15 + 1e-6)
            Xb[a:b] = capped * np.exp(1j * np.angle(X[a:b]))
        bed_x = istft(Xb, NFFT, HOP, length=len(x))
    music_mp3 = MUSIC_REFS / "files" / f"{ref_id}.mp3"
    to_mp3(full_wav, music_mp3)
    bed_path = None
    if bed_x is not None:
        bw = out / "bed.wav"
        write_wav(bw, bed_x * min(1.0, 0.9 / (np.abs(bed_x).max() + 1e-9)))
        bed_path = MUSIC_REFS / "files" / f"{ref_id}-bed.mp3"
        to_mp3(bw, bed_path)

    # ---- classify the music
    ft = {}
    if music_conf != "none":
        from audio_features import SR as ASR
        mono22 = decode(str(bed_path or music_mp3), 120, ASR) if (bed_path or separation != "speech-gaps-only") else None
        if separation == "speech-gaps-only":
            idx = np.arange(0, len(music_x), 2)             # 44.1 kHz -> 22.05 kHz by decimation (fine for tempo and tone colour)
            mono22 = music_x[idx][: int(150 * ASR)]
        ft = music_features(mono22, ASR) if mono22 is not None else {}
    onset_density = float(meas.get("audio", {}).get("onset_count", 0)) / max(dur, 1.0)
    lufs = lufs_of(full_wav)
    bpm, conf = ft.get("bpm"), ft.get("bpm_confidence") or 0
    mb, mc = meas.get("audio", {}).get("bpm_estimate"), meas.get("audio", {}).get("bpm_confidence", 0)
    if mb and (bpm is None or mc >= conf - 0.05):          # the earlier onset-interval estimate, when it is the more confident of the two
        bpm, conf = mb, mc
    bpm_raw = bpm
    while bpm and bpm > 180:                              # the tempo window cannot tell 100 from 200: report the slower reading, keep the raw one
        bpm = int(round(bpm / 2))
    rms = ft.get("rms_db", -30)
    energy = int(round(1 + 9 * (0.4 * np.clip((rms + 30) / 20, 0, 1) + 0.3 * np.clip((bpm or 90) / 160, 0, 1) + 0.3 * np.clip(onset_density / 4, 0, 1))))
    tags: list[str] = []
    if bpm:
        tags.append("slow" if bpm < 85 else "mid-tempo" if bpm < 110 else "upbeat" if bpm < 130 else "fast")
    if ft.get("mode"):
        tags.append(ft["mode"])
    if ft.get("low_ratio", 0) > 0.45:
        tags.append("bass-heavy")
    elif ft.get("low_ratio", 1) < 0.12:
        tags.append("light low end")
    if ft.get("centroid_hz", 0) > 3200:
        tags.append("bright")
    elif ft.get("centroid_hz", 9999) < 1500:
        tags.append("warm")
    beat = conf >= 0.3
    tags.append("beat-driven" if beat else "ambient / free-time")
    if beat and energy >= 5 and 95 <= (bpm or 0) <= 150:
        tags.append("driving")
    if ft.get("dynamics_db", 0) > 18:
        tags.append("dynamic")
    if ft.get("has_build"):
        tags.append("build-up and drop")
    mode, cen = ft.get("mode"), ft.get("centroid_hz", 2500)
    mood = ("tense" if mode == "minor" and (bpm or 0) >= 120 else "moody" if mode == "minor" else "uplifting" if mode == "major" and (bpm or 0) >= 105
            else "calm" if mode == "major" else "neutral")
    sync_cuts = meas.get("audio", {}).get("cuts_with_sound_within_0.1s")

    entry = {"id": ref_id, "title": read_json(d / "source_meta.json").get("title"), "source": (d / "source.txt").read_text().splitlines()[0] if (d / "source.txt").exists() else None,
             "duration_s": round(dur, 2), "has_speech": speech_s > 0.5, "speech_pct": round(100 * speech_s / max(dur, 1), 0), "separation": separation,
             "music_confidence": music_conf, "bpm": bpm, "bpm_raw": bpm_raw, "bpm_confidence": round(conf, 2), "key": ft.get("key"), "mode": mode, "key_confidence": ft.get("key_confidence"),
             "centroid_hz": ft.get("centroid_hz"), "low_ratio": ft.get("low_ratio"), "high_ratio": ft.get("high_ratio"), "flatness": ft.get("flatness"),
             "dynamics_db": ft.get("dynamics_db"), "lufs": lufs, "energy": energy, "mood": mood, "tags": tags, "drop_s": ft.get("drop_s"), "has_build": ft.get("has_build", False),
             "onset_density_per_s": round(onset_density, 2), "cuts_on_sound": sync_cuts, "sfx_ids": [s["id"] for s in sfx_entries],
             "files": {"mix": f"music/refs/files/{ref_id}.mp3", "bed_estimate": f"music/refs/files/{ref_id}-bed.mp3" if bed_path else None},
             "style_id": None, "niche_ids": [], "license": "reference-only", "license_note": LICENSE_NOTE}
    try:
        from music_kit import match_licensed
        entry["similar_licensed"] = match_licensed(entry)
    except Exception as ex:                                     # the licensed catalog may not exist yet
        entry["similar_licensed"] = []
        print(f"[audio] (no licensed matches: {ex})")
    try:
        from sfx_kit import match_licensed as sfx_match
        for s in sfx_entries:
            s["similar_licensed"] = sfx_match(s)
    except Exception as ex:
        print(f"[audio] (no licensed sfx matches: {ex})")

    cat_m["tracks"] = [t for t in cat_m["tracks"] if t["id"] != ref_id] + [entry]
    cat_m["tracks"].sort(key=lambda t: t["id"])
    cat_m["license"] = LICENSE_NOTE
    (MUSIC_REFS / "catalog.json").write_text(json.dumps(cat_m, indent=1, ensure_ascii=False))
    cat_s = read_json(SFX_REFS / "catalog.json") or {"license": LICENSE_NOTE, "effects": []}
    cat_s["effects"] = [e for e in cat_s["effects"] if e.get("ref_id") != ref_id] + sfx_entries
    cat_s["effects"].sort(key=lambda e: e["id"])
    cat_s["license"] = LICENSE_NOTE
    (SFX_REFS / "catalog.json").write_text(json.dumps(cat_s, indent=1, ensure_ascii=False))
    (out / "audio.json").write_text(json.dumps({"music": entry, "sfx": [{k: v for k, v in s.items() if k != "similar_licensed"} for s in sfx_entries]}, indent=1, ensure_ascii=False))
    if separation == "demucs":
        shutil.rmtree(out / "demucs", ignore_errors=True)
    rolecount = {}
    for s in sfx_entries:
        rolecount[s["role"]] = rolecount.get(s["role"], 0) + 1
    print(f"[audio] {ref_id}: {dur:.1f}s, music {entry['bpm']} BPM {entry['key'] or 'key ?'}, energy {energy}, {mood}, tags {tags}; separation={separation} ({music_conf} confidence); "
          f"{len(sfx_entries)} sound effects {rolecount}")
    return entry


def link_ref(ref_id: str, style_id: str, niche_ids: list[str]) -> None:
    """Called from register_ref.py: attach the reference's style and niches to its music entry."""
    p = MUSIC_REFS / "catalog.json"
    cat = read_json(p)
    for t in cat.get("tracks", []):
        if t["id"] == ref_id:
            t["style_id"], t["niche_ids"] = style_id, niche_ids
    if cat:
        p.write_text(json.dumps(cat, indent=1, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ref_id", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.all:
        for d in sorted(RAW.glob("*/video.mp4")):
            if d.parent.name.startswith("ref-typo"):
                continue
            extract_audio(d.parent.name, a.force)
    elif a.ref_id:
        extract_audio(a.ref_id, a.force)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
