"""Shared audio analysis: one set of measurements for licensed music, reference-video music and sound effects.

    music_features(x, sr)  -> tempo, key and mode, brightness, bass weight, noisiness, pulse strength, dynamics, build and drop
    stft(x) / istft(X)     -> numpy-only STFT (no scipy needed)
    time_median_background -> an estimate of the sustained / repetitive part of a mix (the "music"), used to find sounds on top of it

Everything here is numpy only, so it runs in the project venv as it is.
"""
from __future__ import annotations

import subprocess

import numpy as np

SR = 22050            # analysis rate for music features
N, HOP = 2048, 1103   # about 50 ms frames (music_features)


def decode(path: str, secs: float | None = 75, sr: int = SR, start: float = 0.0) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path)]
    if secs:
        cmd += ["-t", str(secs)]
    cmd += ["-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype=np.float32)


def smooth(a: np.ndarray, k: int) -> np.ndarray:
    return np.convolve(a, np.ones(k) / k, mode="same")


# ------------------------------------------------------------------ STFT (numpy only)
def stft(x: np.ndarray, n: int = 2048, hop: int = 512) -> np.ndarray:
    """Complex STFT, shape (frames, bins). The signal is padded so the first and last samples are covered."""
    pad = n // 2
    xp = np.pad(x.astype(np.float32), (pad, pad + n))
    frames = 1 + (len(xp) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    return np.fft.rfft(xp[idx] * np.hanning(n).astype(np.float32), axis=1).astype(np.complex64)


def istft(X: np.ndarray, n: int = 2048, hop: int = 512, length: int | None = None) -> np.ndarray:
    win = np.hanning(n).astype(np.float32)
    frames = np.fft.irfft(X, n=n, axis=1).astype(np.float32) * win
    out = np.zeros(hop * (len(X) - 1) + n, dtype=np.float32)
    norm = np.zeros_like(out)
    for i, fr in enumerate(frames):
        out[i * hop: i * hop + n] += fr
        norm[i * hop: i * hop + n] += win ** 2
    out = out / np.maximum(norm, 1e-6)
    out = out[n // 2:]
    return out[:length] if length is not None else out


def time_median_background(mag: np.ndarray, frames: int) -> np.ndarray:
    """Per-frequency median over a sliding window of `frames` frames: keeps what is sustained or repeats often (pads,
    bass lines, steady rhythm), drops short events that occupy less than half of the window."""
    frames |= 1
    pad = frames // 2
    mp = np.pad(mag, ((pad, pad), (0, 0)), mode="edge")
    out = np.empty_like(mag)
    for f0 in range(0, mag.shape[1], 64):
        win = np.lib.stride_tricks.sliding_window_view(mp[:, f0: f0 + 64], frames, axis=0)   # (T, F, W)
        out[:, f0: f0 + 64] = np.median(win, axis=2)
    return out


# ------------------------------------------------------------------ key
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def key_of(x: np.ndarray, sr: int = SR) -> dict:
    n, h = 8192, 4096
    if len(x) < n * 2:
        return {"key": None, "mode": None, "tonic_pc": None, "key_confidence": 0.0}
    nfr = 1 + (len(x) - n) // h
    fr = np.lib.stride_tricks.as_strided(x, shape=(nfr, n), strides=(x.strides[0] * h, x.strides[0])) * np.hanning(n)
    mag = np.abs(np.fft.rfft(fr, axis=1)).mean(axis=0)
    f = np.fft.rfftfreq(n, 1 / sr)
    sel = (f > 55) & (f < 2000)
    pc = np.round(69 + 12 * np.log2(f[sel] / 440.0)).astype(int) % 12
    chroma = np.zeros(12)
    for c, m in zip(pc, mag[sel] ** 2):
        chroma[c] += m
    chroma /= chroma.sum() + 1e-12
    best = max(((np.corrcoef(chroma, np.roll(p, t))[0, 1], t, mode) for t in range(12) for mode, p in (("major", MAJOR), ("minor", MINOR))))
    r, tonic, mode = best
    return {"key": f"{NAMES[tonic]} {mode}", "mode": mode, "tonic_pc": int(tonic), "key_confidence": round(float(r), 2)}


# ------------------------------------------------------------------ tempo, drop, tone colour
def tempo_of(mag: np.ndarray, dt: float) -> tuple[int | None, float]:
    k = lambda s: max(1, int(round(s / dt)))
    flux = np.concatenate([[0], np.maximum(np.diff(np.log1p(mag * 20), axis=0), 0).sum(1)])
    start = k(2) if len(flux) * dt >= 12 else k(0.2)
    s = flux[start: k(40)]
    if len(s) * dt < 2.0:
        return None, 0.0
    s = s - s.mean()
    ac = np.correlate(s, s, mode="full")[len(s) - 1:]
    lo, hi = int(0.30 / dt), int(0.85 / dt)
    if hi >= len(ac) or ac[0] <= 0:
        return None, 0.0
    k0 = lo + int(np.argmax(ac[lo:hi]))
    return int(round(60 / (k0 * dt))), round(float(ac[k0] / ac[0]), 2)


def drop_of(full: np.ndarray, sub: np.ndarray, high: np.ndarray, dt: float) -> tuple[float | None, float | None, bool]:
    """First strong bass hit after an audible build (see music_kit for how it is used)."""
    k = lambda s: max(1, int(round(s / dt)))
    peak = np.percentile(full, 98)
    best = None
    for i in range(k(4), len(full) - k(10)):
        pre, post = slice(i - k(2.0), i - k(0.1)), slice(i + k(0.1), i + k(1.6))
        d_sub = sub[post].mean() - sub[pre].mean()
        d_full = full[post].mean() - full[pre].mean()
        sustain = full[i + k(0.1): i + k(6)].mean() - full[pre].mean()
        if not (full[pre].mean() > peak - 28 and 6 <= d_sub <= 30 and 3 <= d_full <= 22 and sustain >= 2):
            continue
        riser = high[i - k(2.0): i - k(0.3)]
        rising = (riser[-k(0.6):].mean() - riser[:k(0.6)].mean()) > 1.5
        dip = full[i - k(0.5): i].min() < full[post].mean() - 8
        sc = d_sub + d_full * 0.7 + sustain * 0.5 + (3 if rising else 0) + (3 if dip else 0)
        if best is None or sc > best[0]:
            best = (sc, i * dt, bool(rising))
    return (round(best[1], 2), round(best[0], 1), best[2]) if best else (None, None, False)


def music_features(x: np.ndarray, sr: int = SR, with_drop: bool = True) -> dict:
    """Everything the library needs to classify and match a piece of music (works from about 3 s of audio)."""
    if len(x) < sr * 3:
        return {}
    n = 1 + (len(x) - N) // HOP
    fr = np.lib.stride_tricks.as_strided(x, shape=(n, N), strides=(x.strides[0] * HOP, x.strides[0])) * np.hanning(N)
    mag = np.abs(np.fft.rfft(fr, axis=1))
    f = np.fft.rfftfreq(N, 1 / sr)
    dt = HOP / sr
    k = lambda s: max(1, int(round(s / dt)))
    eps = 1e-9
    pw = mag ** 2
    tot = pw.sum() + eps
    centroid = float((mag * f).sum() / (mag.sum() + eps))
    frame_db = 10 * np.log10(pw.sum(1) + eps)
    flat = float(np.mean(np.exp(np.mean(np.log(pw + 1e-12), axis=1)) / (pw.mean(axis=1) + 1e-12)))
    bpm, conf = tempo_of(mag, dt)
    out = {"bpm": bpm, "bpm_confidence": conf, "centroid_hz": round(centroid), "low_ratio": round(float(pw[:, f < 150].sum() / tot), 3),
           "high_ratio": round(float(pw[:, f > 4000].sum() / tot), 3), "flatness": round(flat, 4),
           "dynamics_db": round(float(np.percentile(frame_db, 90) - np.percentile(frame_db, 10)), 1),
           "rms_db": round(float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + eps)), 1), **key_of(x, sr)}
    out.update({"drop_s": None, "drop_strength": None, "has_build": False})
    if with_drop and len(x) / sr >= 14:
        sub = 10 * np.log10(smooth((pw[:, f < 150]).sum(1), k(0.25)) + eps)
        full = 10 * np.log10(smooth(pw.sum(1), k(0.25)) + eps)
        high = 10 * np.log10(smooth((pw[:, f > 4000]).sum(1), k(0.25)) + eps)
        d, st, rising = drop_of(full, sub, high, dt)
        out.update({"drop_s": d, "drop_strength": st, "has_build": rising})
    return out
