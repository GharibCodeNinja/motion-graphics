"""Mix music, sound effects and (optionally) a voiceover into ONE finished audio file for the composition.

    python scripts/mixdown.py <project-dir> [--target-lufs -14]

Reads <project>/audio.json:
    {"duration_s": 15,
     "music": {"file": "assets/audio/track.mp3", "start": 11.027, "gain_db": "auto"},   # start = where to enter the file
     "voiceover": {"file": "assets/audio/vo.wav", "start": 0.0, "gain_db": 0}}        # optional
and <project>/sfx_plan.json (from sfx_plan.py). Writes <project>/assets/audio/mix.wav and mix_audio.html
(the single <audio> tag to put in the composition; do not also include sfx_audio.html).

Why one file: layering many clips inside the renderer can clip the sum (HyperFrames refuses to render a mix
whose true peak stays above -1 dBFS) and cannot duck. Here every effect is placed on an exact sample, the music
dips under effects and voiceover (sidechain compression), the result is loudness-normalised in two passes and
limited, so the render gets a clean file.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 48000
DUCK_KINDS = {"slam", "drop", "bass", "glitch", "transition"}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg failed:\n" + r.stderr[-1500:])
    return r


def build_graph(spec: dict, plan: list[dict], proj: Path, dur: float) -> tuple[list[str], str]:
    inputs, chains, sfx_labels = [], [], []
    idx = 0
    music = spec.get("music")
    vo = spec.get("voiceover")
    if music:
        inputs += ["-i", str(proj / music["file"])]
        m = idx
        idx += 1
        chains.append(f"[{m}:a]atrim=start={music['start']}:duration={dur},asetpts=PTS-STARTPTS,aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo,"
                      f"volume={music.get('gain_db', 0)}dB,afade=t=in:st=0:d=0.03,afade=t=out:st={max(0, dur - 1.2)}:d=1.2[mus]")
    for i, e in enumerate(plan):
        inputs += ["-i", str(proj / "assets" / "sfx" / Path(e["file"]).name)]
        a = idx
        idx += 1
        d = int(round(e["start"] * SR))
        r = 2 ** (float(e.get("pitch_st", 0.0)) / 12)
        tempo, stages = 1 / r, []
        while tempo < 0.5:                                    # atempo accepts 0.5 to 100 per stage; chain stages for shifts beyond an octave
            stages.append("atempo=0.5")
            tempo /= 0.5
        stages.append(f"atempo={tempo:.5f}")
        pitch = f"asetrate={SR * r:.2f},aresample={SR}," + ",".join(stages) + "," if abs(r - 1) > 0.004 else ""
        pan = float(e.get("pan", 0.0))
        gl, gr = math.cos((pan + 1) * math.pi / 4) * math.sqrt(2), math.sin((pan + 1) * math.pi / 4) * math.sqrt(2)   # constant-power pan (1 at centre)
        panf = f"pan=stereo|c0={gl:.4f}*c0|c1={gr:.4f}*c1," if abs(pan) > 0.02 else ""
        chains.append(f"[{a}:a]atrim=start={e['media_start']}:duration={e['duration']},asetpts=PTS-STARTPTS,aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo,"
                      f"{pitch}{panf}volume={e['gain']:.4f},afade=t=out:st={max(0, e['duration'] - 0.05):.3f}:d=0.05,adelay={d}S|{d}S"
                      + (f",asplit=2[s{i}][k{i}]" if (e["kind"] in DUCK_KINDS and not e.get("layer")) else f"[s{i}]"))
        sfx_labels.append(f"[s{i}]")
    if vo:
        inputs += ["-i", str(proj / vo["file"])]
        v = idx
        idx += 1
        d = int(round(vo.get("start", 0) * SR))
        chains.append(f"[{v}:a]aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo,volume={vo.get('gain_db', 0)}dB,adelay={d}S|{d}S[vo]")
    if sfx_labels:
        chains.append("".join(sfx_labels) + f"amix=inputs={len(sfx_labels)}:normalize=0:duration=longest,apad=whole_dur={dur}[sfx_mix]")
    # ducking: music dips under strong hits and the voiceover (not under small clicks, pops and tones)
    keys = []
    strong = [f"[k{i}]" for i, e in enumerate(plan) if e["kind"] in DUCK_KINDS and not e.get("layer")]
    if strong:
        chains.append("".join(strong) + f"amix=inputs={len(strong)}:normalize=0:duration=longest,apad=whole_dur={dur}[sfx_key]" if len(strong) > 1 else f"{strong[0]}anull,apad=whole_dur={dur}[sfx_key]")
        keys.append("[sfx_key]")
    if vo:
        chains.append("[vo]asplit=2[vo_mix][vo_key]")
        keys.append("[vo_key]")
    final = []
    if music:
        cur = "[mus]"
        for n, k in enumerate(keys):
            thr, ratio, rel = (0.05, 3, 180) if "sfx" in k else (0.03, 5, 350)
            chains.append(f"{cur}{k}sidechaincompress=threshold={thr}:ratio={ratio}:attack=5:release={rel}:makeup=1[md{n}]")
            cur = f"[md{n}]"
        final.append(cur)
    if sfx_labels:
        final.append("[sfx_mix]")
    if vo:
        final.append("[vo_mix]")
    chains.append("".join(final) + f"amix=inputs={len(final)}:normalize=0:duration=longest,atrim=0:{dur},asetpts=PTS-STARTPTS[premix]")
    return inputs, ";".join(chains)


# how many dB an effect must add over the bed in the 150 ms after its hit to count as audible
SWELLS = {"transition", "riser", "type"}       # judged by RMS over 150 ms; percussive sounds are judged by peak over 65 ms
STRICT = {"slam", "drop", "bass", "transition", "riser"}   # these carry the edit; softer sounds are advisory (a click on a kick adds nothing, and that is fine)
MIN_DELTA = {"slam": 6.0, "drop": 3.0, "bass": 3.0, "cut": 3.0, "glitch": 4.0, "shutter": 3.0, "transition": 2.0, "riser": 1.0,
             "pop": 3.0, "click": 3.0, "notify": 3.0, "type": 1.5}


def peak_db(x: np.ndarray, t0: float) -> float:
    seg = x[max(0, int((t0 - 0.005) * SR)): int((t0 + 0.06) * SR)]
    return float(20 * np.log10(np.abs(seg).max() + 1e-9)) if len(seg) else -120.0


def level_db(x: np.ndarray, e: dict) -> float:
    return rms_db(x, max(0.0, e["hit_at"] - 0.12), 0.24) if e["kind"] in SWELLS else peak_db(x, e["hit_at"])   # swells: around their peak, not only after it


def rms_db(x: np.ndarray, t0: float, dur: float = 0.15) -> float:
    seg = x[int(t0 * SR): int((t0 + dur) * SR)]
    return float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)) if len(seg) else -120.0


def load_wav(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def premix(spec, plan, proj, dur, out: Path) -> None:
    inputs, graph = build_graph(spec, plan, proj, dur)
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[premix]", "-ar", str(SR), "-ac", "2", str(out)])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--target-lufs", type=float, default=-14.0)
    ap.add_argument("--true-peak", type=float, default=-1.5)
    ap.add_argument("--ceiling-db", type=float, default=-2.0, help="starting ceiling of the safety limiter (dBFS); lowered automatically until the peak after the AAC encode meets --aac-peak")
    ap.add_argument("--aac-peak", type=float, default=-1.5, help="the true peak (dBFS) the delivered video should not exceed after the renderer's AAC encode")
    a = ap.parse_args()
    proj = Path(a.project)
    spec = json.loads((proj / "audio.json").read_text())
    dur = float(spec["duration_s"])
    plan = json.loads((proj / "sfx_plan.json").read_text())["effects"] if (proj / "sfx_plan.json").exists() else []
    from sfx_plan import KINDS  # noqa: F401  (ensures the planner's module is importable for kind validation)
    for e in plan:  # the planner's volumes are renderer data-volumes; here they are plain linear gains
        e["gain"] = e["volume"]
    mus = spec.get("music")
    if mus and mus.get("gain_db", "auto") == "auto":
        # sit the music bed at about -18 LUFS before the mix so effects clearly lead and the final normalisation has headroom
        r = subprocess.run(["ffmpeg", "-nostats", "-ss", str(mus["start"]), "-t", str(dur), "-i", str(proj / mus["file"]), "-filter_complex", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
        found = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
        mus["gain_db"] = round(max(-20.0, min(20.0, -18.0 - float(found[-1]))), 2) if found else 0.0
        print(f"[mix] music segment {found[-1] if found else '?'} LUFS -> gain {mus['gain_db']} dB")
    tmp = proj / "assets" / "audio" / "_premix.wav"
    bed = proj / "assets" / "audio" / "_bed.wav"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    premix({**spec}, [], proj, dur, bed)                    # music and voiceover only: the reference for audibility
    bed_x = load_wav(bed)
    report = []
    for attempt in range(5):                                # level up events that disappear under the bed
        premix(spec, plan, proj, dur, tmp)
        mix_x = load_wav(tmp)
        report, weak = [], 0
        for e in plan:
            if e.get("layer"):
                continue                                  # supporting layers keep their designed level under the main hit
            d = float(level_db(mix_x, e) - level_db(bed_x, e))
            need = MIN_DELTA.get(e["kind"], 1.5)
            report.append({"t": e["t"], "kind": e["kind"], "title": e["title"], "added_db": round(d, 1), "needed_db": need, "gain": round(e["gain"], 3), "strict": e["kind"] in STRICT and not e.get("layer"), "layer": bool(e.get("layer"))})
            if d < need and e["gain"] < 4.0 and attempt < 4:
                f = 10 ** (min(10.0, need - d + 1.5) / 20)
                for o in plan:                                  # raise the whole event together so its layers keep their balance
                    if (o["t"], o["kind"], o.get("label")) == (e["t"], e["kind"], e.get("label")):
                        o["gain"] = min(4.0, o["gain"] * f)
                weak += 1
        if not weak:
            break
    bed.unlink()
    (proj / "mix_report.json").write_text(json.dumps({"effects": report}, indent=1))
    # two-pass loudness normalisation, then a safety limiter
    m = run(["ffmpeg", "-nostats", "-i", str(tmp), "-af", f"loudnorm=I={a.target_lufs}:TP={a.true_peak}:LRA=11:print_format=json", "-f", "null", "-"]).stderr
    j = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", m, re.S).group(0))
    ln = (f"loudnorm=I={a.target_lufs}:TP={a.true_peak}:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    out = proj / "assets" / "audio" / "mix.wav"
    # the renderer encodes the mix to AAC, which adds overshoot (about +1 dB on a limited mix): measure the peak AFTER that encode and lower the limiter until it has headroom
    from audio_checks import aac_peak
    cal = proj / "render_calibration.json"                  # written by verify_render.py: how much hotter the real encode was than the local simulation
    gap = max(0.0, float(json.loads(cal.read_text()).get("encode_gap_db", 0.0))) if cal.exists() else 0.0
    goal = a.aac_peak - gap
    if gap:
        print(f"[mix] the last render's encode overshot {gap:+.1f} dB more than the local simulation: aiming the simulated peak at {goal:.1f} dBFS")
    limit_db, aac_tp = a.ceiling_db, None
    for attempt in range(4):
        run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"{ln},alimiter=limit={10 ** (limit_db / 20):.4f}:level=false", "-ar", str(SR), "-ac", "2", str(out)])
        aac_tp = aac_peak(out)
        if aac_tp <= goal or attempt == 3:
            break
        limit_db -= (aac_tp - goal) + 0.1
    if attempt:
        print(f"[mix] limiter ceiling lowered to {limit_db:.1f} dBFS in {attempt} step(s) so the simulated peak after the AAC encode meets {goal:.1f} dBFS")
    tmp.unlink()
    (proj / "mix_audio.html").write_text(f'<audio id="mix" src="assets/audio/mix.wav" data-start="0" data-duration="{dur:g}" data-volume="1" data-track-index="9"></audio>\n')
    # report
    chk = run(["ffmpeg", "-nostats", "-i", str(out), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]).stderr
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", chk)[-1]
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", chk)[-1]
    low = [r for r in report if r["added_db"] < r["needed_db"]]
    hard = [r for r in low if r["strict"]]
    print(f"[mix] audibility: {len(report) - len(low)} of {len(report)} effects clear the bed by their minimum; {len(hard)} of the edit-carrying ones masked"
          + (f" ({[(r['t'], r['kind']) for r in hard]})" if hard else "") + (f"; advisory: {[(r['t'], r['kind']) for r in low if not r['strict']]}" if len(low) > len(hard) else ""))
    print(f"[mix] {out.relative_to(proj)}: {dur:g}s, {len(plan)} effects, music={'yes' if spec.get('music') else 'no'}, voiceover={'yes' if spec.get('voiceover') else 'no'} | {lufs} LUFS, true peak {tp} dBFS in the file, {aac_tp} dBFS after the AAC encode (the delivered peak)")


if __name__ == "__main__":
    main()
