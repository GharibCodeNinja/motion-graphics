"""Validate a script.md and summarise what it needs.

    python scripts/script_check.py <project-dir | script.md> [--json]

Checks: front matter, beat table parses, times contiguous from 0 to duration, hook inside 3 s, a CTA beat,
voiceover pace (words per second), on-screen text density, valid asset tags. Prints the asset needs
(what is provided, what must be generated) so the flow can decide whether storyboard prompts are required.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ASSET_RX = re.compile(r"^(html|user:[^\s]+|gen:[a-z0-9\-]+|stock:[a-z0-9\-]+)$")


def parse(path: Path) -> tuple[dict, list[dict]]:
    text = path.read_text()
    fm = {}
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, _, v = line.partition(":")
                fm[k.strip()] = v.split("#")[0].strip().strip('"')
    beats = []
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7 or not re.fullmatch(r"\d+", cells[0]):
            continue
        t = re.match(r"^([\d.]+)\s*[-–]\s*([\d.]+)$", cells[1])
        beats.append({"n": int(cells[0]), "start": float(t.group(1)) if t else None, "end": float(t.group(2)) if t else None,
                      "vo": cells[2], "text": cells[3], "visual": cells[4], "sfx": cells[5], "asset": cells[6], "raw_time": cells[1]})
    return fm, beats


def words(s: str) -> int:
    s = re.sub(r"\([^)]*\)", "", s)
    return len(re.findall(r"[\w’']+", s))


def check(path: Path) -> dict:
    fm, beats = parse(path)
    errors, warns = [], []
    dur = float(fm.get("duration_s", 0) or 0)
    if not dur:
        errors.append("front matter needs duration_s")
    if not beats:
        errors.append("no beats found in the Beats table")
    prev = 0.0
    for b in beats:
        if b["start"] is None:
            errors.append(f"beat {b['n']}: time '{b['raw_time']}' is not like 0.0-2.0")
            continue
        if abs(b["start"] - prev) > 0.051:
            errors.append(f"beat {b['n']}: starts at {b['start']} but the previous beat ended at {prev}")
        if b["end"] <= b["start"]:
            errors.append(f"beat {b['n']}: end must be after start")
        prev = b["end"]
        if not ASSET_RX.match(b["asset"]):
            errors.append(f"beat {b['n']}: asset '{b['asset']}' must be html, user:<file>, gen:<id> or stock:<id>")
        d = b["end"] - b["start"]
        if fm.get("voiceover", "none") != "none" and d > 0:
            wps = words(b["vo"]) / d
            if wps > 3.4:
                warns.append(f"beat {b['n']}: voiceover is {wps:.1f} words/s, too fast to follow (aim for 2.2 to 3.0)")
        tw = words(b["text"])
        if d > 0 and tw / d > 4.5 and tw > 3:
            warns.append(f"beat {b['n']}: {tw} on-screen words in {d:.1f}s is too much to read")
    if beats and dur and abs(prev - dur) > 0.3:
        errors.append(f"beats end at {prev}s but duration_s is {dur:g}")
    if beats and beats[0]["end"] and beats[0]["end"] > 3.2:
        warns.append("the hook beat is longer than 3 s; short-form viewers decide in the first 2 to 3 s")
    if not re.search(r"## CTA\s+\S", path.read_text()):
        warns.append("no CTA section")
    needs = {"html": 0, "user": [], "gen": [], "stock": []}
    for b in beats:
        k, _, v = b["asset"].partition(":")
        if k == "html":
            needs["html"] += 1
        elif k in needs:
            needs[k].append({"beat": b["n"], "id" if k != "user" else "file": v, "visual": b["visual"], "time": b["raw_time"]})
    return {"front_matter": fm, "beats": len(beats), "duration_covered": prev, "errors": errors, "warnings": warns, "asset_needs": needs,
            "storyboard_prompts_needed": bool(needs["gen"])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = Path(a.target)
    if p.is_dir():
        p = p / "script.md"
    r = check(p)
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        print(f"{p}: {r['beats']} beats, covers {r['duration_covered']}s")
        for e in r["errors"]:
            print("  ERROR  ", e)
        for w in r["warnings"]:
            print("  warning", w)
        n = r["asset_needs"]
        print(f"  assets: {n['html']} built in code, {len(n['user'])} provided, {len(n['gen'])} to generate, {len(n['stock'])} to source")
        print("  storyboard prompts needed:", "YES" if r["storyboard_prompts_needed"] else "no")
    sys.exit(1 if r["errors"] else 0)


if __name__ == "__main__":
    main()
