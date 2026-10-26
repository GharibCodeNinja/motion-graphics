from __future__ import annotations

from ..core import component, tpl
from ._util import box, luminance, scoped

CSS = """
.fr{position:absolute;left:0;top:0;width:@W@px;height:@H@px}
.frag{position:absolute;opacity:.30}
.frag.bub{background:@ACCENT@;opacity:.33}
.frag.card{border:7px solid @ACCENT@;border-radius:26px;display:flex;flex-direction:column;gap:16px;padding:22px;opacity:.5}
.frag.card .av{display:block;width:46px;height:46px;border-radius:50%;background:@ACCENT@}
.frag.card b{display:block;height:14px;border-radius:7px;background:@ACCENT@;width:80%}
.frag.card b.s{width:50%}
.frag.file{border:7px solid @ACCENT@;border-radius:14px;padding:30px 24px;display:flex;flex-direction:column;gap:18px;opacity:.5}
.frag.file b{display:block;height:14px;border-radius:7px;background:@ACCENT@;width:90%}
.frag.file b.s{width:60%}
.frag.row{border:7px solid @ACCENT@;border-radius:22px;display:flex;align-items:center;gap:24px;padding:0 26px;opacity:.5}
.frag.row i{display:block;width:38px;height:38px;border:7px solid @ACCENT@;border-radius:10px}
.frag.row b{display:block;height:16px;border-radius:8px;background:@ACCENT@;flex:1}
"""


def fragments(kind: str) -> str:
    r = ""
    if kind == "bubbles":
        for x, y, w, rot in [(90, 250, 520, -4), (380, 420, 600, 3), (140, 1280, 640, 2), (330, 1460, 560, -3), (110, 1630, 480, 4)]:
            r += box("frag bub", x, y, w, 110, f"transform:rotate({rot}deg);border-radius:50px;")
    elif kind == "cards":
        for x, y, rot in [(70, 190, -6), (400, 340, 5), (740, 230, -3), (160, 1330, 4), (520, 1480, -5), (800, 1300, 6)]:
            r += box("frag card", x, y, 250, 150, f"transform:rotate({rot}deg);", '<i class="av"></i><b></b><b class="s"></b>')
    elif kind == "files":
        for x, y, rot in [(80, 230, -18), (420, 150, 14), (770, 300, -8), (130, 1350, 12), (480, 1540, -15), (790, 1400, 20), (300, 1230, 7)]:
            r += box("frag file", x, y, 170, 215, f"transform:rotate({rot}deg);", "<b></b><b class='s'></b><b class='s'></b>")
    elif kind == "rows":
        for i in range(6):
            r += box("frag row", 150, 1270 + i * 100, 780, 78, "", "<i></i><b></b>")
        r += box("frag row", 150, 240, 780, 78, "", "<i></i><b></b>") + box("frag row", 150, 345, 780, 78, "", "<i></i><b></b>")
    return r


@component("flip_phrase", key=lambda at, end, p: [at + 0.3])
def flip_phrase(v, uid, at, end, bg="dark", *, lines, fragment="bubbles", sound="cut", extra_glitch=False, k=1, ink=None, top=640):
    """A hard flip: a two-line phrase in giant type on a flat background, with UI fragments (bubbles, cards, files or rows) popping in behind it.
    Use several in a row, alternating light and dark, for a problem list."""
    u = uid + "_"
    colour = v.color(bg)
    text_colour = ink or ("ink" if luminance(colour) > 0.5 else "white")
    v.css(f"flip:{uid}", scoped(uid, CSS))
    cells = "".join(f'<div class="line">{v.wd(f"{u}l{i}", ln, 215, text_colour, False)}</div>' for i, ln in enumerate(lines))
    v.scene(uid, at, end, bg, f'<div class="fr">{fragments(fragment)}</div><div class="stack" style="top:{top}px">{cells}</div>')
    js = f"// flip {uid}\nslam('#{u}l0',{at},1.35,0.09);\n"
    if len(lines) > 1:
        js += f"slam('#{u}l1',{round(at + 0.06, 3)},1.35,0.09);\n"
    js += f"tl.fromTo('#sc_{uid} .frag',{{scale:0.4,opacity:0}},{{scale:1,opacity:1,duration:0.22,ease:'back.out(2)',stagger:0.03}},{round(at + 0.02, 3)});\nkick({at},14,{k});\n"
    v.js(js)
    v.ev(at, "cut", 2, label=" ".join(lines), sound=sound)
    if extra_glitch:
        v.ev(at, "glitch", 1, label=" ".join(lines) + " (glitch)", sound="glitch")
