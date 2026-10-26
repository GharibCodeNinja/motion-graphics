from __future__ import annotations

from pathlib import Path

from ..core import component, tpl
from ._util import scoped

CSS = """
.lm{position:absolute;left:360px;top:520px;width:360px;height:auto}
.lw{position:absolute;left:190px;top:900px;width:700px;height:auto}
.e2{opacity:.28;transform:scaleY(-1);-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,.9),rgba(0,0,0,0) 55%);mask-image:linear-gradient(to bottom,rgba(0,0,0,.9),rgba(0,0,0,0) 55%)}
.lw.e2{top:1018px}
.kwpill{position:absolute;left:0;top:1360px;width:@W@px;display:flex;justify-content:center}
.kwpill span{display:block;font-size:84px;font-weight:800;color:@ACCENT@;border:6px solid @ACCENT@;border-radius:80px;padding:6px 76px 14px;box-shadow:0 0 50px rgba(25,182,255,.4)}
"""


def _png_size(path: Path) -> tuple[int, int]:
    import cv2
    im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    return (im.shape[1], im.shape[0]) if im is not None else (700, 123)


@component("end_card", key=lambda at, end, p: [at + 0.6, at + 1.6])
def end_card(v, uid, at, end, bg="dark", *, mark="assets/images/logo-mark.png", wordmark="assets/images/logo-wordmark.png", keyword=None):
    """The brand's end card: the logo mark lands with a flash, the wordmark rises under it with a mirror reflection, and the call-to-action keyword
    pulses in a pill. Logo files are PNGs with transparency in the project's assets/images. Hold it at least 2 s."""
    u = uid + "_"
    ww, wh = _png_size(v.project / wordmark)
    echo_h = int(700 * wh / ww)
    v.css(f"end:{uid}", scoped(uid, CSS))
    pill = f'<div class="kwpill" id="{u}kwp"><span class="ar">{keyword}</span></div>' if keyword else ""
    html = f"""
  <div class="glow big"></div>
  <img class="lm" id="{u}lm" src="{mark}" alt=""/>
  <img class="lw" id="{u}lw" src="{wordmark}" alt=""/>
  <div class="lw e2" id="{u}lwe" style="background:url({wordmark}) center/100% 100% no-repeat;height:{echo_h}px"></div>
  {pill}"""
    v.scene(uid, at, end, bg, html)
    js = tpl("""// end card $UID$
flash($T$,0.9,0.14); kick($T$,16,0);
tl.fromTo('#$U$lm',{scale:0.5,opacity:0},{scale:1,opacity:1,duration:0.18,ease:'back.out(2.2)'},$T$);
tl.fromTo('#$U$lw',{y:30,opacity:0},{y:0,opacity:1,duration:0.3,ease:'power3.out'},$T$+0.3);
tl.fromTo('#$U$lwe',{y:-30,opacity:0},{y:0,opacity:0.28,duration:0.3,ease:'power3.out'},$T$+0.3);
""", UID=uid, U=u, T=at)
    if keyword:
        js += tpl("""tl.set('#$U$kwp',{scale:0.6,opacity:0},0);
tl.fromTo('#$U$kwp',{scale:0.6,opacity:0},{scale:1,opacity:1,duration:0.25,ease:'back.out(3)'},$T$+0.45);
tl.fromTo('#$U$kwp',{scale:1},{scale:1.06,duration:0.5,yoyo:true,repeat:3,ease:'sine.inOut'},$T$+0.8);
""", U=u, T=at)
    v.js(js)
    v.ev(at, "slam", 3, label="logo", sound="logo")
    v.ev(at + 0.3, "transition", 1, label="wordmark", sound="whoosh_s")
    if keyword:
        v.ev(at + 0.45, "notify", 1, label="keyword pill", sound="ping", note=2)
