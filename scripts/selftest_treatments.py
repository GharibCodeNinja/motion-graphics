"""Check that every style's treatment builds the sample video cleanly, that mixes and per-beat styles work, and that treatments really differ.

    python scripts/selftest_treatments.py [--quick]

--quick: 4 styles + 1 mix + a per-beat style swap + Arabic + 1:1 and 16:9 (about 4 minutes). Full: every style (about 15 minutes).
For each build the frame QA must report 0 errors and `hyperframes check` must pass. Then the treatments are compared pairwise: no two styles may share the same fingerprint on more than
6 of 9 features (so the library keeps real variety), and the sample builds of different styles must produce visibly different frames.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from hfkit import treatment as tr  # noqa: E402
from hfkit.fingerprint import treatment_features  # noqa: E402
from mix_preview import run, sample_storyboard  # noqa: E402

QUICK = ["grunge-paper-kinetic-type", "dark-glow-glass-ui-voiceover-promo", "crimson-grayscale-object-type", "pastel-saas-explainer"]
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def hf_check(project: Path) -> tuple[bool, str]:
    """`hyperframes check` (lint, layout, contrast): the gate that sees CSS-transform conflicts and hidden text, which the frame QA cannot."""
    r = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "check"], cwd=project, capture_output=True, text=True)
    bad = [l.strip()[:140] for l in (r.stdout + r.stderr).splitlines() if "✗" in l]
    return r.returncode == 0 and not bad, "; ".join(bad[:2])


def frame_signature(project: Path) -> np.ndarray:
    from visual_regression import snapshot
    shots = snapshot(project, [1.2, 4.6, 7.8])
    sig = []
    for p in sorted(shots.values()):
        im = cv2.resize(cv2.imread(str(p)), (36, 64), interpolation=cv2.INTER_AREA).astype(np.float32)
        sig.append(im.ravel())
    return np.concatenate(sig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    styles = QUICK if a.quick else sorted(tr.all_styles())
    sigs: dict[str, np.ndarray] = {}
    print(f"[treatments] building the sample under {len(styles)} style(s)")
    for sid in styles:
        r = run(sid, {}, "en", "9:16", qa=True, sheet=False)
        check(f"{sid}: frame QA", not r["errors"], "; ".join(e["message"][:90] for e in r["errors"][:2]))
        ok, why = hf_check(Path(r["project"]))
        check(f"{sid}: HyperFrames check", ok, why)
        sigs[sid] = frame_signature(Path(r["project"]))
    print("[treatments] a mix, in Arabic")
    r = run("heavy-type-food-brand-identity-film", {"motion": "duotone-silhouette-story-short", "depth": "pastel-saas-explainer", "palette": "neon-purple-glow-motivation-reel"}, "ar", "9:16", qa=True, sheet=False)
    check("mix + Arabic: frame QA", not r["errors"], "; ".join(e["message"][:90] for e in r["errors"][:2]))
    check("mix records where each axis came from", r["treatment"]["provenance"]["motion"] == "duotone-silhouette-story-short" and r["treatment"]["provenance"]["type"] == "heavy-type-food-brand-identity-film")
    for fmt in ("1:1", "16:9"):
        r = run("dark-glow-glass-ui-voiceover-promo", {}, "en", fmt, qa=True, sheet=False)
        check(f"format {fmt}: frame QA", not r["errors"], "; ".join(e["message"][:90] for e in r["errors"][:2]))
    print("[treatments] a beat that comes from another style")
    from kit_build import build
    project = ROOT / "projects" / "_mix_preview" / "perbeat"
    project.mkdir(parents=True, exist_ok=True)
    sb = sample_storyboard({"primary": "dark-glow-glass-ui-voiceover-promo"}, "en", "9:16")
    for b in sb["beats"]:
        if b["id"] == "cmp":
            b["style"] = "grunge-paper-kinetic-type"
        if b["id"] == "stat":
            b["treatment"] = {"borrow": {"motion": "neon-purple-glow-motivation-reel"}}
    (project / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=1))
    v, _ = build(project, vendor=False)
    html = (project / "index.html").read_text()
    t = json.loads((project / "treatment.json").read_text())
    got = {b["beat"]: b["treatment"] for b in t["beats"]}
    check("per-beat style swap is recorded", got["cmp"] == "grunge-paper-kinetic-type" and got["claim"] == t["id"], str(got))
    check("per-beat typography is scoped to its scene", html.count("Playfair Display") >= 1 and "Inter" in html)
    from frame_qa import run as qa_run
    issues, _ = qa_run(project, "reels", 25)
    errs = [i for i in issues if i["severity"] == "error"]
    check("per-beat style: frame QA", not errs, "; ".join(e["message"][:90] for e in errs[:2]))
    # variety
    names = list(styles)
    feats = {s: treatment_features(tr.fill(tr.load(s))) for s in tr.all_styles()}
    worst = max(((sum(1 for k in feats[a_] if feats[a_][k] == feats[b_][k]), a_, b_) for i, a_ in enumerate(feats) for b_ in list(feats)[i + 1:]), default=(0, "", ""))
    check("no two styles share more than 6 of 9 treatment features", worst[0] <= 6, f"closest pair {worst[1]} / {worst[2]} share {worst[0]}")
    if len(sigs) >= 3:
        d = [(float(np.abs(sigs[x] - sigs[y]).mean()), x, y) for i, x in enumerate(names) for y in names[i + 1:]]
        low = min(d)
        check("sample frames of different styles differ visibly", low[0] > 6.0, f"closest pair {low[1]} / {low[2]}: mean pixel difference {low[0]:.1f}")
    print(f"[treatments] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)} in {time.time() - t0:.0f}s")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
