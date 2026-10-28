"""Draw the image assets of the SIMULATED client 'Kiln & Clay' (fictional ceramics studio) as vector illustrations and render them to PNG.

    python tests/dummy_client/make_assets.py <project-dir>

These are stand-ins for the photos a real client would supply: they exercise the media components (media_window, cutout_parallax) without any real
photograph, generated image or paid service. Output: <project>/assets/images/{kiln,wheel,shelf,mug-cutout,mug-photo,backdrop}.png (mug-photo is the same mug on a plain backdrop with a soft shadow, used to test scripts/cutout.py against the known cut-out)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAY, CREAM, CHAR, TEAL, GOLD = "#C8643B", "#F3E9DC", "#2A2320", "#2F6F6B", "#E3A857"


def mug(cx, cy, s, body, rim, drip=True, defs_id="m"):
    """A stoneware mug seen from slightly above, centred at (cx, cy), scale s."""
    w, h = 300 * s, 330 * s
    x0, y0 = cx - w / 2, cy - h / 2
    top = 62 * s
    return f"""
<defs><linearGradient id="{defs_id}b" x1="0" x2="1"><stop offset="0" stop-color="{body}" stop-opacity=".78"/><stop offset=".35" stop-color="{body}"/><stop offset="1" stop-color="#000" stop-opacity=".38"/></linearGradient></defs>
<path d="M{x0 + w - 8 * s},{y0 + 80 * s} C{x0 + w + 120 * s},{y0 + 60 * s} {x0 + w + 120 * s},{y0 + 260 * s} {x0 + w - 22 * s},{y0 + 250 * s}" fill="none" stroke="{body}" stroke-width="{34 * s}" stroke-linecap="round"/>
<path d="M{x0 + w - 8 * s},{y0 + 80 * s} C{x0 + w + 120 * s},{y0 + 60 * s} {x0 + w + 120 * s},{y0 + 260 * s} {x0 + w - 22 * s},{y0 + 250 * s}" fill="none" stroke="#000" stroke-opacity=".22" stroke-width="{10 * s}" stroke-linecap="round" transform="translate({6 * s},{8 * s})"/>
<path d="M{x0},{y0 + top / 2} L{x0 + 22 * s},{y0 + h - top / 2} A{w / 2 - 22 * s},{top / 2} 0 0 0 {x0 + w - 22 * s},{y0 + h - top / 2} L{x0 + w},{y0 + top / 2} Z" fill="url(#{defs_id}b)"/>
<ellipse cx="{cx}" cy="{y0 + top / 2}" rx="{w / 2}" ry="{top / 2}" fill="{rim}"/>
<ellipse cx="{cx}" cy="{y0 + top / 2 + 4 * s}" rx="{w / 2 - 14 * s}" ry="{top / 2 - 9 * s}" fill="#1b1411"/>
{f'<path d="M{x0 + 6 * s},{y0 + top / 2 + 6 * s} q{20 * s},{70 * s} {46 * s},{96 * s} q{16 * s},{-30 * s} {40 * s},{-14 * s} q{22 * s},{-44 * s} {60 * s},{-92 * s}" fill="{rim}" opacity=".95"/>' if drip else ""}
<ellipse cx="{x0 + 60 * s}" cy="{y0 + h * .55}" rx="{12 * s}" ry="{80 * s}" fill="#fff" opacity=".13"/>"""


def svg(w, h, inner):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{inner}</svg>'


ASSETS = {
    "kiln": (1080, 1350, False, svg(1080, 1350, f"""
