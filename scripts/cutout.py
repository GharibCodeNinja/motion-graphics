"""Cut a subject out of a photo that has a fairly plain background (a product on a table or a seamless sheet, a person against a wall).

    python scripts/cutout.py <photo> <out.png> [--margin 0.04] [--rect x,y,w,h] [--feather 2] [--check <true-alpha.png>] [--engine grabcut|sam|auto] [--points "x,y,1;x,y,0"] [--allow-download]

Method: OpenCV GrabCut, started from a rectangle (the whole picture minus a margin, or --rect around the subject), then the biggest connected region is kept,
small holes are closed (large ones, like the gap in a handle, are kept), and the edge is feathered. It is a classical method, not a learned one: it works well on clear subjects against a plain or softly
shaded background and badly on busy backgrounds, hair, glass or a subject the same colour as the background. ALWAYS look at the result. For hard photos
a soft shadow under the subject is often kept as part of it; for hard photos use a dedicated background-removal tool and give this kit the PNG.
--engine sam uses SAM 2 (scripts/cutout_sam.py: opt-in, needs PyTorch, not tested on the machine it was written on); auto tries it and falls back to GrabCut with a message.
--check compares the result with a known alpha mask (a PNG with transparency) and prints the overlap (IoU); the test fixtures use it.
"""
from __future__ import annotations

import argparse
import sys

import cv2
import numpy as np


def drop_enclosed_backdrop(img: np.ndarray, fg: np.ndarray, tol: float = 13.0) -> np.ndarray:
    """GrabCut cannot see a gap that is enclosed by the subject (the inside of a handle, a ring) as background. Sample the backdrop colours from the picture's
    border, and remove foreground regions that are made of those colours and are big enough to be a real gap."""
    h, w = fg.shape
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    ring = max(2, int(min(h, w) * 0.03))
    edge = np.concatenate([lab[:ring].reshape(-1, 3), lab[-ring:].reshape(-1, 3), lab[:, :ring].reshape(-1, 3), lab[:, -ring:].reshape(-1, 3)])
    _, _, centers = cv2.kmeans(edge, 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    dist = np.min([np.linalg.norm(lab - c, axis=2) for c in centers], axis=0)
    cand = ((dist < tol) & (fg > 0)).astype(np.uint8) * 255
    cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab_c, stats, _ = cv2.connectedComponentsWithStats(cand)
    out = fg.copy()
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > 0.004 * float((fg > 0).sum()):
            out[lab_c == i] = 0
    return out


def cutout(img: np.ndarray, margin: float = 0.04, rect: tuple[int, int, int, int] | None = None, feather: float = 2.0, iterations: int = 6) -> np.ndarray:
    h, w = img.shape[:2]
    scale = min(1.0, 900 / max(h, w))                       # GrabCut is slow on big pictures: work at <= 900 px and scale the mask back
    small = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA) if scale < 1 else img
    sh, sw = small.shape[:2]
    r = rect or (int(w * margin), int(h * margin), int(w * (1 - 2 * margin)), int(h * (1 - 2 * margin)))
    r = tuple(int(v * scale) for v in r)
    mask = np.zeros((sh, sw), np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(small, mask, r, bgd, fgd, iterations, cv2.GC_INIT_WITH_RECT)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    if n > 1:
        fg = np.where(lab == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])), 255, 0).astype(np.uint8)
    fg = drop_enclosed_backdrop(small, fg)
    k = max(3, int(min(sh, sw) * 0.012) | 1)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    # close small holes (specks inside the subject) but keep real ones, such as the gap inside a mug handle
    cnts, hier = cv2.findContours(fg, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(fg)
    area = float((fg > 0).sum())
    for i, c in enumerate(cnts):
        is_hole = hier[0][i][3] != -1
        if not is_hole:
            cv2.drawContours(filled, [c], -1, 255, -1)
    for i, c in enumerate(cnts):
        if hier[0][i][3] != -1 and cv2.contourArea(c) > 0.004 * area:
            cv2.drawContours(filled, [c], -1, 0, -1)
    alpha = cv2.resize(filled, (w, h), interpolation=cv2.INTER_LINEAR)
    if feather > 0:
        alpha = cv2.GaussianBlur(alpha, (0, 0), feather)
    out = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    out[:, :, 3] = alpha
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("out")
    ap.add_argument("--margin", type=float, default=0.04)
    ap.add_argument("--rect")
    ap.add_argument("--feather", type=float, default=2.0)
    ap.add_argument("--check")
    ap.add_argument("--engine", default="grabcut", choices=["grabcut", "sam", "auto"])
    ap.add_argument("--points")
    ap.add_argument("--allow-download", action="store_true")
    a = ap.parse_args()
    img = cv2.imread(a.photo)
    if img is None:
        raise SystemExit(f"cannot read {a.photo}")
    rect = tuple(int(x) for x in a.rect.split(",")) if a.rect else None
    out = None
    if a.engine in ("sam", "auto"):
        import cutout_sam
        try:
            pts, lbl = cutout_sam.parse_points(a.points) if a.points else cutout_sam.pick_points(img)
            out = cutout_sam.segment(img, pts, lbl, allow_download=a.allow_download)
            print("[cutout] engine: SAM 2")
        except cutout_sam.SamUnavailable as e:
            if a.engine == "sam":
                raise SystemExit(f"[cutout] {e}")
            print(f"[cutout] SAM 2 is not available ({e}); using GrabCut")
    if out is None:
        out = cutout(img, a.margin, rect, a.feather)
    cv2.imwrite(a.out, out)
    cover = float((out[:, :, 3] > 127).mean())
    print(f"[cutout] {a.out}: subject covers {cover * 100:.0f}% of the picture")
    if cover < 0.03 or cover > 0.92:
        print("[cutout] WARNING: the subject is very small or fills almost everything; look at the result and give --rect around the subject")
    if a.check:
        truth = cv2.imread(a.check, cv2.IMREAD_UNCHANGED)[:, :, 3] > 127
        got = out[:, :, 3] > 127
        iou = float((truth & got).sum() / max(1, (truth | got).sum()))
        print(f"[cutout] overlap with the known cut-out (IoU): {iou:.3f}")
        sys.exit(0 if iou >= 0.9 else 1)


if __name__ == "__main__":
    main()
