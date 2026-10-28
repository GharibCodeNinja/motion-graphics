"""Self-test of the media components (media_window, cutout_parallax), the cut-out tool and the transitions, using the dummy client's drawn assets.

    python scripts/selftest_media.py

Checks: every frame shape (card, circle, arch, full) and the cut-out scene build under treatments with five different entrances (slam, pop, slide, mask,
blur); the frame QA reports 0 errors; `npx hyperframes check` (lint, layout and contrast) passes (this is the gate that caught a CSS-transform conflict in the transition
overlays and the cut-out's deliberate text-behind-subject overlap); a missing image stops the build with a message that names the folder; the picture is really on screen (the frame is not flat colour); and
scripts/cutout.py reproduces a known outline with an overlap of at least 0.9.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

PROJECT = ROOT / "projects" / "_selftest_media"
TREATMENTS = {"slam": "mono-beat-flip-kinetic-type", "pop": "crimson-gradient-brand-growth-promo", "slide": "pastel-saas-explainer",
              "mask": "grunge-paper-kinetic-type", "blur": "dark-glow-glass-ui-voiceover-promo", "iris": "product-cutout-circle-wipe-ad"}
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def storyboard(style: str) -> dict:
    img = lambda n: f"assets/images/{n}.png"
    return {"title": "media test", "format": "9:16", "language": "en", "direction": "ltr", "treatment": {"primary": style}, "grid": {"period": 0.5}, "duration": "17.0",
            "beats": [
                {"id": "card", "component": "media_window", "at": 0, "end": 3.0, "bg": "dark", "concept": "framed photo", "params": {"image": img("kiln"), "caption": "Out of the fire", "label": "01", "frame": "card"}},
                {"id": "circle", "component": "media_window", "at": 3.0, "end": 6.0, "bg": "light", "concept": "circle frame", "params": {"image": img("wheel"), "caption": "Shaped by hand", "frame": "circle"}},
                {"id": "arch", "component": "media_window", "at": 6.0, "end": 9.0, "bg": "dark", "concept": "arch frame", "params": {"image": img("shelf"), "caption": "Three glazes", "frame": "arch"}},
                {"id": "full", "component": "media_window", "at": 9.0, "end": 12.0, "bg": "dark", "concept": "full bleed", "params": {"image": img("kiln"), "caption": "Edge to edge", "frame": "full"}},
                {"id": "cut", "component": "cutout_parallax", "at": 12.0, "end": 17.0, "bg": "light", "concept": "subject in front of words",
                 "params": {"cutout": img("mug-cutout"), "backdrop": img("backdrop"), "words": ["Autumn", "Drop"], "caption": "Hand-thrown"}}]}


def main() -> None:
    from frame_qa import run as qa_run
    from kit_build import build
    from visual_regression import snapshot
    PROJECT.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "tests" / "dummy_client" / "make_assets.py"), str(PROJECT)], capture_output=True, text=True)
    check("dummy assets are drawn", r.returncode == 0 and (PROJECT / "assets" / "images" / "mug-cutout.png").exists(), (r.stderr or "")[-200:])
    for enter, style in TREATMENTS.items():
        (PROJECT / "storyboard.json").write_text(json.dumps(storyboard(style), indent=1))
        build(PROJECT, vendor=False)
        issues, _ = qa_run(PROJECT, "reels", 25)
        errs = [i for i in issues if i["severity"] == "error"]
        check(f"{enter} ({style}): frame QA", not errs, "; ".join(e["message"][:90] for e in errs[:2]))
        chk = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "check"], cwd=PROJECT, capture_output=True, text=True)
        bad = [l.strip()[:150] for l in (chk.stdout + chk.stderr).splitlines() if "✗" in l]
        check(f"{enter}: HyperFrames check (lint, layout, contrast)", chk.returncode == 0 and not bad, "; ".join(bad[:2]))
        if enter == "slam":
            shots = snapshot(PROJECT, [2.4, 5.4, 11.4, 15.2])
            for t, name in ((2.4, "card"), (5.4, "circle"), (11.4, "full"), (15.2, "cutout")):
                im = cv2.imread(str(shots[min(shots, key=lambda k: abs(k - t))]))
                check(f"the picture is on screen ({name})", float(im.std(axis=(0, 1)).mean()) > 28, f"pixel spread {float(im.std(axis=(0, 1)).mean()):.0f}")
    bad = storyboard(TREATMENTS["slam"])
    bad["beats"][0]["params"]["image"] = "assets/images/nope.png"
    (PROJECT / "storyboard.json").write_text(json.dumps(bad))
    try:
        build(PROJECT, vendor=False)
        check("a missing image stops the build", False, "it built")
    except SystemExit as e:
        check("a missing image stops the build", "assets/images" in str(e) and "nope.png" in str(e), str(e)[:120])
    r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "scripts" / "cutout.py"), str(PROJECT / "assets/images/mug-photo.png"), str(PROJECT / "assets/images/mug-auto.png"),
                        "--check", str(PROJECT / "assets/images/mug-cutout.png")], capture_output=True, text=True)
    check("cutout.py reproduces a known outline (overlap >= 0.9)", r.returncode == 0, r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr[-150:])
    # SAM 2 (opt-in): what can be tested without PyTorch is the click-point choice, the point syntax and the fallback
    sys.path.insert(0, str(ROOT / "scripts"))
    import cutout_sam
    img = cv2.imread(str(PROJECT / "assets/images/mug-photo.png"))
    truth = cv2.imread(str(PROJECT / "assets/images/mug-cutout.png"), cv2.IMREAD_UNCHANGED)[:, :, 3] > 127
    pts, lbl = cutout_sam.pick_points(img)
    check("SAM click points: positives are on the subject, negatives on the background", len(pts) >= 2 and all(bool(truth[y, x]) == bool(l) for (x, y), l in zip(pts, lbl)), f"{list(zip(map(tuple, pts), lbl))}")
    try:
        cutout_sam.parse_points("10,20,2")
        check("SAM points with a bad label are refused", False)
    except SystemExit:
        check("SAM points with a bad label are refused", True)
    have_torch = True
    try:
        import torch  # noqa: F401
    except ImportError:
        have_torch = False
    if not have_torch:
        r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "scripts" / "cutout.py"), str(PROJECT / "assets/images/mug-photo.png"), str(PROJECT / "assets/images/mug-sam.png"), "--engine", "sam"], capture_output=True, text=True)
        check("--engine sam without PyTorch stops and says what to install", r.returncode != 0 and "pip install torch" in (r.stdout + r.stderr), (r.stdout + r.stderr).strip()[-120:])
        r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "scripts" / "cutout.py"), str(PROJECT / "assets/images/mug-photo.png"), str(PROJECT / "assets/images/mug-auto2.png"), "--engine", "auto",
                            "--check", str(PROJECT / "assets/images/mug-cutout.png")], capture_output=True, text=True)
        check("--engine auto without PyTorch falls back to GrabCut (overlap >= 0.9)", r.returncode == 0 and "using GrabCut" in r.stdout, r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr[-150:])
    else:
        print("  note: PyTorch is installed; the SAM 2 run itself is not part of this test (it downloads a model); try it by hand with scripts/cutout.py --engine sam --allow-download")
    print(f"[media] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
