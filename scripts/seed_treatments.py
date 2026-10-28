"""Write styles/<id>/treatment.json for every style: the card's look and feel as data (see hfkit/treatment.py for the axes).

    python scripts/seed_treatments.py [--force]

The values below were written by hand from each card's Typography, Motion language, Graphics, Color and Transitions sections, not
guessed from keywords. A file that has `"edited": true` is never overwritten (set it when you refine a treatment by hand).
Measured dominant colours of the style's reference videos are stored as `palette_measured` for comparison.
"""
from __future__ import annotations

import json
import re
import sys

from common import ROOT

P = lambda dark, light, ink, accent, accent2, white="#FFFFFF": dict(bg_dark=dark, bg_light=light, ink=ink, accent=accent, accent2=accent2, white=white)
Ty = lambda fam, w=None, case="none", tr=0.0, scale=1.0, echo=False: dict(family=fam, weight=w, case=case, tracking=tr, scale=scale, echo=echo)
Mo = lambda enter, ease, speed, hit=1.4, stagger=0.08, camera="static", exit="cut": dict(enter=enter, exit=exit, ease=ease, speed=speed, hit=hit, stagger=stagger, camera=camera)
Sh = lambda lang, radius, stroke, motif="none": dict(language=lang, radius=radius, stroke=stroke, motif=motif)
Tx = lambda grain=0.0, vig=0.0, hud="none": dict(grain=grain, vignette=vig, hud=hud)

