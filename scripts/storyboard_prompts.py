"""Write storyboard_prompts.md for the images a script needs, but only if it needs any.

    python scripts/storyboard_prompts.py <project-dir> [--style <style-id>]

Reads script.md (beats whose asset is gen:<id>), brief.json (brand colors, tone) and, if given, the style
card (palette and the 'Required assets' section) so the images match the look the video will have.
Writes one prompt per image with a filename to save it as. Prints nothing and writes nothing when no beat
needs a generated image. The prompts are a starting point; the director refines the wording.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from common import STYLES
from script_check import check, parse

ASPECT_SIZE = {"9:16": "1080x1920 (vertical 9:16)", "16:9": "1920x1080 (landscape 16:9)", "1:1": "1080x1080 (square)"}


def style_notes(style_id: str | None) -> tuple[str, str]:
    if not style_id:
        return "", ""
    p = STYLES / style_id / "style.md"
    if not p.exists():
        sys.exit(f"unknown style {style_id}")
    t = p.read_text()
    look = re.search(r"## Color and look\n(.*?)\n## ", t, re.S)
    req = re.search(r"## Required assets\n(.*?)\n## ", t, re.S)
    return (look.group(1).strip() if look else ""), (req.group(1).strip() if req else "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--style")
    a = ap.parse_args()
    proj = Path(a.project)
    res = check(proj / "script.md")
    gen = res["asset_needs"]["gen"]
    if not gen:
        print("[storyboard] no generated images needed; nothing written")
        return
    fm, beats = parse(proj / "script.md")
    by_n = {b["n"]: b for b in beats}
    brief = json.loads((proj / "brief.json").read_text())
    ans = brief.get("answers", brief)
    brand = ans.get("brand", {})
    look, req = style_notes(a.style)
    size = ASPECT_SIZE.get(fm.get("format", "9:16"), "")
    colors = ", ".join(brand.get("colors", [])) or "match the chosen palette"
    lines = [f"# Storyboard image prompts: {fm.get('title', proj.name)}", "",
             f"Format {size}. Brand colors: {colors}. Tone: {', '.join(ans.get('tone', [])) or 'per brief'}."]
    if a.style:
        lines += ["", f"Look to match (from the `{a.style}` style): {look or '(none recorded)'}"]
    lines += ["", "Save each image into `assets/images/` with the filename shown, then tell the director.", ""]
    for g in gen:
        b = by_n[g["beat"]]
        cutout = bool(re.search(r"cut ?out|isolated|transparent|sticker|product", b["visual"], re.I))
        lines += [f"## {g['id']}  (beat {g['beat']}, {g['time']}s)",
                  f"- **Filename:** `{g['id']}.png`" + ("  (transparent background)" if cutout else ""),
                  f"- **What the viewer sees:** {b['visual']}",
                  f"- **Prompt:** {b['visual'].rstrip('.')}. {('Isolated on a transparent background, soft studio lighting, clean edges. ' if cutout else '')}"
                  f"Composition for {size}, subject centered with safe margins, text-free. Palette: {colors}."
                  + (f" Style cues: {look.splitlines()[0]}" if look else ""),
                  "- **Avoid:** text, logos, watermarks, extra fingers or limbs, busy backgrounds behind the subject.", ""]
    if req:
        lines += ["---", f"Asset checklist from the `{a.style}` style card:", "", req, ""]
    (proj / "storyboard_prompts.md").write_text("\n".join(lines))
    print(f"[storyboard] wrote {len(gen)} prompts to {proj / 'storyboard_prompts.md'}")


if __name__ == "__main__":
    main()
