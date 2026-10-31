"""Treatments: the look-and-feel of a video as data, so two videos built from the same components can still feel completely different.

A treatment has eight AXES. Each axis can come from a different style of the library, which is how styles are mixed:

  palette      bg_dark, bg_light, ink, accent, accent2, white
  type         family (a key of FONTS), weight, case, tracking, scale, echo (mirror reflection under display words)
  motion       enter (slam, rise, blur, slide, mask, pop, scatter, stepped), exit, ease (snappy, smooth, elastic, bounce, stepped, linear, spring, spring-soft, spring-snappy), speed, hit, stagger, camera (static, drift, kick, push), energy
  shape        language (sharp, round, pill, organic), radius, stroke, motif (none, underline, bracket, circle, bar, dots, brush)
  depth        flat, float (soft shadows), glass, paper, grain, neon
  layout       center, left, stack, diagonal, top, bottom (top and bottom anchor the text and leave the rest open for footage or a figure)
  transitions  a vocabulary of scene changes: cut, flash, wipe, slide, iris, tear, carry (a dot from the last key element grows into the next scene), zoom (the camera dives into the last key element and the next scene flies in from small), blur, morph
  texture      grain (0..1), vignette (0..1), hud ("none" or "viewfinder": corner brackets, scene counter, label, timecode)

styles/<id>/treatment.json holds one per style. `compose()` builds a treatment from a primary style and axis donors.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AXES = ("palette", "type", "motion", "shape", "depth", "layout", "transitions", "texture")

# family -> font per script (all are Google Fonts, so they vendor and render offline)
FONTS = {
    "geo-sans":    {"latin": ("Poppins", "700", "400;500;600;700;800"), "arabic": ("Alexandria", "800", "400;600;700;800;900")},
    "neo-grotesk": {"latin": ("Inter", "800", "300;400;600;700;800;900"), "arabic": ("Readex Pro", "700", "300;400;500;600;700")},
    "condensed":   {"latin": ("Anton", "400", None), "arabic": ("Lalezar", "400", None)},
    "serif":       {"latin": ("Playfair Display", "800", "400;500;700;800;900"), "arabic": ("Amiri", "700", "400;700")},
    "serif-heavy": {"latin": ("DM Serif Display", "400", None), "arabic": ("Rakkas", "400", None)},
    "rounded":     {"latin": ("Nunito", "900", "400;700;800;900"), "arabic": ("Baloo Bhaijaan 2", "800", "400;500;600;700;800")},
    "italic-heavy": {"latin": ("Archivo Black", "400", None), "arabic": ("Cairo", "900", "400;700;900")},
    "script":      {"latin": ("Caveat", "700", "400;700"), "arabic": ("Aref Ruqaa", "700", "400;700")},
    "mono":        {"latin": ("JetBrains Mono", "700", "400;700"), "arabic": ("Readex Pro", "600", "400;600")},
}

# families whose default figures are old-style (a 4 that drops below the line, a 0 as small as an o): numbers are set in this face instead
DIGIT_FONTS = {"serif": ("Lora", "700", "400;500;700")}

# named GSAP eases and spring eases. SPRING(w, z) is defined in the page prelude: the closed-form step response of a damped spring (w = speed, z = damping:
# 1 means no overshoot), a pure function of time, so it is seek-safe. Anything starting with SPRING( is written as code, everything else as a quoted string.
EASES = {"snappy": "power4.out", "smooth": "power2.out", "elastic": "elastic.out(1,0.55)", "bounce": "back.out(2.2)", "stepped": "steps(3)", "linear": "none",
         "spring": "SPRING(14,0.8)", "spring-soft": "SPRING(10,0.95)", "spring-snappy": "SPRING(24,0.68)"}
ENTERS = ("slam", "rise", "blur", "slide", "mask", "pop", "scatter", "stepped")
EXITS = ("cut", "fade", "slide")
DEPTHS = ("flat", "float", "glass", "paper", "grain", "neon")
TRANSITIONS = ("cut", "flash", "wipe", "slide", "iris", "tear", "carry", "blur", "zoom", "morph")
CAMERAS = ("static", "drift", "kick", "push")
IMPLEMENTED_TRANSITIONS = ("cut", "flash", "wipe", "slide", "iris", "tear", "carry", "zoom")      # the rest fall back to the nearest one (see TRANSITION_FALLBACK)
TRANSITION_FALLBACK = {"blur": "flash", "morph": "wipe"}

DEFAULT = {
    "id": "default", "source": "default",
    "palette": {"bg_dark": "#0F1115", "bg_light": "#F4F4F1", "ink": "#14161A", "accent": "#3B82F6", "accent2": "#F59E0B", "white": "#FFFFFF"},
    "type": {"family": "neo-grotesk", "weight": None, "case": "none", "tracking": 0.0, "scale": 1.0, "echo": False},
    "motion": {"enter": "rise", "exit": "cut", "ease": "smooth", "speed": 1.0, "hit": 1.4, "stagger": 0.08, "camera": "static", "energy": 5},
    "shape": {"language": "round", "radius": 24, "stroke": 3, "motif": "none"},
    "depth": "flat",
    "layout": "center",
    "transitions": ["cut", "flash"],
    "texture": {"grain": 0.0, "vignette": 0.0, "hud": "none"},
}


def load(style_id: str) -> dict:
    p = ROOT / "styles" / style_id / "treatment.json"
    if not p.exists():
        raise FileNotFoundError(f"styles/{style_id}/treatment.json does not exist (run scripts/seed_treatments.py)")
    return json.loads(p.read_text())


def all_styles() -> dict[str, dict]:
    out = {}
    for p in sorted((ROOT / "styles").glob("*/treatment.json")):
        out[p.parent.name] = json.loads(p.read_text())
    return out


def fill(t: dict) -> dict:
    """A treatment with every key present (missing ones come from DEFAULT)."""
    out = copy.deepcopy(DEFAULT)
    for k, v in t.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


def compose(primary: str | dict, borrow: dict[str, str] | None = None, *, name: str | None = None) -> dict:
    """The primary style's treatment with some axes taken from other styles: borrow = {"motion": "style-b", "depth": "style-c"}.
    Axis names are AXES entries. The result records where every axis came from (`provenance`) and carries the coherence notes."""
    base = fill(load(primary) if isinstance(primary, str) else primary)
    prov = {a: (primary if isinstance(primary, str) else base.get("id", "custom")) for a in AXES}
    for axis, donor in (borrow or {}).items():
        if axis not in AXES:
            raise ValueError(f"unknown axis '{axis}': use one of {', '.join(AXES)}")
        d = fill(load(donor) if isinstance(donor, str) else donor)
        base[axis] = copy.deepcopy(d[axis])
        prov[axis] = donor if isinstance(donor, str) else d.get("id", "custom")
        if axis == "motion":
            base["motion"]["energy"] = d["motion"]["energy"]
    base["id"] = name or (primary if isinstance(primary, str) else base.get("id", "mix")) + ("+" + "+".join(sorted(set(borrow.values()))) if borrow else "")
    base["source"] = "mix" if borrow else "style"
    base["provenance"] = prov
    base["coherence"] = coherence(base)
    return base


def coherence(t: dict) -> dict:
    """Notes on combinations that tend to clash. Returns {"score": 0-100, "notes": [...]}; a mix is allowed with notes, they are advice."""
    t = fill(t)
    notes, score = [], 100
    pal, depth, mo = t["palette"], t["depth"], t["motion"]
    from .components._util import luminance  # type: ignore
    primary_bg = pal["bg_dark"] if depth in ("glass", "neon") else None
    if depth in ("glass", "neon") and luminance(pal["bg_dark"]) > 0.25:
        notes.append(f"depth '{depth}' needs a dark background but bg_dark is light; the build will darken it")
        score -= 12
    if depth == "paper" and luminance(pal["bg_light"]) < 0.5:
        notes.append("paper depth wants a light, warm background")
        score -= 8
    if mo["ease"] == "stepped" and mo["camera"] in ("drift", "push"):
        notes.append("stop-motion stepping with a smooth camera drift fights itself; use a static camera")
        score -= 10
    if mo["energy"] >= 8 and mo["speed"] > 1.3:
        notes.append("very high energy with slow speed: pick one")
        score -= 10
    if mo["energy"] <= 3 and mo["enter"] == "slam":
        notes.append("slam entrances are loud for a calm treatment")
        score -= 8
    if t["type"]["family"] in ("script", "mono") and mo["energy"] >= 8:
        notes.append(f"'{t['type']['family']}' type reads poorly at very high energy")
        score -= 6
    if t["type"]["family"] == "condensed" and t["shape"]["language"] == "organic":
        notes.append("condensed caps with organic shapes is an unusual pairing; check it on screen")
        score -= 4
    if depth == "float" and t["shape"]["language"] == "sharp":
        notes.append("soft floating cards with sharp corners look unfinished; use rounded corners")
        score -= 6
    return {"score": max(0, score), "notes": notes}


def font_for(t: dict, lang: str) -> tuple[str, str, str | None]:
    """(family name, default weight, google weights spec) for the treatment's type family in the script of `lang`."""
    script = "arabic" if lang in ("ar", "fa", "ur") else "latin"
    fam = FONTS[fill(t)["type"]["family"]][script]
    want = int(fill(t)["type"]["weight"] or fam[1])
    have = sorted({int(x) for x in fam[2].split(";")} | {int(fam[1])}) if fam[2] else [int(fam[1])]
    w = min(have, key=lambda x: (abs(x - want), x))        # a mix can pair a family with a weight it does not have: use the nearest one that exists
    return fam[0], str(w), fam[2]


