"""Small helpers shared by components."""
from __future__ import annotations


def box(cls: str, x, y, w, h, style: str = "", inner: str = "") -> str:
    return f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">{inner}</div>'


def svg(inner: str, w: int = 700, h: int = 700, cls: str = "ic") -> str:
    return f'<svg class="{cls}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def scoped(uid: str, css: str) -> str:
    """Prefix every rule of a CSS block with the scene id, so two instances of a component cannot collide."""
    out = []
    for rule in css.strip().split("}"):
        if "{" not in rule:
            continue
        sel, body = rule.split("{", 1)
        sel = ",".join(f"#sc_{uid} {s.strip()}" if s.strip() else s for s in sel.split(","))
        out.append(f"{sel}{{{body}}}")
    return "\n".join(out)


UI_CSS = """
.av{display:block;width:46px;height:46px;border-radius:50%;background:@ACCENT@}
.spark{display:block;width:34px;height:34px;background:@ACCENT2@;clip-path:polygon(50% 0,62% 38%,100% 50%,62% 62%,50% 100%,38% 62%,0 50%,38% 38%)}
.glass{position:absolute;border-radius:40px;border:3px solid rgba(25,182,255,.7);background:linear-gradient(160deg,rgba(25,182,255,.20),rgba(7,39,52,.88));box-shadow:0 0 70px rgba(25,182,255,.30),inset 0 0 50px rgba(25,182,255,.10);overflow:hidden}
.tick{display:block;width:44px;height:44px;border-radius:50%;background:@ACCENT2@;position:relative;margin-right:auto}
.tick:after{content:"";position:absolute;left:12px;top:8px;width:12px;height:22px;border:solid @DARK@;border-width:0 6px 6px 0;transform:rotate(40deg)}
"""


def rgba(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a) + 0.05, luminance(b) + 0.05
    return max(la, lb) / min(la, lb)


def readable(v, bg: str, *prefs: str, minimum: float = 3.0) -> str:
    """The first palette colour among `prefs` that reads on `bg` (contrast >= minimum); falls back to black or white."""
    base = v.color(bg)
    for p in prefs:
        if contrast(v.color(p), base) >= minimum:
            return p
    return "#111111" if luminance(base) > 0.5 else "#FFFFFF"


def image_size(path) -> tuple[int, int]:
    """(width, height) of a PNG or JPEG file, read from its header (no imaging library needed)."""
    import struct
    from pathlib import Path
    b = Path(path).read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    raise ValueError(f"{path}: not a PNG or JPEG file")
