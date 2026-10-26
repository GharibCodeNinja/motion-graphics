from __future__ import annotations

from ..core import component, tpl
from ._util import scoped

CSS = """
.grain{position:absolute;left:0;top:0;mix-blend-mode:multiply;pointer-events:none}
.vig{position:absolute;left:0;top:0;width:@W@px;height:@H@px;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 55%,rgba(60,40,15,.28) 100%)}
.dust{position:absolute;border-radius:50%;background:#2a2118}
.mwrap{position:relative;padding:0 70px}
.matte{position:absolute;left:0;right:0;top:6%;bottom:2%;background:$RED$;transform-origin:100% 50%}
.mwrap .wd{position:relative}
.doodle{position:absolute;left:0;top:0;pointer-events:none}
.bkt{position:absolute;width:70px;height:70px;border:0 solid $BLACK$}
.bkt.tl{border-left-width:9px;border-top-width:9px}.bkt.tr{border-right-width:9px;border-top-width:9px}
.bkt.bl{border-left-width:9px;border-bottom-width:9px}.bkt.br{border-right-width:9px;border-bottom-width:9px}
.wipe{position:absolute;left:0;top:0;width:1300px;height:@H@px;background:$RED$}
.ink{position:absolute;left:480px;top:900px;width:120px;height:120px;border-radius:50%;background:$INKTO$;opacity:0}
"""


def _key(at, end, p):
    beat = p.get("beat") or 0.5
    return [at + 0.45, at + 2 * beat + 0.3, at + 3 * beat + 0.3]


