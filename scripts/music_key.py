"""Detect the musical key of the part of a track that is used in a video.

    python scripts/music_key.py <audio file> [--start 9.5] [--dur 20]    # prints key, scale pitch classes, confidence

Uses a chroma profile (energy folded into 12 pitch classes, 55 to 2000 Hz) matched against the Krumhansl-Schmuckler
major and minor profiles. Used by sfx_plan.py to tune the pitched sound effects (chimes, tones, pops) into the key
of the music so they sit inside it instead of clashing with it.
"""
from __future__ import annotations

import argparse
import json
import subprocess

import numpy as np

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
SR = 22050


def detect(path: str, start: float = 0.0, dur: float = 20.0) -> dict:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    N, H = 8192, 4096
    n = 1 + (len(x) - N) // H
    fr = np.lib.stride_tricks.as_strided(x, shape=(n, N), strides=(x.strides[0] * H, x.strides[0])) * np.hanning(N)
    mag = np.abs(np.fft.rfft(fr, axis=1)).mean(axis=0)
    f = np.fft.rfftfreq(N, 1 / SR)
    sel = (f > 55) & (f < 2000)
    midi = 69 + 12 * np.log2(f[sel] / 440.0)
    pc = np.round(midi).astype(int) % 12
    chroma = np.zeros(12)
    for c, m in zip(pc, mag[sel] ** 2):
        chroma[c] += m
    chroma /= chroma.sum() + 1e-12
    best = None
    for tonic in range(12):
        for mode, prof in (("major", MAJOR), ("minor", MINOR)):
            r = np.corrcoef(chroma, np.roll(prof, tonic))[0, 1]
            if best is None or r > best[0]:
                best = (r, tonic, mode)
    r, tonic, mode = best
    steps = [0, 2, 4, 5, 7, 9, 11] if mode == "major" else [0, 2, 3, 5, 7, 8, 10]
    pent = [0, 2, 4, 7, 9] if mode == "major" else [0, 3, 5, 7, 10]
    return {"key": f"{NAMES[tonic]} {mode}", "tonic_pc": tonic, "mode": mode, "scale_pcs": [(tonic + s) % 12 for s in steps],
            "pentatonic_pcs": [(tonic + s) % 12 for s in pent], "confidence": round(float(r), 2)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=20.0)
    a = ap.parse_args()
    print(json.dumps(detect(a.file, a.start, a.dur)))