def describe(t: dict) -> str:
    t = fill(t)
    m, s, ty = t["motion"], t["shape"], t["type"]
    return (f"{ty['family']} type ({ty['case']}), {m['enter']} entrances with {m['ease']} easing at x{m['speed']} speed ({m['camera']} camera), "
            f"{s['language']} shapes (motif {s['motif']}), {t['depth']} depth, {t['layout']} layout, transitions: {', '.join(t['transitions'])}; energy {m['energy']}")


def brand_colors(colors: list[str]) -> dict[str, str]:
    """Map a client's brand colours (hex list) onto the palette roles: the darkest becomes dark and ink, the lightest light and white, and the most
    saturated of the rest become accent and accent2 (an accent that cannot be read on the dark ground is swapped for the next one)."""
    import colorsys
    from .components._util import contrast
    cs = sorted({c.upper() for c in colors if len(c.lstrip("#")) == 6})
    if len(cs) < 2:
        return {}
    lum = lambda c: colorsys.rgb_to_hls(*(int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    dark, light = min(cs, key=lambda c: lum(c)[1]), max(cs, key=lambda c: lum(c)[1])
    rest = [c for c in cs if c not in (dark, light)]
    vivid = [c for c in rest if lum(c)[2] >= 0.2 and 0.1 <= lum(c)[1] <= 0.9]      # near-white, near-black and grey colours do not compete for the accent roles
    rest = sorted(vivid or rest, key=lambda c: -lum(c)[2] * (1 - abs(lum(c)[1] - 0.5)))
    out = {"dark": dark, "light": light, "ink": dark, "white": light}
    if rest:
        rest.sort(key=lambda c: -(contrast(c, dark) >= 3))
        out["accent"] = rest[0]
        out["accent2"] = rest[1] if len(rest) > 1 else rest[0]
    return out
