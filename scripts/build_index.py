"""Regenerate styles/index.json from the frontmatter of every styles/<id>/style.md.

Also builds niches/index.json from niches/<id>/niche.md and library/affinity.json, a
style x niche cross-tab computed from library/refs.json (the registry that links each
reference to its editing style and its niche separately).

Frontmatter lines are `key: value`; values are parsed as JSON when possible
(so lists look like ["a", "b"]), otherwise kept as plain strings.
"""
from __future__ import annotations

import json

from common import ROOT, STYLES

NICHES = ROOT / "niches"
REFS = ROOT / "library" / "refs.json"


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    block = text.split("---", 2)[1]
    meta = {}
    for line in block.strip().splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        val = val.strip()
        try:
            meta[key.strip()] = json.loads(val)
        except json.JSONDecodeError:
            meta[key.strip()] = val
    return meta


def main() -> None:
    refs = json.loads(REFS.read_text()) if REFS.exists() else {}

    styles = []
    for card in sorted(STYLES.glob("*/style.md")):
        if card.parent.name.startswith("_"):
            continue
        meta = parse_frontmatter(card.read_text())
        meta["id"] = card.parent.name
        styles.append(meta)
    niches = []
    for card in sorted(NICHES.glob("*/niche.md")):
        if card.parent.name.startswith("_"):
            continue
        meta = parse_frontmatter(card.read_text())
        meta["id"] = card.parent.name
        niches.append(meta)

    affinity = {}  # niche -> style -> [ref ids]
    for rid, r in refs.items():
        for n in r.get("niche_ids", []):
            affinity.setdefault(n, {}).setdefault(r["style_id"], []).append(rid)
    for s_ in styles:
        s_["ref_count"] = sum(1 for r in refs.values() if r.get("style_id") == s_["id"])
        s_["niches_seen"] = sorted({n for r in refs.values() if r.get("style_id") == s_["id"]
                                    for n in r.get("niche_ids", [])})
    for n_ in niches:
        n_["ref_count"] = sum(1 for r in refs.values() if n_["id"] in r.get("niche_ids", []))
        n_["styles_seen"] = sorted(affinity.get(n_["id"], {}))

    # integrity: every registry entry must point at an existing style and niche
    style_ids, niche_ids = {s_["id"] for s_ in styles}, {n_["id"] for n_ in niches}
    for rid, r in refs.items():
        if r.get("style_id") not in style_ids:
            print(f"[index] WARNING {rid}: unknown style_id {r.get('style_id')!r}")
        for n in r.get("niche_ids", []):
            if n not in niche_ids:
                print(f"[index] WARNING {rid}: unknown niche id {n!r}")

    (STYLES / "index.json").write_text(json.dumps(styles, indent=2) + "\n")
    NICHES.mkdir(exist_ok=True)
    (NICHES / "index.json").write_text(json.dumps(niches, indent=2) + "\n")
    (ROOT / "library" / "affinity.json").write_text(json.dumps(affinity, indent=2) + "\n")
    print(f"[index] {len(styles)} styles, {len(niches)} niches, {len(refs)} refs")


if __name__ == "__main__":
    main()
