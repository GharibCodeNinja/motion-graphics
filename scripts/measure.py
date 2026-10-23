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


def estimate_bpm(path):
    """Rough tempo estimate from the audio energy envelope. Treat as approximate."""
    sr = 11025
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr),
         "-f", "s16le", "-"], capture_output=True).stdout
    if len(raw) < sr * 4:
        return None
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    hop = 256
    n = len(x) // hop
    env = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(axis=1))
    onset = np.maximum(np.diff(env), 0)
    trim = int(0.5 * sr / hop)  # drop start/end edge transients
    onset = onset[trim:-trim] if len(onset) > 4 * trim else onset
    onset -= onset.mean()
    ac = np.correlate(onset, onset, mode="full")[len(onset) - 1:]
    fps = sr / hop
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 60)
    if hi >= len(ac) or ac[lo:hi].max() <= 0:
        return None
    lag = lo + int(np.argmax(ac[lo:hi]))
    if ac[lag] / ac[0] < 0.2:  # no clear periodic pulse (e.g. speech only, steady tone)
        return None
    return round(60 * fps / lag)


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
        "bpm_estimate": estimate_bpm(path) if meta["has_audio"] else None,
    }
    (ref_dir(ref_id) / "measurements.json").write_text(json.dumps(result, indent=2))
    print(f"[measure] {len(cuts)} cuts, avg shot {result['avg_shot_length_s']}s")
    return result


if __name__ == "__main__":
    measure(sys.argv[1])
