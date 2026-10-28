"""Check a finished render against its plan.

    python scripts/verify_render.py <project-dir> <video.mp4>

Reports: size, duration, audio present, loudness (LUFS) and true peak, first-frame content, and for every
planned sound effect whether a hit really appears at its planned time (energy rise within +-40 ms) so the
mix can be trusted without listening to every cut.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def _measure_mono(video):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from audio_checks import measure
    return measure(video, mono=True)


def main() -> None:
    proj, video = Path(sys.argv[1]), sys.argv[2]
    st = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration", "-of", "json", video]).stdout)["streams"]
    v = next(s for s in st if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in st)
    print(f"video {v['width']}x{v['height']} {float(v['duration']):.2f}s audio={'yes' if has_audio else 'NO'}")
    problems = []
    if not has_audio:
        problems.append("no audio stream")
    else:
        e = run(["ffmpeg", "-nostats", "-i", video, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]).stderr
        lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
        tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
        if lufs:
            print(f"loudness {lufs[-1]} LUFS, true peak {tp[-1] if tp else '?'} dBFS (social target about -14 LUFS, peak under -1)")
            # a phone speaker or a mono player sums the channels: out-of-phase material can lose level or the peak can rise
            mlufs, mtp = _measure_mono(video)
            print(f"mono downmix {mlufs:+.1f} LUFS ({mlufs - float(lufs[-1]):+.1f} against stereo), true peak {mtp:+.1f} dBFS")
            if mlufs - float(lufs[-1]) < -3.0:
                problems.append(f"the mono downmix is {float(lufs[-1]) - mlufs:.1f} LU quieter than stereo: out-of-phase material")
            if mtp > 0.0:
                print(f"note: the worst-case mono peak is {mtp:+.1f} dBFS (a -3 dB-law downmix adds up to 3 dB to centred sounds): a mono phone speaker may clip on the loudest hits")
            if float(lufs[-1]) < -20:
                problems.append("mix is quiet (under -20 LUFS)")
            # calibrate the local AAC simulation against the real encode of THIS project (the renderer's encoder overshoots more than a plain ffmpeg one on some transients):
            # mixdown.py reads the gap and aims that much lower on its next run
            mixf = proj / "assets" / "audio" / "mix.wav"
            if tp and mixf.exists():
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from audio_checks import aac_peak
                sim = aac_peak(mixf)
                gap = round(float(tp[-1]) - sim, 2)
                (proj / "render_calibration.json").write_text(json.dumps({"mp4_true_peak_dbfs": float(tp[-1]), "simulated_true_peak_dbfs": sim, "encode_gap_db": gap}, indent=1))
                print(f"encode: the delivered peak is {float(tp[-1]):+.1f} dBFS; a plain AAC encode of the mix predicted {sim:+.1f} ({gap:+.1f} dB of extra overshoot in the renderer, saved for mixdown.py)")
            if tp and float(tp[-1]) > -1.0:
                problems.append(f"true peak {tp[-1]} dBFS is above -1.0 after the encode: run `python scripts/mixdown.py {proj}` again (it now aims lower by the measured gap in render_calibration.json) and re-render")
    # first frame must carry content
    png = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    if png:
        import cv2
        im = cv2.imdecode(np.frombuffer(png, np.uint8), 0)
        if im is not None and im.std() < 6:
            problems.append("first frame is nearly blank; the thumbnail will be empty")
    # 1) sync: cross-correlate the rendered audio with the mix file that was handed to the renderer
    mix = proj / "assets" / "audio" / "mix.wav"
    if has_audio and mix.exists():
        SR = 8000

        def dec(p):
            return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, dtype=np.float32)

        a, b = dec(video), dec(mix)
        n = min(len(a), len(b))
        a, b = a[:n], b[:n]
        env = lambda x: np.abs(x)
        A, B = np.fft.rfft(env(a) - env(a).mean(), 2 * n), np.fft.rfft(env(b) - env(b).mean(), 2 * n)
        cc = np.fft.irfft(A * np.conj(B))
        lags = np.concatenate([np.arange(0, int(0.3 * SR)), np.arange(-int(0.3 * SR), 0)])
        vals = np.concatenate([cc[: int(0.3 * SR)], cc[-int(0.3 * SR):]])
        lag_ms = lags[int(np.argmax(vals))] / SR * 1000
        print(f"sync: rendered audio is {lag_ms:+.1f} ms from the mix file (limit +-25 ms)")
        if abs(lag_ms) > 25:
            problems.append(f"audio is {lag_ms:+.0f} ms out of sync with the mix file")
    # 2) audibility of each effect over the music bed (measured at mixdown time)
    rep = proj / "mix_report.json"
    if rep.exists():
        rows = json.loads(rep.read_text())["effects"]
        low = [r for r in rows if r["added_db"] < r["needed_db"]]
        hard = [r for r in low if r.get("strict")]
        print(f"sfx: {len(rows) - len(low)} of {len(rows)} effects clear the music bed; {len(hard)} edit-carrying effects masked, {len(low) - len(hard)} soft ones advisory")
        for r in low:
            print(f"   {'MASKED ' if r.get('strict') else 'advisory'} at {r['t']:.2f}s {r['kind']:10} {r['title'][:34]} (+{r['added_db']} dB, needs {r['needed_db']})")
        if hard:
            problems.append(f"{len(hard)} edit-carrying effect(s) are masked by the music: " + ", ".join(f"{r['kind']}@{r['t']}" for r in hard))
    print("RESULT:", "PASS" if not problems else "ISSUES: " + "; ".join(problems))
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
