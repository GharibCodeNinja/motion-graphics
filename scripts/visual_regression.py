"""Compare what a composition looks like against a reference, frame by frame.

    python scripts/visual_regression.py <project> --against <other-project> [--times 0.5,3,7.2,...]
    python scripts/visual_regression.py <project> --golden tests/golden/<name> [--update]

Snapshots the project at the given moments (default: 40 evenly spread, plus every scene's middle when kit_manifest.json exists) with the
pinned HyperFrames CLI and compares each frame with the same moment of the other project, or with a stored golden frame. A frame is
"different" when more than 1.5 percent of its pixels differ by more than 24 levels. Exit status 1 when any frame is different.
--update stores the current frames as the golden set (small JPEGs, committed to git) so that a later refactor cannot silently change the look.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from common import ROOT

HF = "hyperframes@0.8.189"


def snapshot(project: Path, times: list[float]) -> dict[float, Path]:
    arg = ",".join(f"{t:g}" for t in times)
    r = subprocess.run(["npx", "-y", HF, "snapshot", "--at", arg], cwd=project, capture_output=True, text=True)
    out = {}
    for m in re.finditer(r"(\S+frame-\d+-at-([\d.]+)s\.png)", r.stdout):
        p = Path(m.group(1))
        out[float(m.group(2))] = p if p.is_absolute() else project / p
    if not out:
        raise SystemExit("snapshot produced no frames:\n" + (r.stdout + r.stderr)[-800:])
    return out


def default_times(project: Path) -> list[float]:
    man = project / "kit_manifest.json"
    dur = float(json.loads((project / "timeline.json").read_text())["duration_s"])
    ts = {round(dur * i / 40, 2) for i in range(1, 40)}
    if man.exists():
        for b in json.loads(man.read_text())["beats"]:
            ts.update(round(t, 2) for t in b["key_times"])
    return sorted(t for t in ts if 0 < t < dur)


def diff(a: np.ndarray, b: np.ndarray, soft: bool = False) -> tuple[float, float]:
    """Fraction of pixels that differ clearly, and the mean difference. soft=True is for a stored (downscaled, JPEG) frame: both sides are
    reduced to the stored size with area averaging and lightly blurred, and the tolerance is higher, so compression and resampling noise on
    text edges does not count while a moved or missing element still does."""
    if a.shape != b.shape:
        a = cv2.resize(a, (b.shape[1], b.shape[0]), interpolation=cv2.INTER_AREA)
    if soft:
        a, b = cv2.GaussianBlur(a, (0, 0), 1.6), cv2.GaussianBlur(b, (0, 0), 1.6)
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    return float((d > (40 if soft else 24)).mean()), float(d.mean())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--against")
    ap.add_argument("--golden")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--times")
    ap.add_argument("--threshold", type=float, default=0.015)
    a = ap.parse_args()
    project = Path(a.project)
    times = [float(x) for x in a.times.split(",")] if a.times else default_times(project)
    mine = snapshot(project, times)
    if a.golden:
        gdir = ROOT / a.golden if not Path(a.golden).is_absolute() else Path(a.golden)
        if a.update:
            shutil.rmtree(gdir, ignore_errors=True)
            gdir.mkdir(parents=True)
            for t, p in mine.items():
                im = cv2.imread(str(p))
                cv2.imwrite(str(gdir / f"{t:07.2f}.jpg"), cv2.resize(im, (360, int(im.shape[0] * 360 / im.shape[1]))), [cv2.IMWRITE_JPEG_QUALITY, 80])
            print(f"[golden] stored {len(mine)} frames in {gdir}")
            return
        ref = {float(p.stem): p for p in gdir.glob("*.jpg")}
        pairs = [(t, mine[t], ref[t]) for t in sorted(mine) if t in ref]
    else:
        other = snapshot(Path(a.against), times)
        pairs = [(t, mine[t], other[t]) for t in sorted(mine) if t in other]
    bad = []
    rows = []
    for t, pa, pb in pairs:
        A, B = cv2.imread(str(pa)), cv2.imread(str(pb))
        frac, mean = diff(A, B, soft=bool(a.golden))
        rows.append((t, frac, mean))
        if frac > a.threshold:
            bad.append((t, frac))
    worst = max(rows, key=lambda r: r[1])
    print(f"[regression] {len(rows)} frames compared; worst {worst[1] * 100:.2f}% of pixels differ at {worst[0]:.2f}s (threshold {a.threshold * 100:.1f}%)")
    for t, frac in bad:
        print(f"   DIFFERENT at {t:6.2f}s: {frac * 100:5.2f}% of pixels")
    print("[regression]", "PASS" if not bad else f"FAIL ({len(bad)} frames)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
