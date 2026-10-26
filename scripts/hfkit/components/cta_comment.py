from __future__ import annotations

from ..core import component, tpl
from ._util import UI_CSS, scoped

CSS = """
.cbox{padding:0}
.cbox .av{position:absolute;right:36px;top:52px;width:46px;height:46px;background:@ACCENT@}
.field{position:absolute;right:112px;left:190px;top:34px;height:82px;border-radius:44px;background:rgba(4,20,28,.7);border:2px solid rgba(25,182,255,.5);display:flex;align-items:center;padding:0 28px;gap:6px}
.kw{font-size:54px;font-weight:800;color:@ACCENT@}
.caret{display:block;width:5px;height:50px;background:@WHITE@;border-radius:3px}
.post{position:absolute;left:34px;top:46px;font-size:36px;font-weight:800;color:@ACCENT@}
"""


@component("cta_comment", key=lambda at, end, p: [at + 0.3, at + 0.8, at + 1.3])
def cta_comment(v, uid, at, end, bg="dark", *, top_text, keyword, line_a, line_b, post_label="نشر", k=1):
    """Call to action as a comment: a headline slams in, a comment box appears and the keyword is typed into it (per word, never per letter, so
    Arabic stays joined), 'post' is pressed, and the offer lands in two lines. About 2 s."""
    u = uid + "_"
    v.css("ui", UI_CSS)
    v.css(f"cta:{uid}", scoped(uid, CSS))
    html = f"""
  <div class="glow"></div>
  <div class="stack" style="top:330px"><div class="line">{v.wd(f"{u}c0", top_text, 190, "white", False)}</div></div>
  <div class="glass cbox" id="{u}cbox" style="left:110px;top:770px;width:860px;height:150px">
    <i class="av"></i><div class="field"><span class="kw ar" id="{u}kw">{keyword}</span><i class="caret" id="{u}caret"></i></div><span class="post ar" id="{u}post">{post_label}</span>
  </div>
  <div class="stack" style="top:1040px"><div class="line">{v.wd(f"{u}c1", line_a, 130, "white", False)}</div><div class="line">{v.wd(f"{u}c2", line_b, 150, "accent2", True)}</div></div>"""
    v.scene(uid, at, end, bg, html)
    key, trial = round(at + 0.5, 3), round(at + 1.0, 3)
    js = tpl("""// cta $UID$
slam('#$U$c0',$AT$,1.45,0.1); kick($AT$,12,$K$);
tl.fromTo('#$U$cbox',{y:70,opacity:0},{y:0,opacity:1,duration:0.3,ease:'power3.out'},$AT$+0.15);
tl.set('#$U$kw',{clipPath:'inset(0 0 0 100%)'},0);
tl.fromTo('#$U$kw',{clipPath:'inset(0 0 0 100%)'},{clipPath:'inset(0 0 0 0%)',duration:0.4,ease:'steps(4)'},$KEY$);
tl.fromTo('#$U$caret',{opacity:1},{opacity:0,duration:0.01},$KEY$+0.43);
tl.fromTo('#$U$post',{scale:1},{scale:1.3,duration:0.1,yoyo:true,repeat:1},$KEY$+0.55);
slam('#$U$c1',$TRIAL$-0.12,1.3,0.1); slam('#$U$c2',$TRIAL$,1.5,0.1); kick($TRIAL$,14,2); flash($TRIAL$,0.3,0.1);
""", UID=uid, U=u, AT=at, K=k, KEY=key, TRIAL=trial)
    v.js(js)
    v.ev(at, "transition", 2, label="cta in", sound="whoosh_m")
    v.ev(at + 0.02, "slam", 2, label=top_text, sound="hit_m")
    v.ev(at + 0.15, "pop", 1, label="comment box", sound="card_in")
    v.ev(at + 0.5, "type", 1, label=keyword, t_end=at + 0.92)
    v.ev(at + 0.93, "click", 2, label="post", sound="send")
    v.ev(trial, "notify", 3, label=line_b, sound="chime_big")
    v.ev(trial, "slam", 2, label=line_b, sound="hit_m")
