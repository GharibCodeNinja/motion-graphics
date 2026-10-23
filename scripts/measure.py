"""Step 2: ground-truth measurements (no AI): cuts, shot lengths, colors, tempo."""
from __future__ import annotations

import json
import subprocess
import sys

import cv2
import numpy as np
from scenedetect import ContentDetector, detect

from common import load_config, ref_dir, video_path


def probe(path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    num, den = v["r_frame_rate"].split("/")
    return {
        "duration_s": round(float(info["format"]["duration"]), 2),
        "width": v["width"], "height": v["height"],
        "aspect_ratio": f'{v["width"]}:{v["height"]}',
        "fps": round(int(num) / int(den), 2),
        "has_audio": any(s["codec_type"] == "audio" for s in info["streams"]),
    }


def find_cuts(path, duration: float, threshold: float) -> list:
    scenes = detect(str(path), ContentDetector(threshold=threshold))
    return [round(s[0].get_seconds(), 2) for s in scenes[1:]] if scenes else []


def dominant_colors(path, duration: float, k: int = 5) -> list:
    cap = cv2.VideoCapture(str(path))
    pixels = []
    for t in np.linspace(0, max(duration - 0.1, 0), 12):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if ok:
            small = cv2.resize(frame, (48, 48))
            pixels.append(small.reshape(-1, 3))
    cap.release()
    if not pixels:
        return []
    data = np.float32(np.concatenate(pixels))
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(data, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=k)
    order = np.argsort(-counts)
    return ["#{:02x}{:02x}{:02x}".format(int(centers[i][2]), int(centers[i][1]), int(centers[i][0]))
            for i in order]


AUDIO_SR = 22050
N_FFT, HOP = 1024, 256
BANDS = (("low", 0, 300), ("mid", 300, 2500), ("high", 2500, 11025))


def decode_audio(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(AUDIO_SR),
         "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def db(x: float) -> float:
    return round(20 * np.log10(max(float(x), 1e-6)), 1)


def analyze_audio(path, cuts: list) -> dict:
    """Sound events (onsets) with time, strength and pitch band, tempo, loudness, silences.

    Gemini hears audio at only 1 kbps mono, so these measurements are the ground truth for
    sound effects, beats and cut/sound sync.
    """
    x = decode_audio(path)
    if len(x) < AUDIO_SR:
        return {"has_audio": False}
    n = 1 + (len(x) - N_FFT) // HOP
    frames = np.lib.stride_tricks.as_strided(
        x, shape=(n, N_FFT), strides=(x.strides[0] * HOP, x.strides[0])) * np.hanning(N_FFT)
    mag = np.abs(np.fft.rfft(frames, axis=1))
    freqs = np.fft.rfftfreq(N_FFT, 1 / AUDIO_SR)
    fps = AUDIO_SR / HOP

    # spectral flux: how much new energy appears per frame
    logm = np.log1p(mag * 20)
    flux = np.maximum(np.diff(logm, axis=0), 0).sum(axis=1)
    flux = np.concatenate([[0.0], flux])
    smooth = np.convolve(flux, np.ones(3) / 3, mode="same")
    thr = max(smooth.mean() + 1.0 * smooth.std(), 0.25 * smooth.max(), 15.0)  # floors: ignore noise-level ripples
    min_gap = int(0.08 * fps)
    peaks, last = [], -min_gap
    for i in range(3, len(smooth) - 3):
        if smooth[i] >= thr and smooth[i] == smooth[i - 3:i + 4].max() and i - last >= min_gap:
            peaks.append(i)
            last = i
    top = max((smooth[i] for i in peaks), default=1.0)
    onsets = []
    for i in peaks:
        spec = mag[i:i + 4].mean(axis=0)
        energy = [float((spec[(freqs >= lo) & (freqs < hi)] ** 2).sum()) for _, lo, hi in BANDS]
        onsets.append({
            "t": round(i / fps, 3),
            "strength": round(float(smooth[i] / top), 2),
            "band": BANDS[int(np.argmax(energy))][0],
            "dominant_hz": int(freqs[int(np.argmax(spec))]),
        })

    # tempo from flux periodicity (only if there is a clear pulse)
    f0 = smooth - smooth.mean()
    ac = np.correlate(f0, f0, mode="full")[len(f0) - 1:]
    lo_lag, hi_lag = int(fps * 60 / 180), int(fps * 60 / 60)
    bpm, bpm_conf = None, 0.0
    if len(onsets) >= 4 and hi_lag < len(ac) and ac[0] > 0:
        lag = lo_lag + int(np.argmax(ac[lo_lag:hi_lag]))
        bpm_conf = round(float(ac[lag] / ac[0]), 2)
        if bpm_conf >= 0.2:
            bpm = round(60 * fps / lag)

    # loudness per second and silences
    sec = int(len(x) / AUDIO_SR)
    rms = [db(np.sqrt((x[i * AUDIO_SR:(i + 1) * AUDIO_SR] ** 2).mean())) for i in range(sec)]
    win = int(0.05 * AUDIO_SR)
    quiet = np.array([db(np.sqrt((x[i:i + win] ** 2).mean())) < -50 for i in range(0, len(x) - win, win)])
    silences, start = [], None
    for k, q in enumerate(list(quiet) + [False]):
        if q and start is None:
            start = k
        elif not q and start is not None:
            if (k - start) * 0.05 >= 0.3:
                silences.append([round(start * 0.05, 2), round(k * 0.05, 2)])
            start = None

    # how closely sounds line up with cuts
    cut_sync = []
    for c in cuts:
        if onsets:
            nearest = min(onsets, key=lambda o: abs(o["t"] - c))
            cut_sync.append({"cut": c, "nearest_sound_delta_s": round(nearest["t"] - c, 3)})
    synced = sum(1 for c in cut_sync if abs(c["nearest_sound_delta_s"]) <= 0.1)

    return {
        "has_audio": True,
        "peak_db": db(np.abs(x).max()),
        "mean_rms_db": db(np.sqrt((x ** 2).mean())),
        "loudness_per_second_db": rms,
        "silences_s": silences,
        "onset_count": len(onsets),
        "onsets": onsets,
        "bpm_estimate": bpm,
        "bpm_confidence": bpm_conf,
        "cut_sync": cut_sync,
        "cuts_with_sound_within_0.1s": f"{synced}/{len(cut_sync)}" if cut_sync else None,
    }


def measure(ref_id: str) -> dict:
    cfg = load_config()
    path = video_path(ref_id)
    meta = probe(path)
    cuts = find_cuts(path, meta["duration_s"], cfg["scene_threshold"])
    bounds = [0.0] + cuts + [meta["duration_s"]]
    shots = [round(b - a, 2) for a, b in zip(bounds, bounds[1:])]
    result = {
        **meta,
        "cuts": cuts,
        "shot_count": len(shots),
        "shot_lengths_s": shots,
        "avg_shot_length_s": round(sum(shots) / len(shots), 2),
        "min_shot_length_s": min(shots),
        "max_shot_length_s": max(shots),
        "dominant_colors": dominant_colors(path, meta["duration_s"]),
        "audio": analyze_audio(path, cuts) if meta["has_audio"] else {"has_audio": False},
    }
    (ref_dir(ref_id) / "measurements.json").write_text(json.dumps(result, indent=2))
    a = result["audio"]
    print(f"[measure] {len(cuts)} cuts, avg shot {result['avg_shot_length_s']}s; "
          f"{a.get('onset_count', 0)} sound events, bpm {a.get('bpm_estimate')}")
    return result


if __name__ == "__main__":
    measure(sys.argv[1])
