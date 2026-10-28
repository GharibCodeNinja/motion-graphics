"""Measure what the generator needs from a track: the drop hit time, the beat period, the build-up pulse offset, and whether the beat grid sits on the kick drums.

usage: analyze_track.py <mp3> <coarse_drop_s>   ->  JSON on stdout
Times are file times (seconds from the start of the mp3). The kick check low-passes the track below 120 Hz, finds the kick drums and compares them with the grid
(drop + k * period): `kick_check.ok` false means the grid is shifted or on the off-beat, and `shift_ms` is by how much; add it to every time you lock to the beat."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audio_checks import H, N, SR, analyze, load_mono  # noqa: E402

path, coarse = sys.argv[1], float(sys.argv[2])
res = analyze(path, coarse)
drop, period = res["drop_file_s"], res["period_s"]

# build-up pulse offset (the pulse before the drop), as before
x = load_mono(path, 0.0, 80.0)
n = 1 + (len(x) - N) // H
fr = np.lib.stride_tricks.as_strided(x, shape=(n, N), strides=(x.strides[0] * H, x.strides[0])) * np.hanning(N)
mag = np.abs(np.fft.rfft(fr, axis=1))
f = np.fft.rfftfreq(N, 1 / SR)
dt = H / SR
m = np.log1p(mag[:, (f >= 30) & (f < 12000)] * 30)
allf = np.concatenate([[0], np.maximum(np.diff(m, axis=0), 0).sum(1)])


def best_offset(e, t0, t1, per):
    best = None
    for o in np.arange(0, per, 0.005):
        ts = np.arange(t0 + ((o - t0) % per), t1, per)
        if len(ts) < 3:
            continue
        v = sum(e[max(0, int((t - 0.012) / dt)):int((t + 0.012) / dt) + 1].max() for t in ts) / len(ts)
        if best is None or v > best[0]:
            best = (v, o)
    return best[1]


ms = drop - 6.5                      # media start so that the drop lands at video time 6.5 s
pre_off_file = best_offset(allf, max(0.3, ms + 0.3), drop - 0.3, period)
a0 = (pre_off_file - ms) % period    # build-up pulse offset in video time
hits = [allf[int((drop + j * period - 0.012) / dt):int((drop + j * period + 0.012) / dt) + 1].max() for j in range(1, 10)]
a, b = int((drop + 0.3) / dt), int((drop + 9) / dt)
print(json.dumps({"file": path, "drop_file_s": res["drop_file_s"], "period_s": res["period_s"], "bpm": res["bpm"], "media_start_s": round(ms, 3),
                  "pre_pulse_offset_video_s": round(float(a0), 3), "post_grid_strength": round(float(np.mean(hits)), 1),
                  "post_grid_strength_vs_median": res["pulse_strength_vs_median"], "kick_check": res["kick_check"]}))
