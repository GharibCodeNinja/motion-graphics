"""Build a short sample video with a chosen treatment, so you can SEE a style (or a mix of styles) before committing to it.

    python scripts/mix_preview.py <primary-style> [--borrow axis=style ...] [--lang en|ar] [--format 9:16|1:1|16:9] [--name NAME] [--no-qa]
    python scripts/mix_preview.py grunge-paper-kinetic-type --borrow motion=neon-purple-glow-motivation-reel --borrow depth=dark-glow-glass-ui-voiceover-promo

Axes: palette, type, motion, shape, depth, layout, transitions, texture. Builds projects/_mix_preview/<name> with the same seven placeholder beats
(statement, list_reveal, stat_reveal, ui_card, compare_split, quote_card, statement), runs the frame QA, and writes a contact sheet.
Prints the coherence notes (what tends to clash in this mix) and where each axis came from.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from hfkit import treatment as tr  # noqa: E402

SAMPLE = ROOT / "scripts" / "hfkit" / "sample_storyboard.json"


def sample_storyboard(treatment: dict, lang: str, fmt: str, colors: dict | None = None) -> dict:
    s = json.loads(SAMPLE.read_text())[lang]
    return {"title": s["title"], "format": fmt, "language": s["language"], "direction": s["direction"], "treatment": treatment, **({"colors": colors} if colors else {}),
            "grid": {"period": 0.5, "offset": 0.0}, "vars": {}, "duration": "22.0", "beats": s["beats"]}


def contact_sheet(project: Path, label: str, out: Path) -> None:
    from visual_regression import snapshot
    man = json.loads((project / "kit_manifest.json").read_text())
    times = sorted({round(t, 2) for b in man["beats"] for t in b["key_times"][:2]})
    shots = snapshot(project, times)
    tiles = []
    for t in times:
        im = cv2.imread(str(shots[min(shots, key=lambda k: abs(k - t))]))
        tw = 200 if im.shape[0] >= im.shape[1] else 340
        im = cv2.resize(im, (tw, int(im.shape[0] * tw / im.shape[1])), interpolation=cv2.INTER_AREA)
        tiles.append(im)
    cols = 7
    h = max(t.shape[0] for t in tiles)
    w = max(t.shape[1] for t in tiles)
    pad = lambda t: cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, w - t.shape[1], cv2.BORDER_CONSTANT)
    rows = [np.hstack([pad(t) for t in tiles[i:i + cols]] + [np.zeros((h, w, 3), np.uint8)] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
    sheet = np.vstack(rows)
    bar = np.zeros((34, sheet.shape[1], 3), np.uint8)
    cv2.putText(bar, label[:150], (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    cv2.imwrite(str(out), np.vstack([bar, sheet]), [cv2.IMWRITE_JPEG_QUALITY, 85])


def run(primary: str, borrow: dict[str, str], lang: str = "en", fmt: str = "9:16", name: str | None = None, qa: bool = True, sheet: bool = True, colors: dict | None = None) -> dict:
    from kit_build import build
    t = tr.compose(primary, borrow)
    if not name:
        import hashlib
        name = t["id"].split("+")[0][:40] + ("-mix-" + hashlib.md5(json.dumps(borrow, sort_keys=True).encode()).hexdigest()[:6] if borrow else "")
        name += f"-{lang}" + ("" if fmt == "9:16" else "-" + fmt.replace(":", "x")) + ("-brand" if colors else "")
    project = ROOT / "projects" / "_mix_preview" / name
    project.mkdir(parents=True, exist_ok=True)
    (project / "storyboard.json").write_text(json.dumps(sample_storyboard({"primary": primary, "borrow": borrow}, lang, fmt, colors), ensure_ascii=False, indent=1))
    build(project, vendor=True)   # offline sandbox: the CDN is unreachable, so previews need the local GSAP and fonts
    result = {"project": str(project), "treatment": t, "errors": [], "warnings": []}
    if qa:
        from frame_qa import run as qa_run
        issues, _ = qa_run(project, "reels" if fmt == "9:16" else "none", 25)
        result["errors"] = [i for i in issues if i["severity"] == "error"]
        result["warnings"] = [i for i in issues if i["severity"] == "warn"]
    if sheet:
        contact_sheet(project, f"{t['id']}  |  {tr.describe(t)[:90]}", project / "contact_sheet.jpg")
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("primary")
    ap.add_argument("--borrow", action="append", default=[], metavar="AXIS=STYLE")
    ap.add_argument("--lang", default="en", choices=["en", "ar"])
    ap.add_argument("--format", default="9:16", choices=["9:16", "1:1", "16:9"])
    ap.add_argument("--name")
    ap.add_argument("--no-qa", action="store_true")
    ap.add_argument("--brand", metavar="PROJECT", help="use the brand colours of this project's brief.json")
    a = ap.parse_args()
    borrow = dict(b.split("=", 1) for b in a.borrow)
    colors = None
    if a.brand:
        colors = tr.brand_colors(json.loads((Path(a.brand) / "brief.json").read_text())["answers"]["brand"]["colors"]) or None
    r = run(a.primary, borrow, a.lang, a.format, a.name, qa=not a.no_qa, colors=colors)
    t = r["treatment"]
    print(f"[mix] {t['id']}: {tr.describe(t)}")
    print("[mix] axes from:", ", ".join(f"{k}<-{v}" for k, v in t["provenance"].items() if v != a.primary) or "(all from the primary style)")
    print(f"[mix] coherence {t['coherence']['score']}/100" + "".join(f"\n       - {n}" for n in t["coherence"]["notes"]))
    for i in r["errors"] + r["warnings"][:8]:
        print(f"  {i['severity'].upper():5} {i['kind']:18} {i['message']}")
    print(f"[mix] frame QA: {len(r['errors'])} error(s), {len(r['warnings'])} warning(s)")
    print(f"[mix] contact sheet: {r['project']}/contact_sheet.jpg")


if __name__ == "__main__":
    main()