@component("paper_beat", key=_key)
def paper_beat(v, uid, at, end, bg="#EFE7D6", *, words, beat=None, font="Rakkas", weight="400", red="#D8321F", black="#14110F", ink_to="dark", size=262, stack_top=400):
    """A deliberate style break (library: grunge-paper kinetic type): cream paper with grain and dust, a jagged red brush wipe, three words in
    hand-brushed type, a red scribble underline, a red matte brushing in behind the last word, corner brackets, a hand-drawn arrow and stars,
    and an ink circle that swallows the page into the next scene (the drop). Three words; words[2] sits on the red matte."""
    u = uid + "_"
    beat = beat or v.grid.period
    tb = [round(at + k * beat, 3) for k in range(4)]
    paper = v.color(bg)
    ts = min(v.fit(w, size, 880, font, weight) for w in words)
    lh = int(ts * 1.28)
    by0, by1 = stack_top - 30, stack_top + 3 * lh + 10
    dust = "".join(f'<i class="dust" style="left:{(i * 197) % 1040}px;top:{(i * 331) % 1880}px;width:{2 + i % 4}px;height:{2 + i % 3}px;opacity:{0.25 + (i % 5) / 12:.2f}"></i>' for i in range(46))
    left_edge = ",".join(f"{(i * 5 + 3) % 8}% {int(100 * i / 10)}%" for i in range(11))
    right_edge = ",".join(f"{100 - (i * 7 + 2) % 9}% {int(100 - 100 * i / 10)}%" for i in range(11))
    clip = f"polygon({left_edge},{right_edge})"
    css = tpl(CSS, RED=red, BLACK=black, INKTO=v.color(ink_to))
    v.css(f"paper:{uid}", scoped(uid, css))
    bk = lambda c, x, y: f'<i class="bkt {c}" style="left:{x}px;top:{y}px"></i>'
    html = f"""
  <svg class="grain" width="1080" height="1920" viewBox="0 0 1080 1920"><filter id="{u}nz"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="11"/><feColorMatrix values="0 0 0 0 0.2  0 0 0 0 0.15  0 0 0 0 0.1  0 0 0 0.9 0"/></filter><rect width="1080" height="1920" filter="url(#{u}nz)" opacity="0.28"/></svg>
  <div class="vig"></div>{dust}
  <div class="stack" style="top:{stack_top}px">
    <div class="line">{v.wd(f"{u}t0", words[0], ts, black, False, font=font, weight=weight, maxw=880)}</div>
    <div class="line">{v.wd(f"{u}t1", words[1], ts, black, False, font=font, weight=weight, maxw=880)}</div>
    <div class="line"><div class="mwrap"><i class="matte" id="{u}matte" style="clip-path:{clip}"></i>{v.wd(f"{u}t2", words[2], ts, paper, False, font=font, weight=weight, maxw=880)}</div></div>
  </div>
  <svg class="doodle" width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <path id="{u}scr" d="M250 {stack_top + lh + int(lh * 0.92)} C 330 {stack_top + lh + int(lh * 0.98)}, 410 {stack_top + lh + int(lh * 0.86)}, 500 {stack_top + lh + int(lh * 0.95)} S 700 {stack_top + lh + int(lh * 0.88)}, 830 {stack_top + lh + int(lh * 0.94)}" stroke="{red}" stroke-width="14"/>
    <path id="{u}arw" d="M300 {by1 + 130} C 330 {by1 + 330}, 560 {by1 + 260}, 640 {by1 + 470}" stroke="{black}" stroke-width="12"/>
    <path id="{u}arh" d="M590 {by1 + 420} L 645 {by1 + 490} L 700 {by1 + 410}" stroke="{black}" stroke-width="12"/>
    <g id="{u}st1" stroke="{red}" stroke-width="9"><path d="M140 300 v70 M105 335 h70 M115 310 l50 50 M165 310 l-50 50"/></g>
    <g id="{u}st2" stroke="{black}" stroke-width="8"><path d="M930 {by1 + 120} v60 M900 {by1 + 150} h60 M908 {by1 + 128} l44 44 M952 {by1 + 128} l-44 44"/></g>
  </svg>
  {bk("tl", 80, by0)}{bk("tr", 930, by0)}{bk("bl", 80, by1 - 70)}{bk("br", 930, by1 - 70)}
  <i class="wipe" id="{u}wipe" style="clip-path:polygon({left_edge},{right_edge})"></i>
  <i class="ink" id="{u}ink"></i>"""
    v.scene(uid, at, end, bg, html)
    js = tpl("""// paper $UID$
tl.set('#$U$wipe',{x:0},0);
tl.fromTo('#$U$wipe',{x:0},{x:-1500,duration:0.3,ease:'power3.in'},$T0$);
['#$U$t0','#$U$t1'].forEach((s,i) => { tl.set(s,{opacity:0},0); tl.fromTo(s,{scale:1.35,opacity:0,rotation:i?2:-2},{scale:1,opacity:1,rotation:0,duration:0.14,ease:'power4.out'},$T0$+0.25+i*($T1$-$T0$-0.25)); });
tl.set('#$U$scr',{strokeDasharray:700,strokeDashoffset:700},0);
tl.fromTo('#$U$scr',{strokeDashoffset:700},{strokeDashoffset:0,duration:0.25,ease:'power2.out'},$T1$+0.2);
tl.set('#$U$matte',{scaleX:0},0); tl.set('#$U$t2',{opacity:0},0);
tl.fromTo('#$U$matte',{scaleX:0},{scaleX:1,duration:0.2,ease:'power3.out'},$T2$-0.1);
tl.fromTo('#$U$t2',{scale:1.4,opacity:0,rotation:-3},{scale:1,opacity:1,rotation:0,duration:0.13,ease:'power4.out'},$T2$);
kick($T2$,14,2);
['tl','tr','bl','br'].forEach((c,i) => { tl.set('#sc_$UID$ .bkt.'+c,{scale:0,opacity:0},0); tl.fromTo('#sc_$UID$ .bkt.'+c,{scale:0,opacity:0},{scale:1,opacity:1,duration:0.16,ease:'back.out(3)'},$T2$+0.05+i*0.04); });
tl.set('#$U$arw',{strokeDasharray:600,strokeDashoffset:600},0); tl.set('#$U$arh',{strokeDasharray:200,strokeDashoffset:200},0);
tl.fromTo('#$U$arw',{strokeDashoffset:600},{strokeDashoffset:0,duration:0.18,ease:'power2.out'},$T3$);
tl.fromTo('#$U$arh',{strokeDashoffset:200},{strokeDashoffset:0,duration:0.08,ease:'power2.out'},$T3$+0.18);
['#$U$st1','#$U$st2'].forEach((s,i) => { tl.set(s,{opacity:0,scale:0.2,svgOrigin:i?'930 1500':'140 335'},0); tl.fromTo(s,{opacity:0,scale:0.2},{opacity:1,scale:1,duration:0.2,ease:'back.out(3)'},$T3$-0.2+i*0.12); });
tl.set('#$U$ink',{scale:0.3,opacity:0},0);
tl.fromTo('#$U$ink',{scale:0.3,opacity:1},{scale:22,opacity:1,duration:$INKZ$,ease:'power3.in'},$T3$+0.06);
""", UID=uid, U=u, T0=tb[0], T1=tb[1], T2=tb[2], T3=tb[3], INKZ=round(end - (tb[3] + 0.06), 3))
    v.js(js)
    v.ev(tb[0], "transition", 2, label="brush wipe", sound="brush")
    v.ev(tb[0] + 0.25, "cut", 2, label=words[0], sound="paper")
    v.ev(tb[1], "cut", 2, label=words[1], sound="paper")
    v.ev(tb[1] + 0.2, "type", 1, label="underline scribble", t_end=tb[1] + 0.45, sound="scribble")
    v.ev(tb[2] - 0.1, "transition", 1, label="red matte", sound="whoosh_s")
    v.ev(tb[2], "slam", 2, label=words[2], sound="hit_m")
    v.ev(tb[2] + 0.05, "pop", 1, label="brackets", sound="card_in")
    v.ev(tb[3], "type", 1, label="arrow", t_end=tb[3] + 0.26, sound="scribble")
    v.ev(tb[3], "notify", 1, label="doodle star", sound="ping", note=1)
    v.ev(tb[0] + 0.1, "riser", 2, label="riser", t_end=end)
    v.ev(end - 0.05, "transition", 2, label="ink swallows the page", sound="suck")
