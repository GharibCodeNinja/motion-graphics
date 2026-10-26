from __future__ import annotations

from ..core import component, tpl
from ._util import UI_CSS, scoped, svg

CSS = """
.icwrap{position:absolute;left:0;top:760px;width:@W@px;display:flex;justify-content:center;align-items:center}
.badge{position:absolute;right:140px;display:flex;align-items:center;gap:16px;background:@ACCENT2@;border-radius:50px;padding:14px 34px;font-size:48px;font-weight:800;color:@DARK@}
.badge .tick{background:@DARK@;margin:0;width:50px;height:50px}.badge .tick:after{border-color:@ACCENT2@;left:14px;top:9px}
"""

KINDS = {"clock": dict(bg="dark", word="accent"), "checklist": dict(bg="light", word="ink"), "growth": dict(bg="dark", word="accent")}


@component("icon_benefit", key=lambda at, end, p: [at + 0.35, at + 0.8])
def icon_benefit(v, uid, at, end, bg=None, *, kind, word, k=0, badge_text="تم البيع"):
    """One benefit as a word and an animated icon: kind = clock (hands wind back, ticks), checklist (rows tick one by one, a bar fills) or
    growth (a line climbs to an arrow, a badge pops). About 1 s each."""
    u = uid + "_"
    spec = KINDS[kind]
    bg = bg or spec["bg"]
    ink, accent, accent2, white = v.color("ink"), v.color("accent"), v.color("accent2"), v.color("white")
    v.css("ui", UI_CSS)
    v.css(f"benefit:{uid}", scoped(uid, CSS + f".badge{{top:{1240 if v.legacy else 520}px}}"))
    head = f'<div class="stack" style="top:300px"><div class="line">{v.wd(f"{u}w", word, 215, spec["word"], True)}</div></div>'
    common = tpl("slam('#$U$w',$AT$,1.45,0.1); kick($AT$,14,$K$); flash($AT$,0.18,0.07);\n", U=u, AT=at, K=k)
    if kind == "clock":
        ticks = "".join(f'<line x1="350" y1="120" x2="350" y2="145" transform="rotate({a} 350 350)"/>' for a in range(0, 360, 30))
        icon = svg(f"""
  <circle cx="350" cy="350" r="250" stroke="{accent}" stroke-width="16" opacity=".95"/>
  <g id="{u}ticks" stroke="{accent}" stroke-width="10">{ticks}</g>
  <line id="{u}hand" x1="350" y1="350" x2="350" y2="170" stroke="{accent2}" stroke-width="18"/>
  <line id="{u}hand2" x1="350" y1="350" x2="350" y2="235" stroke="{white}" stroke-width="16"/>
  <circle cx="350" cy="350" r="22" fill="{accent2}" stroke="none"/>""")
        extra = ""
        js = common + tpl("""tl.fromTo('#$U$hand',{rotation:0,svgOrigin:'350 350'},{rotation:-720,svgOrigin:'350 350',duration:0.95,ease:'power2.inOut'},$AT$);
tl.fromTo('#$U$hand2',{rotation:0,svgOrigin:'350 350'},{rotation:-60,svgOrigin:'350 350',duration:0.95,ease:'power2.inOut'},$AT$);
tl.fromTo('#$U$ticks',{opacity:0.2},{opacity:1,duration:0.3},$AT$);
""", U=u, AT=at)
        v.ev(at, "slam", 2, label=word, sound="hit_m")
        v.ev(at + 0.2, "click", 1, label="clock ticks", sound="clock")
        v.ev(at + 0.7, "click", 1, label="clock ticks", sound="clock")
    elif kind == "checklist":
        ck = ""
        for i in range(4):
            y = 60 + i * 130
            ck += (f'<rect x="60" y="{y}" width="580" height="96" rx="26" stroke="{ink}" stroke-width="8" fill="none"/><circle id="{u}c{i}" cx="570" cy="{y + 48}" r="30" stroke="{ink}" stroke-width="8"/>'
                   f'<path id="{u}k{i}" d="M552 {y + 48} l14 14 l26 -30" stroke="{ink}" stroke-width="10" opacity="0"/><rect x="110" y="{y + 38}" width="{300 - i * 30}" height="20" rx="10" fill="{ink}" opacity=".35" stroke="none"/>')
        ck += f'<rect x="60" y="610" width="580" height="30" rx="15" stroke="{ink}" stroke-width="6" fill="none"/><rect id="{u}bar" x="64" y="614" width="572" height="22" rx="11" fill="{accent}" stroke="none"/>'
        icon, extra = svg(ck), ""
        js = common
        for i in range(4):
            js += tpl("tl.fromTo('#$U$k$I$',{opacity:0},{opacity:1,duration:0.01},$T$); tl.fromTo('#$U$c$I$',{fill:'rgba(25,182,255,0)'},{fill:'#19B6FF',duration:0.12},$T$);\n", U=u, I=i, T=round(at + 0.15 + i * 0.2, 3))
        js += tpl("tl.fromTo('#$U$bar',{scaleX:0,transformOrigin:'100% 50%'},{scaleX:1,transformOrigin:'100% 50%',duration:0.9,ease:'power2.out'},$T$);\n", U=u, T=round(at + 0.05, 3))
        v.ev(at, "slam", 2, label=word, sound="hit_m")
        v.ev(at + 0.05, "riser", 1, label="bar fills", t_end=at + 0.95, sound="grow")
        for i in range(4):
            v.ev(at + 0.15 + i * 0.2, "click", 1, label=f"check {i + 1}", sound="tick_note", note=i)
    else:  # growth
        icon = svg(f"""
  <path d="M60 620 H640" stroke="{accent}" stroke-width="6" opacity=".35"/><path d="M60 60 V620" stroke="{accent}" stroke-width="6" opacity=".35"/>
  <polyline id="{u}line" points="80,560 200,470 300,500 420,330 530,260 640,110" stroke="{accent2}" stroke-width="22"/>
  <path id="{u}arrow" d="M590 100 L650 100 L650 160" stroke="{accent2}" stroke-width="22"/>""")
        extra = f'<div class="badge" id="{u}badge"><i class="tick on"></i><span class="ar">{badge_text}</span></div>'
        js = common + tpl("""tl.set('#$U$line',{strokeDasharray:760,strokeDashoffset:760},0); tl.set('#$U$arrow',{opacity:0},0);
tl.fromTo('#$U$line',{strokeDashoffset:760},{strokeDashoffset:0,duration:0.65,ease:'power2.out'},$A$);
tl.fromTo('#$U$arrow',{opacity:0},{opacity:1,duration:0.05},$B$);
tl.fromTo('#$U$badge',{scale:0,opacity:0},{scale:1,opacity:1,duration:0.22,ease:'back.out(3)'},$C$);
""", U=u, A=round(at + 0.05, 3), B=round(at + 0.62, 3), C=round(at + 0.6, 3))
        v.ev(at, "slam", 2, label=word, sound="hit_m")
        v.ev(at + 0.05, "riser", 1, label="growth line", t_end=at + 0.7, sound="grow")
        v.ev(at + 0.62, "notify", 2, label="won badge", sound="chime_big")
    v.scene(uid, at, end, bg, head + f'<div class="icwrap">{icon}{extra}</div>')
    v.js(f"// benefit {uid} ({kind})\n" + js)
