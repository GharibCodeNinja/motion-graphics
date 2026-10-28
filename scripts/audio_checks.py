"""Measurements shared by the sound tools: track analysis (drop, beat period, a check of the grid against the kick drums), loudness in stereo and mono, and the true
peak after the AAC encode the renderer applies. numpy and ffmpeg only.

Claude cannot hear. Everything here is a number a person can check, never a judgement of how it sounds.
"""
from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SR, N, H = 44100, 1024, 128


def load_mono(path, start: float = 0.0, dur: float = 80.0, sr: int = SR) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(max(0.0, start)), "-t", str(dur), "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def lowpass(x: np.ndarray, cutoff: float, sr: int = SR) -> np.ndarray:
    """Brick-wall low-pass by FFT (fine for analysis; not used on audio that is heard)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    X[f > cutoff] = 0
    return np.fft.irfft(X, len(x))


def kick_times(x: np.ndarray, period: float, sr: int = SR, cutoff: float = 120.0) -> np.ndarray:
    """Onset times (seconds from the start of x) of the kick drums: the sub-120 Hz envelope's peaks above half the maximum, at least 0.6 of a beat apart, each
    taken at the moment it starts to rise."""
    env = np.abs(lowpass(x, cutoff, sr))
    hop = max(1, int(sr * 0.005))
    n = len(env) // hop
    e = env[: n * hop].reshape(n, hop).max(1)
    if not len(e) or e.max() <= 0:
        return np.array([])
    thr, gap = e.max() * 0.5, int(period * 0.6 / (hop / sr))
    peaks, last = [], -10 ** 9
    for i in range(1, n - 1):
        if e[i] >= thr and e[i] >= e[i - 1] and e[i] >= e[i + 1] and i - last >= gap:
            j = i                                  # walk back to where the kick STARTS (the envelope first rises above 30% of its peak): the body of a
            while j > 0 and e[j - 1] >= 0.3 * e[i]:      # low kick peaks tens of ms after the hit, and a grid is anchored on hits, not on peaks
                j -= 1
            peaks.append(j)
            last = i
    return np.array(peaks) * hop / sr


def kick_check(path, start: float, dur: float, period: float, anchor: float) -> dict:
    """How far the kicks sit from the beat grid anchor + k * period (all in file time). Verdict: on-grid (within 25 ms), shifted (a steady offset up to a
    quarter beat: shift grid-locked times by `shift_ms`) or off-beat (more than a quarter beat). The detector's own bias is about 2 ms on clean synthetic kicks."""
    x = load_mono(path, start, dur)
    ks = kick_times(x, period) + start
    if len(ks) < 4:
        return {"kicks": int(len(ks)), "ok": None, "note": "too few kick drums to check the grid (a track without a steady kick)"}
    kidx = np.round((ks - anchor) / period)
    slope, icpt = np.polyfit(kidx, ks, 1)                       # kick onset = icpt + k * slope: the offset AT the anchor and the true period of the kicks
    at_anchor = float(icpt - anchor)
    at_anchor = ((at_anchor + period / 2) % period) - period / 2
    resid = ks - (icpt + kidx * slope)
    spread = float(np.median(np.abs(resid - np.median(resid)))) * 1000
    drift_ms = float((slope - period) * 1000)                   # per beat
    res = {"kicks": int(len(ks)), "offset_at_anchor_ms": round(at_anchor * 1000, 1), "median_offset_ms": round(at_anchor * 1000, 1), "spread_ms": round(spread, 1),
           "shift_ms": round(at_anchor * 1000, 1), "kick_period_s": round(float(slope), 4), "period_error_ms_per_beat": round(drift_ms, 2)}
    if spread > 0.12 * period * 1000:        # the kicks wander around the beat: there is no steady kick to compare a grid with
        return {**res, "ok": None, "note": "the kicks do not follow a steady pulse (an ambient or free-time track): there is no kick grid to check"}
    med = at_anchor * 1000
    # on-grid within 25 ms; a steady shift (the grid is early or late against the kicks) up to a quarter beat; beyond that the grid is on the off-beat
    verdict = "on-grid" if abs(med) <= 25 else ("shifted" if abs(med) <= 0.25 * period * 1000 else "off-beat")
    note = "grid sits on the kicks" if verdict == "on-grid" else (f"kicks start {abs(med):.0f} ms {'after' if med > 0 else 'before'} the grid lines at the drop; lock-to-beat times would move {med:+.0f} ms "
                                                              f"(the drop that anchors the grid is itself found to within about 25 ms)")
    if abs(drift_ms) * 24 > 25:
        note += f"; the grid's period is {abs(drift_ms):.1f} ms per beat {'short' if drift_ms > 0 else 'long'}, {abs(drift_ms) * 24:.0f} ms of drift over 24 beats: use the period {res['kick_period_s']} s"
    return {**res, "ok": verdict == "on-grid", "verdict": verdict, "note": note}


