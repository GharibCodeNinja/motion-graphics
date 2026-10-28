"""The licence terms of the audio this tool uses (Mixkit music and sound effects), kept as a dated snapshot, and a check of a delivery against them.

    python scripts/licences.py refresh                  re-read both licences from mixkit.co (headless Chrome) and report what changed
    python scripts/licences.py check "<where it will run>"   e.g. "Instagram Reels and a TV ad": which uses are allowed, which are not, which need a human

The snapshot (music/licences.json) holds the verbatim licence text and the date it was read. The check is only as current as that date: `refresh` before an important
delivery. Mixkit also has User Terms that add limits the licence page points to; this tool does not read them. It never replaces reading the page for a use that matters.
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "music" / "licences.json"
KEYS = {"music": "musicFree", "sfx": "sfxFree"}
URL = "https://mixkit.co/license/"

# words in a use case -> the licence page's own wording
USES = {
    "social": ("Social Media video posts", r"instagram|reels?|tiktok|facebook|social|shorts|snapchat|linkedin|twitter|\bx\b"),
    "youtube": ("YouTube videos", r"youtube"),
    "ads": ("Online marketing ads", r"\bads?\b|advert|marketing|campaign|promo"),
    "podcast": ("Podcasts", r"podcast"),
    "education": ("Educational Purposes", r"educat|course|school|training"),
    "web": ("any web or social media platform", r"website|web site|\bweb\b|online|vod|streaming|landing"),
    "broadcast": ("TV & Radio Broadcasts", r"\btv\b|television|radio|broadcast|cinema|theatre|theater"),
    "games": ("Video Games", r"game"),
    "physical": ("CDs & DVDs", r"\bcds?\b|\bdvds?\b|blu.?ray|physical"),
    "template": ("a tool or template", r"template|tool|stock|resell|redistribut|preset"),
}


def parse(text: str) -> dict:
    """Allowed and not-allowed lists from a licence's text (the page prints them as lists under 'Allowed' / 'Not Allowed')."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    allowed, not_allowed, mode = [], [], None
    for l in lines:
        if l == "Allowed" or l.startswith("Sound Effects under the Free license can be used in"):
            mode = "a"
            continue
        if l == "Not Allowed":
            mode = "n"
            continue
        if l.startswith(("Items under", "You’re", "You're", "You are", "You can", "There are")):
            mode = None
        if mode == "a" and len(l) < 40:
            allowed.append(l.rstrip("*"))
        elif mode == "n" and len(l) < 40:
            not_allowed.append(l)
    return {"allowed": allowed, "not_allowed": not_allowed, "restrictions": [s.strip() for s in re.findall(r"[^.]*(?:not allowed|can[’']t)[^.]*\.", text)]}


def refresh() -> int:
    old = json.loads(SNAP.read_text()) if SNAP.exists() else {}
    new = {"read": datetime.date.today().isoformat(), "source": URL, "note": "Verbatim text of the licence modals on mixkit.co/license, read with scripts/read_licence.mjs. Mixkit's User Terms add limits and are not included."}
    for kind, key in KEYS.items():
        r = subprocess.run(["node", str(ROOT / "scripts" / "read_licence.mjs"), key], capture_output=True, text=True)
        if r.returncode != 0 or not r.stdout.strip():
            print(f"[licences] could not read the {kind} licence: {(r.stderr or r.stdout)[-200:]}")
            return 1
        new[kind] = {"text": r.stdout.strip(), **parse(r.stdout)}
    changed = [k for k in KEYS if old.get(k, {}).get("text") != new[k]["text"]]
    SNAP.write_text(json.dumps(new, indent=1, ensure_ascii=False))
    print(f"[licences] read {new['read']}: " + ("; ".join(f"{k} licence CHANGED since {old.get('read')}" for k in changed) if old and changed else ("unchanged since " + old["read"] if old else "first snapshot saved")))
    return 0


def check(use_case: str, kinds=("music", "sfx")) -> dict:
    """Which of the use-case's uses each licence allows. Returns {kind: {"verdict": "allowed"|"not allowed"|"ask", "why": [...]}}. Unknown uses are 'ask': a person decides."""
    snap = json.loads(SNAP.read_text()) if SNAP.exists() else None
    out = {}
    uc = (use_case or "").lower()
    hits = [k for k, (_, rx) in USES.items() if re.search(rx, uc)]
    for kind in kinds:
        if not snap:
            out[kind] = {"verdict": "ask", "why": ["no licence snapshot: run `python scripts/licences.py refresh`"], "read": None}
            continue
        lic = snap[kind]
        bad, ok, why = [], [], []
        for k in hits:
            label = USES[k][0]
            na = [x for x in lic["not_allowed"] if label.lower().split()[0] in x.lower()]
            if kind == "music" and k in ("broadcast", "games", "physical"):
                bad.append(label)
            elif kind == "sfx" and k == "template":
                bad.append(label)
            elif kind == "music" and k == "template":
                bad.append("redistributing the music inside a tool or template")
            elif na:
                bad.append(label)
            else:
                ok.append(label)
        if not hits:
            verdict, why = "ask", [f"'{use_case}' did not match a use the licence page names: read the licence"]
        elif bad:
            verdict, why = "not allowed", [f"{b} is not allowed under the {kind} licence" for b in bad]
        else:
            verdict, why = "allowed", [f"{x} is named as allowed" for x in ok]
        out[kind] = {"verdict": verdict, "why": why, "read": snap["read"], "age_days": (datetime.date.today() - datetime.date.fromisoformat(snap["read"])).days}
    return out


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("refresh", "check"):
        raise SystemExit(__doc__)
    if sys.argv[1] == "refresh":
        sys.exit(refresh())
    res = check(" ".join(sys.argv[2:]))
    for kind, r in res.items():
        print(f"{kind:5} {r['verdict'].upper():12} " + "; ".join(r["why"]) + (f" (licence text read {r['read']})" if r.get("read") else ""))


if __name__ == "__main__":
    main()