TABLE = {
    "apple-style-3d-product-showcase": dict(palette=P("#111114", "#E8E9EC", "#111114", "#0A84FF", "#BF5AF2"), type=Ty("neo-grotesk", "800", tr=-0.02), motion=Mo("mask", "smooth", 1.2, 1.1, 0.06, "drift"),
        shape=Sh("round", 28, 0), depth="float", layout="center", transitions=["flash", "zoom", "cut"], texture=Tx()),
    "clean-grey-ui-card-explainer": dict(palette=P("#1C1C1E", "#E6E6E6", "#1A1A1A", "#2F5BFF", "#E8472B"), type=Ty("neo-grotesk", "700"), motion=Mo("slide", "smooth", 1.25, 1.1, 0.12, "push", "fade"),
        shape=Sh("round", 28, 0), depth="float", layout="left", transitions=["slide", "cut"], texture=Tx()),
    "crimson-gradient-brand-growth-promo": dict(palette=P("#280101", "#FDFDFD", "#280101", "#D90000", "#FF4D4D"), type=Ty("geo-sans", "700"), motion=Mo("pop", "snappy", 0.95, 1.3, 0.1, "static"),
        shape=Sh("pill", 999, 0), depth="glass", layout="center", transitions=["wipe", "slide"], texture=Tx(0.04, 0.3)),
    "crimson-grayscale-object-type": dict(palette=P("#1F0203", "#F2E9E4", "#1F0203", "#C21F2A", "#D9C9B8", "#F2E9E4"), type=Ty("serif-heavy", "400", "upper"), motion=Mo("slam", "snappy", 0.85, 1.55, 0.07, "kick"),
        shape=Sh("sharp", 0, 0), depth="grain", layout="stack", transitions=["cut", "zoom"], texture=Tx(0.12, 0.5)),
    "dark-glow-glass-ui-voiceover-promo": dict(palette=P("#05151D", "#E7F6FB", "#05151D", "#19B6FF", "#3AE0D0", "#F2FBFF"), type=Ty("neo-grotesk", "600"), motion=Mo("blur", "smooth", 1.2, 1.1, 0.12, "drift", "fade"),
        shape=Sh("round", 40, 3), depth="glass", layout="center", transitions=["slide", "blur"], texture=Tx(0, 0.3)),
    "duotone-silhouette-story-short": dict(palette=P("#0D001D", "#E9DDF7", "#0D001D", "#C6B0D8", "#704399", "#F3ECFA"), type=Ty("rounded", "800"), motion=Mo("blur", "smooth", 1.4, 1.1, 0.1, "static", "slide"),
        shape=Sh("round", 30, 0), depth="flat", layout="top", transitions=["slide", "iris"], texture=Tx(0.03, 0.5)),
    "flat-icon-explainer-short": dict(palette=P("#333E8D", "#BFE9EA", "#333E8D", "#F6B73C", "#E4572E"), type=Ty("condensed", "400", "upper"), motion=Mo("pop", "spring", 1.0, 1.2, 0.1, "static"),
        shape=Sh("round", 22, 0), depth="flat", layout="center", transitions=["slide", "morph"], texture=Tx()),
    "flat-object-morph-journey": dict(palette=P("#1B3A1F", "#FBF5E3", "#2B2B2B", "#4C8C2B", "#E58A2B"), type=Ty("neo-grotesk", "600"), motion=Mo("mask", "smooth", 1.6, 1.05, 0.15, "static", "fade"),
        shape=Sh("organic", 60, 0), depth="flat", layout="center", transitions=["carry", "wipe"], texture=Tx()),
    "geometric-shape-brand-launch": dict(palette=P("#17402A", "#F4EBD0", "#17402A", "#4CBF6B", "#F47B20"), type=Ty("rounded", "700", "lower"), motion=Mo("slide", "spring", 1.1, 1.2, 0.1, "static"),
        shape=Sh("round", 999, 0, "dots"), depth="flat", layout="center", transitions=["carry", "slide"], texture=Tx()),
    "glass-orb-3d-brand-film": dict(palette=P("#070B22", "#E8EEFF", "#070B22", "#5B7CFF", "#9B6BFF"), type=Ty("neo-grotesk", "300"), motion=Mo("rise", "smooth", 1.6, 1.05, 0.15, "drift", "fade"),
        shape=Sh("round", 44, 2), depth="glass", layout="bottom", transitions=["flash", "zoom"], texture=Tx(0, 0.35)),
    "grunge-paper-kinetic-type": dict(palette=P("#111111", "#F4F4F2", "#111111", "#D32F2F", "#888888"), type=Ty("serif", "800"), motion=Mo("mask", "snappy", 0.9, 1.35, 0.08, "static"),
        shape=Sh("sharp", 0, 4, "brush"), depth="paper", layout="stack", transitions=["wipe", "tear"], texture=Tx(0.2, 0.3)),
    "guideline-silhouette-designer-intro": dict(palette=P("#0C0C1C", "#F4F5F9", "#0C0C1C", "#D4895A", "#8B8FA8"), type=Ty("neo-grotesk", "700"), motion=Mo("stepped", "snappy", 0.9, 1.2, 0.1, "static"),
        shape=Sh("sharp", 4, 2, "bracket"), depth="flat", layout="left", transitions=["cut", "iris"], texture=Tx()),
    "heavy-type-food-brand-identity-film": dict(palette=P("#3A1F10", "#F6E7C9", "#3A1F10", "#E8590C", "#D6342A", "#FFF6E5"), type=Ty("serif-heavy", "400", tr=-0.01, scale=1.1), motion=Mo("slam", "elastic", 0.85, 1.6, 0.07, "kick"),
        shape=Sh("organic", 80, 0), depth="grain", layout="stack", transitions=["wipe", "cut"], texture=Tx(0.08, 0.2)),
    "minimal-scatter-title-reveal": dict(palette=P("#1A1A1A", "#F5F5F3", "#1A1A1A", "#1A1A1A", "#888888"), type=Ty("geo-sans", "800", "upper", 0.02), motion=Mo("scatter", "smooth", 1.4, 1.1, 0.06, "static"),
        shape=Sh("sharp", 0, 0), depth="flat", layout="center", transitions=["cut"], texture=Tx()),
    "mono-beat-flip-kinetic-type": dict(palette=P("#0A0A0A", "#F4F4F2", "#0A0A0A", "#C8F0FF", "#C8F0FF"), type=Ty("geo-sans", "800"), motion=Mo("slam", "snappy", 0.8, 1.5, 0.05, "kick"),
        shape=Sh("sharp", 0, 0), depth="flat", layout="center", transitions=["flash", "cut", "blur"], texture=Tx()),
    "neon-isometric-scene-loop": dict(palette=P("#230C54", "#E9E1FA", "#230C54", "#860FD6", "#44A3DB"), type=Ty("geo-sans", "600"), motion=Mo("pop", "smooth", 1.1, 1.15, 0.2, "drift"),
        shape=Sh("round", 20, 3), depth="neon", layout="diagonal", transitions=["slide"], texture=Tx(0, 0.3)),
    "neon-purple-glow-motivation-reel": dict(palette=P("#07000F", "#F1E8FF", "#07000F", "#A63CFF", "#FF3CF0"), type=Ty("italic-heavy", "400", "lower", -0.02), motion=Mo("slam", "snappy", 0.9, 1.4, 0.07, "drift"),
        shape=Sh("pill", 999, 2), depth="neon", layout="center", transitions=["zoom", "blur"], texture=Tx(0.03, 0.4)),
    "neon-text-ring-loop": dict(palette=P("#05060A", "#EAFBF7", "#05060A", "#3DFFD0", "#FF3DB8"), type=Ty("geo-sans", "500", "upper", 0.18), motion=Mo("pop", "elastic", 0.85, 1.3, 0.06, "static"),
        shape=Sh("round", 999, 2, "circle"), depth="neon", layout="center", transitions=["zoom"], texture=Tx(0, 0.4)),
    "pastel-isometric-room-explainer": dict(palette=P("#2B2346", "#F8E9F1", "#2B2346", "#FF8FB1", "#7FD6C2"), type=Ty("neo-grotesk", "400", "upper", 0.1), motion=Mo("pop", "smooth", 1.2, 1.15, 0.12, "static", "fade"),
        shape=Sh("round", 22, 0), depth="flat", layout="center", transitions=["slide"], texture=Tx()),
    "pastel-saas-explainer": dict(palette=P("#092B3D", "#F0F7F8", "#092B3D", "#65B8D6", "#E8489A"), type=Ty("geo-sans", "600"), motion=Mo("slide", "smooth", 1.2, 1.1, 0.12, "drift", "fade"),
        shape=Sh("pill", 999, 0), depth="float", layout="center", transitions=["wipe", "slide"], texture=Tx()),
    "photo-cutout-serif-quote-story": dict(palette=P("#0E0E10", "#F2F2F0", "#1A1A1A", "#E8772B", "#9A9A9A"), type=Ty("serif", "500"), motion=Mo("blur", "smooth", 1.4, 1.1, 0.1, "static", "fade"),
        shape=Sh("sharp", 2, 0), depth="grain", layout="bottom", transitions=["flash", "cut"], texture=Tx(0.08, 0.35)),
    "poster-lyric-illustrated-type": dict(palette=P("#14110F", "#F2E6CF", "#14110F", "#C8321E", "#E0A526", "#F2E6CF"), type=Ty("condensed", "400", "upper", scale=1.15), motion=Mo("slam", "snappy", 0.85, 1.6, 0.06, "kick"),
        shape=Sh("sharp", 0, 4), depth="paper", layout="stack", transitions=["cut", "wipe"], texture=Tx(0.18, 0.3)),
    "product-cutout-circle-wipe-ad": dict(palette=P("#123F23", "#F1F1EF", "#123F23", "#2E9E48", "#F2B705"), type=Ty("condensed", "400", "upper"), motion=Mo("slide", "spring-snappy", 1.0, 1.2, 0.1, "static"),
        shape=Sh("round", 999, 0, "circle"), depth="float", layout="center", transitions=["wipe", "iris"], texture=Tx()),
    "showreel-montage": dict(palette=P("#0B1020", "#F2F4F8", "#0B1020", "#3D6BFF", "#FF5A3D"), type=Ty("neo-grotesk", "900"), motion=Mo("slide", "snappy", 0.85, 1.3, 0.06, "static"),
        shape=Sh("round", 16, 0), depth="flat", layout="center", transitions=["wipe", "flash"], texture=Tx(0, 0, "viewfinder")),
    "soft-grey-cutout-voiceover-story": dict(palette=P("#151515", "#D9D8DA", "#111111", "#2E7D32", "#4A90E2"), type=Ty("serif", "400"), motion=Mo("blur", "smooth", 1.3, 1.1, 0.12, "static", "fade"),
        shape=Sh("round", 999, 2, "circle"), depth="float", layout="top", transitions=["slide", "flash"], texture=Tx()),
    "surreal-cutout-blur-kinetic-type": dict(palette=P("#393B29", "#E1E1E1", "#1E1F18", "#BDCA0F", "#979796"), type=Ty("neo-grotesk", "900", tr=-0.04), motion=Mo("blur", "smooth", 1.1, 1.15, 0.1, "drift"),
        shape=Sh("sharp", 0, 0), depth="grain", layout="bottom", transitions=["blur", "cut"], texture=Tx(0.06, 0.3)),
    "vintage-paper-collage-animation": dict(palette=P("#2A2320", "#D9CFB8", "#2A2320", "#B3322A", "#2F5D8A", "#F6F0E1"), type=Ty("serif-heavy", "400"), motion=Mo("stepped", "stepped", 1.0, 1.2, 0.12, "static"),
        shape=Sh("sharp", 2, 3), depth="paper", layout="center", transitions=["tear", "cut"], texture=Tx(0.15, 0.4)),
    "yellow-flat-infographic-story": dict(palette=P("#333333", "#FFFFFF", "#333333", "#F8D90F", "#888888"), type=Ty("geo-sans", "700"), motion=Mo("slide", "smooth", 1.15, 1.1, 0.15, "static", "slide"),
        shape=Sh("sharp", 0, 3, "bar"), depth="flat", layout="diagonal", transitions=["slide", "wipe"], texture=Tx()),
}


