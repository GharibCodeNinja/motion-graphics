"""Do six very different briefs come out as six different-looking videos?

    python scripts/selftest_variety.py [--only NAME]

tests/variety/<name>/ holds a fictional brief and storyboard (restaurant teaser, law-firm myth-buster, fitness countdown, nonprofit story in Arabic,
square product teaser, 16:9 personal-brand manifesto). For each one this script asks mix.py for options, applies the one the fixture names, makes the
middle beat come from another style, builds it, runs the frame QA (0 errors required), and compares the fingerprints of all six: no pair may be
as close as 0.55. It writes projects/_variety/variety_sheet.jpg (one row of key frames per video) for a look by eye.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from hfkit import treatment as tr  # noqa: E402
from hfkit.fingerprint import similarity, structure  # noqa: E402
from kit_build import build  # noqa: E402
from mix import suggest  # noqa: E402

FIX = ROOT / "tests" / "variety"
OUT = ROOT / "projects" / "_variety"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    from frame_qa import run as qa_run
    from visual_regression import snapshot
    names = [p.name for p in sorted(FIX.iterdir()) if p.is_dir() and (not a.only or p.name == a.only)]
    built, failures = {}, []
    chosen: list[dict] = []          # the treatments picked so far: each new brief must get a look that is not close to them
    for name in names:
        brief = json.loads((FIX / name / "brief.json").read_text())
        sb = json.loads((FIX / name / "storyboard.json").read_text())
        opts = {o["name"]: o for o in suggest(brief, 3, avoid=chosen)}
        pick = opts.get(sb["_option"]) or opts["Faithful"]
        sb["treatment"] = {"primary": pick["primary"], **({"borrow": pick["borrow"]} if pick["borrow"] else {})}
        other = (opts["Bold"] if pick["name"] != "Bold" else opts["Faithful"])["primary"]
        mid = sb["beats"][len(sb["beats"]) // 2]
        if other != pick["primary"]:
            mid["style"] = other
        project = OUT / name
        shutil.rmtree(project, ignore_errors=True)
        project.mkdir(parents=True)
        (project / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=1))
        v, manifest = build(project, vendor=False)
        t = json.loads((project / "treatment.json").read_text())
        issues, _ = qa_run(project, "reels" if sb["format"] == "9:16" else "none", 25)
        errs = [i for i in issues if i["severity"] == "error"]
        print(f"  {'ok  ' if not errs else 'FAIL'} {name:26} {sb['_structure']:18} {pick['name']:8} {t['id'][:46]:46} mid beat '{mid['id']}' from {mid.get('style', 'same')}"
              + ("; " + "; ".join(e["message"][:80] for e in errs[:2]) if errs else ""))
        if errs:
            failures.append(f"{name}: QA")
        built[name] = (t, structure(sb), manifest, project, sb)
        chosen.append(tr.compose(pick["primary"], pick["borrow"]))
    ks = list(built)
    worst = (0.0, "", "")
    for i, x in enumerate(ks):
        for y in ks[i + 1:]:
            s, _ = similarity(built[x][0], built[x][1], built[y][0], built[y][1])
            worst = max(worst, (s, x, y))
    if len(ks) > 1:
        ok = worst[0] < 0.55
        print(f"  {'ok  ' if ok else 'FAIL'} closest pair {worst[1]} / {worst[2]}: similarity {worst[0]:.2f} (limit 0.55)")
        if not ok:
            failures.append("similarity")
    rows = []
    for name in ks:
        t, _, manifest, project, sb = built[name]
        times = sorted({round(tm, 2) for b in manifest for tm in b["key_times"][:1]})[:7]
        shots = snapshot(project, times)
        tiles = []
        for tm in times:
            im = cv2.imread(str(shots[min(shots, key=lambda k: abs(k - tm))]))
            im = cv2.resize(im, (int(im.shape[1] * 300 / im.shape[0]), 300), interpolation=cv2.INTER_AREA)
            tiles.append(im)
        row = np.hstack(tiles)
        bar = np.zeros((30, row.shape[1], 3), np.uint8)
        cv2.putText(bar, f"{name} | {sb['_structure']} | {tr.describe(t)[:110]}", (6, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        rows.append(np.vstack([bar, row]))
    width = max(r.shape[1] for r in rows)
    rows = [cv2.copyMakeBorder(r, 0, 0, 0, width - r.shape[1], cv2.BORDER_CONSTANT) for r in rows]
    cv2.imwrite(str(OUT / "variety_sheet.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print(f"[variety] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}; sheet: {OUT / 'variety_sheet.jpg'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