<defs><radialGradient id="g" cx=".5" cy=".62" r=".6"><stop offset="0" stop-color="#FFD27A"/><stop offset=".35" stop-color="#F2762E"/><stop offset=".75" stop-color="#7A1F0E"/><stop offset="1" stop-color="#1b0b07"/></radialGradient></defs>
<rect width="1080" height="1350" fill="#2a1710"/>
{''.join(f'<rect x="{(i % 2) * 90 - 90 + c * 180}" y="{i * 78}" width="170" height="70" rx="6" fill="#3a2118" opacity=".7"/>' for i in range(18) for c in range(7))}
<path d="M140,1350 V620 Q140,250 540,250 Q940,250 940,620 V1350 Z" fill="url(#g)"/>
<path d="M140,1350 V620 Q140,250 540,250 Q940,250 940,620 V1350" fill="none" stroke="#1b0b07" stroke-width="46"/>
<ellipse cx="540" cy="1010" rx="300" ry="80" fill="#FFE9A8" opacity=".55"/>
{''.join(f'<rect x="{230 + i * 150}" y="{880 - (i % 2) * 30}" width="110" height="150" rx="14" fill="#1b0b07" opacity=".82"/>' for i in range(5))}
""")),
    "wheel": (1080, 1350, False, svg(1080, 1350, f"""
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EBD9C2"/><stop offset="1" stop-color="#C79C77"/></linearGradient>
<linearGradient id="cl" x1="0" x2="1"><stop offset="0" stop-color="#E08B5E"/><stop offset=".5" stop-color="{CLAY}"/><stop offset="1" stop-color="#7C3719"/></linearGradient></defs>
<rect width="1080" height="1350" fill="url(#bg)"/>
<ellipse cx="540" cy="1040" rx="330" ry="86" fill="#3a2a22"/><ellipse cx="540" cy="1020" rx="330" ry="86" fill="#5b4638"/><ellipse cx="540" cy="1014" rx="250" ry="62" fill="#473a31"/>
<rect x="500" y="1090" width="80" height="260" fill="#3a2a22"/>
<path d="M360,1010 C360,760 420,640 470,520 L610,520 C660,640 720,760 720,1010 Z" fill="url(#cl)"/>
<ellipse cx="540" cy="520" rx="70" ry="22" fill="#6e3216"/>
<ellipse cx="540" cy="1010" rx="180" ry="46" fill="#a5532c"/>
<path d="M300,940 C380,880 470,880 540,910" stroke="#F3D6BE" stroke-width="40" stroke-linecap="round" fill="none"/><path d="M780,940 C700,880 610,880 540,910" stroke="#F3D6BE" stroke-width="40" stroke-linecap="round" fill="none"/>
<circle cx="860" cy="300" r="120" fill="#fff" opacity=".18"/>
""")),
    "shelf": (1080, 1350, False, svg(1080, 1350, f"""
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6EEE3"/><stop offset="1" stop-color="#E2D0BB"/></linearGradient></defs>
<rect width="1080" height="1350" fill="url(#bg)"/>
<rect x="0" y="560" width="1080" height="34" fill="#8a5a3a"/><rect x="0" y="594" width="1080" height="20" fill="#5b3a25"/>
<rect x="0" y="1080" width="1080" height="34" fill="#8a5a3a"/><rect x="0" y="1114" width="1080" height="20" fill="#5b3a25"/>
{mug(190, 410, .62, TEAL, "#CFE6E1", True, "a")}{mug(470, 410, .62, CREAM, "#fff", False, "b")}{mug(750, 410, .62, CLAY, "#F3C4A8", True, "c")}
{mug(330, 930, .62, CHAR, "#8a7d75", False, "d")}{mug(620, 930, .62, GOLD, "#FFF0C8", True, "e")}{mug(900, 930, .62, TEAL, CREAM, False, "f")}
""")),
    "mug-cutout": (900, 900, True, svg(900, 900, mug(340, 450, 1.9, TEAL, "#CFE6E1", True, "h"))),
    "mug-photo": (900, 900, False, svg(900, 900, '<defs><radialGradient id="pb" cx=".5" cy=".45" r=".75"><stop offset="0" stop-color="#F7F1E8"/><stop offset="1" stop-color="#DCCDB8"/></radialGradient></defs><rect width="900" height="900" fill="url(#pb)"/><ellipse cx="340" cy="690" rx="330" ry="46" fill="#000" opacity=".18"/>' + mug(340, 450, 1.9, TEAL, "#CFE6E1", True, "h"))),
    "backdrop": (1080, 1920, False, svg(1080, 1920, f"""
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6E9D8"/><stop offset=".62" stop-color="#E7C9A6"/><stop offset="1" stop-color="#B98059"/></linearGradient>
<radialGradient id="sp" cx=".5" cy=".55" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".65"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
<rect width="1080" height="1920" fill="url(#bg)"/><rect width="1080" height="1920" fill="url(#sp)"/>
<rect x="0" y="1240" width="1080" height="680" fill="#9b6a47" opacity=".55"/><rect x="0" y="1236" width="1080" height="8" fill="#6b4630" opacity=".6"/>
""")),
}


def main() -> None:
    project = Path(sys.argv[1])
    out = project / "assets" / "images"
    out.mkdir(parents=True, exist_ok=True)
    for name, (w, h, transparent, markup) in ASSETS.items():
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
            f.write(markup)
        r = subprocess.run(["node", str(ROOT / "scripts" / "render_svg.mjs"), f.name, str(out / f"{name}.png"), str(w), str(h)] + (["1"] if transparent else []), capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"could not render {name}: {(r.stderr or r.stdout)[-300:]}")
        print(f"[assets] {out / (name + '.png')} ({w}x{h}{', transparent' if transparent else ''})")


if __name__ == "__main__":
    main()