def analyze(path, coarse_drop: float) -> dict:
    """The drop hit time, the beat period and phase, how strong the pulse is after the drop, and the kick check on it. Times are file times."""
    x = load_mono(path, 0.0, 80.0)
    n = 1 + (len(x) - N) // H
    fr = np.lib.stride_tricks.as_strided(x, shape=(n, N), strides=(x.strides[0] * H, x.strides[0])) * np.hanning(N)
    mag = np.abs(np.fft.rfft(fr, axis=1))
    f = np.fft.rfftfreq(N, 1 / SR)
    dt = H / SR

    def flux(lo, hi):
        m = np.log1p(mag[:, (f >= lo) & (f < hi)] * 30)
        return np.concatenate([[0], np.maximum(np.diff(m, axis=0), 0).sum(1)])

    allf = flux(30, 12000)
    sub_db = 10 * np.log10((mag[:, f < 150] ** 2).sum(1) + 1e-9)
    k = int(0.06 / dt)
    i0, i1 = int((coarse_drop - 0.8) / dt), int((coarse_drop + 0.8) / dt)
    rise = np.array([sub_db[i + k:i + 2 * k].mean() - sub_db[i - 2 * k:i - k].mean() for i in range(i0, i1)])
    drop = (i0 + int(np.argmax(rise))) * dt + 0.02
    a, b = int((drop + 0.3) / dt), int((drop + 9) / dt)
    seg = allf[a:b] - allf[a:b].mean()
    ac = np.correlate(seg, seg, mode="full")[len(seg) - 1:]
    lo, hi = int(0.30 / dt), int(0.85 / dt)
    lag = lo + int(np.argmax(ac[lo:hi]))
    y0, y1, y2 = ac[lag - 1], ac[lag], ac[lag + 1]
    lag = lag + (0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if (y0 - 2 * y1 + y2) != 0 else 0.0)      # parabolic peak: the frame step (2.9 ms) alone would drift 20 ms over 24 beats
    period = lag * dt
    hits = [allf[int((drop + j * period - 0.012) / dt):int((drop + j * period + 0.012) / dt) + 1].max() for j in range(1, 10)]
    strength = float(np.mean(hits) / max(np.median(allf[a:b]), 1e-9))
    # the window comparison above lands tens of ms EARLY on a hard hit (it fires when the window edge first touches it): snap to the hit's own sub-120 Hz onset
    est = float(drop)
    w0 = max(0.0, est - 0.35)
    onsets = kick_times(load_mono(path, w0, 0.9), 0.3) + w0
    near = [o for o in onsets if -0.12 <= o - est <= 0.25]
    drop = min(near, key=lambda o: abs(o - est)) if near else est
    # the build-up before the drop has its own pulse phase: find it so events before the drop are compared with THEIR beat lines
    def best_offset(e, t0, t1, per):
        best = None
        for o in np.arange(0, per, 0.005):
            ts = np.arange(t0 + ((o - t0) % per), t1, per)
            if len(ts) < 3:
                continue
            v = sum(e[max(0, int((t - 0.012) / dt)):int((t + 0.012) / dt) + 1].max() for t in ts) / len(ts)
            if best is None or v > best[0]:
                best = (v, o)
        return None if best is None else float(best[1])

    pre = best_offset(allf, 0.3, drop - 0.3, period) if drop > 1.5 else None
    out = {"drop_file_s": round(float(drop), 3), "drop_estimate_s": round(est, 3), "pre_pulse_file_s": None if pre is None else round(pre, 3), "period_s": round(float(period), 4), "bpm": round(60 / period, 1), "pulse_strength_vs_median": round(strength, 1)}
    out["kick_check"] = kick_check(path, drop + 0.3, 24.0, period, drop)
    return out


def measure(path, mono: bool = False) -> tuple[float, float]:
    """(integrated LUFS, true peak dBFS) of a file's audio, in stereo or after a mono downmix."""
    # mono: downmix BEFORE the meter (an output option such as -ac 1 would apply after it and measure stereo)
    cmd = ["ffmpeg", "-nostats", "-i", str(path), "-af", ("aformat=channel_layouts=mono," if mono else "") + "ebur128=peak=true", "-f", "null", "-"]
    e = subprocess.run(cmd, capture_output=True, text=True).stderr
    lufs, tp = re.findall(r"I:\s+(-?[\d.]+) LUFS", e), re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
    return (float(lufs[-1]) if lufs else float("nan")), (float(tp[-1]) if tp else float("nan"))


def aac_peak(wav, bitrate: str = "192k") -> float:
    """True peak (dBFS) of a file after an AAC encode at the renderer's bitrate (HyperFrames writes about 192 kbit/s): the encode adds overshoot, so the peak of the mix
    file alone is not the peak of the delivered video. Matches the real render within about 0.1 dB."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "t.m4a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-c:a", "aac", "-b:a", bitrate, str(out)], capture_output=True)
        return measure(out)[1]
