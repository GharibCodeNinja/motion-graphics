"""Ground-truth test of extract_audio.py.

    python scripts/selftest_audio.py

Builds a 14 s synthetic soundtrack: a pad, a kick on every beat and hats on every eighth (120 BPM) as the "music", and four
planted "sound effects" at known times: a whoosh (2.0 to 3.1 s), a click (5.3 s), a boom on a picture cut (8.0 s) and a chime
(11.1 s). Runs the extractor and checks that each planted effect is found with a plausible role, that the boom is marked as
sitting on the cut, and that the rhythm section is not reported as sound effects. Cleans up after itself.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import wave

import numpy as np

from common import RAW, ROOT

SR = 44100
ID = "_selftest-audio"


def synth() -> np.ndarray:
    rng = np.random.default_rng(3)
    n = SR * 14
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in (110.0, 164.8, 220.0, 329.6):                                  # A minor pad with a slow tremolo
        x += 0.05 * np.sin(2 * np.pi * f * t) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.25 * t))
    def add(sig, at):
        i = int(at * SR)
        x[i: i + len(sig)] += sig[: max(0, n - i)]
    kt = np.arange(int(0.18 * SR)) / SR
    kick = 0.55 * np.sin(2 * np.pi * (50 * kt + 90 * (1 - np.exp(-kt * 30)) / 30)) * np.exp(-kt * 22)
    hat = 0.10 * np.diff(rng.standard_normal(int(0.03 * SR) + 1)) * np.exp(-np.arange(int(0.03 * SR)) / (0.006 * SR))
    for b in np.arange(0, 14, 0.5):
        add(kick, b)
    for b in np.arange(0.25, 14, 0.5):
        add(hat, b)
    # planted effects
    wt = np.arange(int(1.1 * SR)) / SR
    noise = rng.standard_normal(len(wt))
    spec = np.fft.rfft(noise)
    fr = np.fft.rfftfreq(len(wt), 1 / SR)
    spec *= ((fr > 800) & (fr < 9000))
    band = np.fft.irfft(spec, len(wt))
    env = np.sin(np.pi * np.clip(wt / 1.1, 0, 1)) ** 2
    add(0.9 * band / np.abs(band).max() * env * 0.5, 2.0)                        # whoosh
    add(0.35 * np.diff(rng.standard_normal(int(0.012 * SR) + 1)) * np.exp(-np.arange(int(0.012 * SR)) / (0.003 * SR)) * 6, 5.3)   # click
    bt = np.arange(int(0.8 * SR)) / SR
    add(0.7 * np.sin(2 * np.pi * (60 * bt)) * np.exp(-bt * 6) + 0.25 * rng.standard_normal(len(bt)) * np.exp(-bt * 40), 8.0)       # boom
    ct = np.arange(int(1.3 * SR)) / SR
    add(0.30 * (np.sin(2 * np.pi * 880 * ct) + 0.5 * np.sin(2 * np.pi * 1320 * ct)) * np.exp(-ct * 3.2), 11.1)                       # chime
    return x / max(1.0, np.abs(x).max() / 0.9)


def main() -> None:
    d = RAW / ID
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    pcm = (synth() * 32767).astype("<i2")
    with wave.open(str(d / "s.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR), w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=320x180:r=30:d=14", "-i", str(d / "s.wav"), "-shortest", "-c:v", "libx264", "-c:a", "aac", str(d / "video.mp4")], check=True)
    (d / "measurements.json").write_text(json.dumps({"cuts": [8.0], "audio": {"bpm_estimate": 120, "bpm_confidence": 0.6, "onset_count": 50}}))
    (d / "motion.json").write_text(json.dumps({"bursts": []}))
    from extract_audio import MUSIC_REFS, SFX_REFS, extract_audio
    entry = extract_audio(ID, force=True)
    sfx = [e for e in json.loads((SFX_REFS / "catalog.json").read_text())["effects"] if e["ref_id"] == ID]
    truth = [("whoosh", 2.0, 3.1, {"whoosh", "riser"}), ("click", 5.3, 5.33, {"click", "pop", "glitch"}), ("boom", 8.0, 8.8, {"impact", "bass"}), ("chime", 11.1, 12.4, {"sparkle", "notify"})]
    fails = []
    for name, a, b, roles in truth:
        hit = [e for e in sfx if a - 0.15 <= e["t_in_source"] <= b + 0.15]
        if not hit:
            fails.append(f"{name}: not found")
            print(f"FAIL {name} not found")
            continue
        e = max(hit, key=lambda e: e["snr_db"])
        ok_role = e["role"] in roles
        ok_sync = (name != "boom") or e.get("sync") == "cut"
        print(("PASS " if ok_role and ok_sync else "FAIL ") + f"{name}: found at {e['t_in_source']:.2f}s as '{e['role']}' (snr {e['snr_db']} dB, sync {e.get('sync')})")
        if not ok_role:
            fails.append(f"{name}: role {e['role']}")
        if not ok_sync:
            fails.append(f"{name}: not marked as on the cut")
    extra = [e for e in sfx if not any(a - 0.15 <= e["t_in_source"] <= b + 0.15 for _, a, b, _ in truth)]
    print(("PASS " if len(extra) <= 3 else "FAIL ") + f"false positives from the rhythm section: {len(extra)} (limit 3) {[round(e['t_in_source'], 2) for e in extra]}")
    if len(extra) > 3:
        fails.append("too many false positives")
    ok_tempo = entry.get("bpm") and abs(entry["bpm"] - 120) <= 4 or abs((entry.get("bpm") or 0) * 2 - 120) <= 4 or abs((entry.get("bpm") or 0) / 2 - 120) <= 4
    print(("PASS " if ok_tempo else "FAIL ") + f"tempo {entry.get('bpm')} (truth 120, half/double allowed), key {entry.get('key')} (truth A minor)")
    if not ok_tempo:
        fails.append("tempo")
    # clean up everything this test created
    shutil.rmtree(d, ignore_errors=True)
    for cat_path, key in ((MUSIC_REFS / "catalog.json", "tracks"), (SFX_REFS / "catalog.json", "effects")):
        cat = json.loads(cat_path.read_text())
        cat[key] = [r for r in cat[key] if not str(r.get("id", "")).startswith(ID) and r.get("ref_id") != ID]
        cat_path.write_text(json.dumps(cat, indent=1, ensure_ascii=False))
    for f in list((MUSIC_REFS / "files").glob(f"{ID}*")) + list((SFX_REFS / "files").glob(f"{ID}*")):
        f.unlink()
    print("\nAUDIO SELFTEST", "PASSED" if not fails else f"FAILED: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
