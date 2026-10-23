"""Rank library styles for a brief, with reasons.

    python scripts/rank_styles.py <brief.json | project-dir> [--top 5] [--json]

brief fields used (all optional): niches [ids or free-text phrases], format "9:16", energy 1-10, tone [words],
voiceover true/false, duration_s, topic (free text), avoid_styles [ids].
Score = niche evidence (what the library has actually seen in this niche) + format fit + energy fit + tone
overlap + voiceover fit + duration fit + best_for / worst_for text match + number of references behind the style.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from build_index import parse_frontmatter
from common import ROOT, STYLES

CONF = {"high": 1.0, "medium": 0.7, "low": 0.35}
STOP = set("the a an and or of for to in on with your you our we is are it its this that be by as at from into".split())


def toks(text) -> set[str]:
    if isinstance(text, (list, tuple)):
        text = " ".join(map(str, text))
    return {w for w in re.findall(r"[a-z0-9]+", str(text).lower()) if w not in STOP and len(w) > 2}


def load_brief(arg: str) -> dict:
    p = Path(arg)
    if p.is_dir():
        p = p / "brief.json"
    b = json.loads(p.read_text())
    return {**b, **b.get("answers", {})}


def infer_niches(brief: dict, niches: list[dict]) -> list[str]:
    ids = {n["id"] for n in niches}
    out = [x for x in brief.get("niches", []) if x in ids]
    free = [x for x in brief.get("niches", []) if x not in ids] + [brief.get("topic", "")]
    t = toks(free)
    if t:
        scored = sorted(((len(t & toks(n.get("keywords", []) + [n.get("name", ""), n.get("description", "")])), n["id"]) for n in niches), reverse=True)
        out += [i for s, i in scored if s >= 2 and i not in out][:2]
    return out


def rank(brief: dict) -> list[dict]:
    styles = json.loads((STYLES / "index.json").read_text())
    niches = json.loads((ROOT / "niches" / "index.json").read_text())
    refs = json.loads((ROOT / "library" / "refs.json").read_text())
    want_niches = infer_niches(brief, niches)
    fmt = brief.get("format")
    energy = brief.get("energy")
    tone = toks(brief.get("tone", []))
    topic = toks([brief.get("topic", ""), brief.get("niches", [])])
    dur = brief.get("duration_s")
    vo = brief.get("voiceover")
    out = []
    for s in styles:
        sid = s["id"]
        if sid in brief.get("avoid_styles", []):
            continue
        mine = [r for r in refs.values() if r["style_id"] == sid]
        score, why = 0.0, []
        # niche evidence
        ev = sum(CONF[r["niche_confidence"]] for r in mine for n in r["niche_ids"] if n in want_niches)
        if ev:
            score += min(ev, 2.5) / 2.5 * 20       # one reference is thin evidence; it takes ~2.5 weighted refs to earn the full 20
            why.append(f"seen in {', '.join(n for n in want_niches if any(n in r['niche_ids'] for r in mine))} ({ev:.1f} weighted refs)")
        # format
        if fmt:
            if fmt in s.get("aspect", []):
                score += 20
                why.append(f"built for {fmt}")
            else:
                why.append(f"seen as {'/'.join(s.get('aspect', []))}, needs re-composition for {fmt}")
        # energy
        if energy and s.get("energy"):
            gap = abs(energy - s["energy"])
            score += 20 * (1 - gap / 9) - (8 if gap >= 4 else 0)
            why.append(f"energy {s['energy']} vs wanted {energy}" + (" (big mismatch)" if gap >= 4 else ""))
        # tone / mood
        feel = toks(s.get("mood", []) + s.get("tags", []) + [s.get("summary", "")])
        hit = tone & feel
        if hit:
            score += min(len(hit) * 5, 20)
            why.append("tone match: " + ", ".join(sorted(hit)))
        # voiceover
        speaks = sum(1 for r in mine if r["has_speech"]) / len(mine) if mine else 0
        vo_style = "voiceover-synced" in s.get("tags", []) or speaks >= 0.5
        if vo is True and vo_style:
            score += 10
            why.append("designed around a voiceover")
        elif vo is False and "voiceover-synced" in s.get("tags", []):
            score -= 8
            why.append("leans on a voiceover (needs captions instead)")
        # duration
        lo_hi = s.get("duration_range_s")
        if dur and lo_hi:
            if lo_hi[0] <= dur <= lo_hi[1]:
                score += 8
                why.append(f"{dur:g}s is inside its {lo_hi[0]}-{lo_hi[1]}s range")
            elif lo_hi[0] * 0.5 <= dur <= lo_hi[1] * 1.5:
                score += 3
        # best_for / worst_for
        bf = sum(1 for x in s.get("best_for", []) if topic & toks(x))
        wf = sum(1 for x in s.get("worst_for", []) if topic & toks(x))
        if bf:
            score += min(bf * 6, 12)
            why.append("best_for matches the topic")
        if wf:
            score -= 12
            why.append("worst_for matches the topic")
        score += min(len(mine), 4) * 2
        out.append({"id": sid, "name": s.get("name"), "score": round(score, 1), "refs": len(mine), "aspect": s.get("aspect"), "energy": s.get("energy"),
                    "summary": s.get("summary"), "why": why})
    return sorted(out, key=lambda x: -x["score"]), want_niches


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("brief")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    ranked, niches = rank(load_brief(a.brief))
    if a.json:
        print(json.dumps({"niches": niches, "ranked": ranked[: a.top]}, indent=1))
        return
    print(f"niches considered: {', '.join(niches) or '(none matched; ranking on format, energy, tone only)'}")
    for i, r in enumerate(ranked[: a.top], 1):
        print(f"{i}. {r['id']}  score {r['score']}  refs {r['refs']}  {r['aspect']}  energy {r['energy']}\n   {r['summary']}\n   why: " + "; ".join(r["why"]))


if __name__ == "__main__":
    main()