def measured_palette(style_id: str) -> list[str]:
    refs = json.loads((ROOT / "library" / "refs.json").read_text())
    cols: list[str] = []
    for rid, r in refs.items():
        if r["style_id"] != style_id:
            continue
        m = ROOT / "raw" / rid / "measurements.json"
        if m.exists():
            for c in json.loads(m.read_text()).get("dominant_colors", [])[:4]:
                cols.append(c if isinstance(c, str) else c.get("hex", ""))
    return [c for c in cols if c][:6]


def energy_of(style_id: str) -> int:
    s = (ROOT / "styles" / style_id / "style.md").read_text()
    m = re.search(r"^energy: (\d+)", s, re.M)
    return int(m.group(1)) if m else 5


def main() -> None:
    force = "--force" in sys.argv
    written = skipped = 0
    for sid in sorted(p.parent.name for p in (ROOT / "styles").glob("*/style.md") if not p.parent.name.startswith("_")):
        if sid not in TABLE:
            print(f"[seed] WARNING: no treatment written for {sid}")
            continue
        path = ROOT / "styles" / sid / "treatment.json"
        if path.exists() and not force and json.loads(path.read_text()).get("edited"):
            skipped += 1
            continue
        t = dict(TABLE[sid])
        t["motion"] = {**t["motion"], "energy": energy_of(sid)}
        t = {"id": sid, "source": "style", "edited": False, "written": "2026-10-26, by hand from the style card", **t, "palette_measured": measured_palette(sid)}
        path.write_text(json.dumps(t, indent=1, ensure_ascii=False))
        written += 1
    print(f"[seed] wrote {written} treatments, kept {skipped} hand-edited ones")


if __name__ == "__main__":
    main()
