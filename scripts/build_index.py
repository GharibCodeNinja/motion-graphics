"""Regenerate styles/index.json from the frontmatter of every styles/<id>/style.md.

Frontmatter lines are `key: value`; values are parsed as JSON when possible
(so lists look like ["a", "b"]), otherwise kept as plain strings.
"""
from __future__ import annotations

import json

from common import STYLES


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
    entries = []
    for card in sorted(STYLES.glob("*/style.md")):
        if card.parent.name.startswith("_"):
            continue
        meta = parse_frontmatter(card.read_text())
        meta["id"] = card.parent.name
        entries.append(meta)
    (STYLES / "index.json").write_text(json.dumps(entries, indent=2) + "\n")
    print(f"[index] {len(entries)} styles -> {STYLES / 'index.json'}")


if __name__ == "__main__":
    main()
