"""Check that a video loops cleanly: its last frame must look like its first.

    python scripts/loop_check.py <project-dir> [--tolerance 6]
    (kit_build.py runs this by itself when the storyboard has "loop": true)

A looping video (a website hero, a Reels loop, a GIF-like clip) jumps at the seam when the last frame differs from the first. This snapshots the composition at 0 s and one
frame before the end, compares them (mean absolute pixel difference on a 54 x 96 greyscale thumbnail, 0 to 255), and reports PASS under the tolerance.

How to make a loop: end on the opening look. Give the last beat the same background and layout as the first, hold the first beat's resting state on the last frame, and
keep the camera, grain and HUD in the same state. A hard cut from the last frame to the first is invisible only when the two match.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def difference(a: np.ndarray, b: np.ndarray) -> float:
    """Mean absolute difference of two images, compared as 54 x 96 greyscale thumbnails (0 = identical, 255 = black against white)."""
    def thumb(x):
        return cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) if x.ndim == 3 else x, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)
    return float(np.abs(thumb(a) - thumb(b)).mean())


def check(project: Path, tolerance: float = 6.0, fps: float = 30.0) -> tuple[float, bool]:
    from visual_regression import snapshot
    dur = float(json.loads((project / "timeline.json").read_text())["duration_s"])
    shots = snapshot(project, [0.0, round(dur - 1.5 / fps, 3)])
    ts = sorted(shots)
    first, last = cv2.imread(str(shots[ts[0]])), cv2.imread(str(shots[ts[-1]]))
    d = difference(first, last)
    return d, d <= tolerance


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--tolerance", type=float, default=6.0)
    a = ap.parse_args()
    d, ok = check(Path(a.project), a.tolerance)
    print(f"[loop] first frame against last frame: difference {d:.1f} of 255 (tolerance {a.tolerance:g}): {'PASS, the seam will not jump' if ok else 'FAIL, the loop will visibly jump at the seam (see the docstring: end on the opening look)'}")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
