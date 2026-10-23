"""Step 3 (Claude-side vision): find when things move, then build labelled frame sheets.

Writes raw/<ref-id>/motion.json (activity bursts) and raw/<ref-id>/sheets/*.jpg:
  overview.jpg      one frame per second, whole video
  sheet_NN_<t0>-<t1>s.jpg  the whole video in time order, with frames spaced by motion:
                    dense where things move (up to ~15 fps), sparse where nothing changes
Claude views these to judge text entrances, wipes, easing and overlaps.
"""
from __future__ import annotations

import json
import sys

import cv2
import numpy as np

from common import ref_dir, video_path

# Tile geometry follows the video's aspect ratio (set per video in make_sheets).
GEOM = {"w": 180, "h": 320, "cols": 6}
TILES_PER_SHEET, MIN_TILES, MAX_TILES, TILES_PER_SECOND = 18, 24, 144, 4


def activity(path):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    prev, diffs = None, []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(frame, (96, 170)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        diffs.append(0.0 if prev is None else float(np.abs(g - prev).mean()))
        prev = g
    cap.release()
    return np.array(diffs), fps


def find_bursts(act, fps, cuts):
    sm = np.convolve(act, np.ones(3) / 3, mode="same")
    thr = max(1.5, 0.2 * float(np.percentile(sm, 95)))
    on = sm > thr
    bursts, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and (on[j] or (j + int(0.25 * fps) < len(on) and on[j:j + int(0.25 * fps)].any())):
                j += 1
            if (j - i) / fps >= 0.12:
                seg = sm[i:j]
                start, end = i / fps, j / fps
                bursts.append({
                    "start": round(start, 2), "end": round(end, 2),
                    "peak": round(float(seg.max()), 1), "energy": round(float(seg.sum() / fps), 2),
                    "is_cut": any(abs(c - start) < 0.15 or start <= c <= end and (end - start) < 0.4 for c in cuts),
                })
            i = j
        else:
            i += 1
    return bursts, float(thr)


def tile(cap, fps, t, label):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
    ok, frame = cap.read()
    img = cv2.resize(frame, (GEOM["w"], GEOM["h"])) if ok else np.zeros((GEOM["h"], GEOM["w"], 3), np.uint8)
    cv2.rectangle(img, (0, 0), (74, 18), (0, 0, 0), -1)
    cv2.putText(img, label, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def sheet(cap, fps, times, path):
    tiles = [tile(cap, fps, t, f"{t:5.2f}s") for t in times]
    cols = GEOM["cols"]
    while len(tiles) % cols:
        tiles.append(np.zeros((GEOM["h"], GEOM["w"], 3), np.uint8))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(str(path), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


def make_sheets(ref_id: str) -> dict:
    d = ref_dir(ref_id)
    m = json.loads((d / "measurements.json").read_text())
    path = video_path(ref_id)
    act, fps = activity(path)
    bursts, thr = find_bursts(act, fps, m["cuts"])

    ratio = m["width"] / m["height"]
    if ratio > 1.15:
        GEOM.update(w=320, h=180, cols=4)      # landscape
    elif ratio > 0.87:
        GEOM.update(w=240, h=240, cols=5)      # square-ish
    else:
        GEOM.update(w=180, h=320, cols=6)      # portrait
    out = d / "sheets"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.jpg"):
        old.unlink()
    cap = cv2.VideoCapture(str(path))
    dur = m["duration_s"]

    step = max(1, int(np.ceil(dur / 36)))  # overview: ~1 frame per second, at most 36 tiles
    sheet(cap, fps, [min(t, dur - 0.05) for t in np.arange(0, dur, step)], out / "overview.jpg")

    # Motion-weighted sampling: equal slices of cumulative activity between tiles.
    n_tiles = int(min(MAX_TILES, max(MIN_TILES, round(dur * TILES_PER_SECOND))))
    weight = 1.0 + np.clip(act, 0, 20) / 4.0          # static = 1, fast motion = up to 6
    cum = np.cumsum(weight)
    targets = (np.arange(n_tiles) + 0.5) * cum[-1] / n_tiles
    idx = np.unique(np.searchsorted(cum, targets))
    times = [min(i / fps, dur - 0.05) for i in idx]
    sheets = []
    for n, k in enumerate(range(0, len(times), TILES_PER_SHEET), 1):
        chunk = times[k:k + TILES_PER_SHEET]
        name = f"sheet_{n:02d}_{chunk[0]:05.2f}-{chunk[-1]:05.2f}s.jpg"
        sheet(cap, fps, chunk, out / name)
        sheets.append({"file": name, "start": round(chunk[0], 2), "end": round(chunk[-1], 2), "tiles": len(chunk)})
    cap.release()

    res = {"activity_threshold": round(thr, 2), "bursts": bursts, "sheets": sheets}
    (d / "motion.json").write_text(json.dumps(res, indent=2))
    print(f"[sheets] {len(bursts)} motion bursts; {len(sheets)} sheets ({len(times)} frames) + overview in {out}")
    return res


if __name__ == "__main__":
    make_sheets(sys.argv[1])
