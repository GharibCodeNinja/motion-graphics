"""Measure what the generator needs from a track: the drop hit time, the beat period, and the build-up pulse offset.

usage: analyze_track.py <mp3> <coarse_drop_s>   ->  JSON on stdout
Times are file times (seconds from the start of the mp3)."""
import json, subprocess, sys
import numpy as np

SR, N, H = 44100, 1024, 128
path, coarse = sys.argv[1], float(sys.argv[2])
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-t", "80", "-f", "f32le", "-"], capture_output=True).stdout, dtype=np.float32)
n = 1 + (len(x) - N) // H
fr = np.lib.stride_tricks.as_strided(x, shape=(n, N), strides=(x.strides[0] * H, x.strides[0])) * np.hanning(N)
mag = np.abs(np.fft.rfft(fr, axis=1)); f = np.fft.rfftfreq(N, 1 / SR); dt = H / SR


def flux(lo, hi):
    m = np.log1p(mag[:, (f >= lo) & (f < hi)] * 30)
    return np.concatenate([[0], np.maximum(np.diff(m, axis=0), 0).sum(1)])


allf = flux(30, 12000)
sub_db = 10 * np.log10((mag[:, f < 150] ** 2).sum(1) + 1e-9)

# 1) drop hit: largest sub-bass rise (compare 60 ms after vs 60 ms before) near the coarse estimate
k = int(0.06 / dt)
i0, i1 = int((coarse - 0.8) / dt), int((coarse + 0.8) / dt)
rise = np.array([sub_db[i + k:i + 2 * k].mean() - sub_db[i - 2 * k:i - k].mean() for i in range(i0, i1)])
drop = (i0 + int(np.argmax(rise))) * dt + 0.02

# 2) beat period: autocorrelation of full-band flux after the drop
a, b = int((drop + 0.3) / dt), int((drop + 9) / dt)
seg = allf[a:b] - allf[a:b].mean()
ac = np.correlate(seg, seg, mode="full")[len(seg) - 1:]
lo, hi = int(0.30 / dt), int(0.85 / dt)
lag = lo + int(np.argmax(ac[lo:hi]))
period = lag * dt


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
# how well do the post-drop pulses sit on drop + k*period?
hits = [allf[int((drop + j * period - 0.012) / dt):int((drop + j * period + 0.012) / dt) + 1].max() for j in range(1, 10)]
print(json.dumps({"file": path, "drop_file_s": round(drop, 3), "period_s": round(period, 4), "bpm": round(60 / period, 1),
                  "media_start_s": round(ms, 3), "pre_pulse_offset_video_s": round(a0, 3),
                  "post_grid_strength": round(float(np.mean(hits)), 1), "post_grid_strength_vs_median": round(float(np.mean(hits) / np.median(allf[a:b])), 1)}))
