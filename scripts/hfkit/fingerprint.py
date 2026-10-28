"""A video's fingerprint: how it looks (treatment features) and how it is built (component sequence), to warn when a new video is too close to an earlier one.

similarity = 0.6 * (share of equal treatment features) + 0.4 * (overlap of component pairs in the storyboard)
"""
from __future__ import annotations

import json
from pathlib import Path

from . import treatment as tr


def _hue_bucket(hex_color: str) -> str:
    import colorsys
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    if ss < 0.12:
        return "grey"
    return f"hue{int(hh * 12)}"


def treatment_features(t: dict) -> dict:
    t = tr.fill(t)
    m = t["motion"]
    from .components._util import luminance
    return {
        "family": t["type"]["family"], "enter": m["enter"], "ease": m["ease"], "camera": m["camera"], "shape": t["shape"]["language"],
        "depth": t["depth"], "layout": t["layout"], "accent": _hue_bucket(t["palette"]["accent"]),
        "ground": "dark-first" if luminance(t["palette"]["bg_dark"]) < 0.08 else "mid-first",
    }


def structure(sb: dict) -> list[str]:
    return [b["component"] for b in sb.get("beats", [])]


def _pairs(seq: list[str]) -> set[tuple[str, str]]:
    return set(zip(seq, seq[1:])) | {(s, "") for s in seq}


def similarity(a_t: dict | None, a_seq: list[str], b_t: dict | None, b_seq: list[str]) -> tuple[float, dict]:
    pa, pb = _pairs(a_seq), _pairs(b_seq)
    struct = len(pa & pb) / max(1, len(pa | pb))
    if a_t and b_t:
        fa, fb = treatment_features(a_t), treatment_features(b_t)
        same = [k for k in fa if fa[k] == fb[k]]
        look = len(same) / len(fa)
    else:
        same, look = [], 0.0
    return round(0.6 * look + 0.4 * struct, 2), {"look": round(look, 2), "structure": round(struct, 2), "same_features": same}


def closest(project: Path, treatment: dict | None, seq: list[str]) -> list[dict]:
    """Compare a project with every other real project (folders starting with _ are test fixtures) and return them most similar first."""
    out = []
    for p in sorted((project.parent).glob("*/storyboard.json")):
        other = p.parent
        if other.resolve() == project.resolve() or other.name.startswith("_"):
            continue
        sb = json.loads(p.read_text())
        ot = None
        tj = other / "treatment.json"
        if tj.exists():
            ot = json.loads(tj.read_text())
        score, why = similarity(treatment, seq, ot, structure(sb))
        out.append({"project": other.name, "similarity": score, **why})
    return sorted(out, key=lambda x: -x["similarity"])
