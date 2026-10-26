from __future__ import annotations

import math

from ..core import component, tpl
from ._util import scoped

CSS = """
.yw{position:absolute;left:0;top:0;width:@W@px;height:@H@px}
.ylines,.ychart{position:absolute;left:0;top:0}
.ypanel{position:absolute;left:0;top:760px;width:@W@px;height:1160px;background:#fff;clip-path:polygon(0 8%,100% 0,100% 100%,0 100%)}
.shop{position:absolute}
"""


@component("coin_growth", key=lambda at, end, p: [at + 0.5, at + 1.0, at + 1.75])
def coin_growth(v, uid, at, end, bg="#F8D90F", *, word, counts=(1, 2, 4, 6, 9), yellow="#F8D90F", char="#333333", k=0):
    """Scale, made literal (library: yellow flat infographic): a diagonal white panel with dashed edges, three shops appearing one by one, coin
    stacks landing column by column like a bar chart (rising notes), and a trend line climbing to an arrow. No numbers. About 2 s."""
    u = uid + "_"
    colx = [190 + i * 170 for i in range(len(counts))]
    base, step = 1640, 34
    coin_svg, tops = "", []
    for i, (cx, n) in enumerate(zip(colx, counts)):
        for kk in range(n):
            y = base - 30 - kk * step
            coin_svg += (f'<g transform="translate({cx},{y})"><g id="{u}cn{i}_{kk}"><path d="M-70 0 v30 a70 20 0 0 0 140 0 v-30" fill="{yellow}" stroke="{char}" stroke-width="6" stroke-linejoin="round"/>'
                         f'<ellipse cx="0" cy="0" rx="70" ry="20" fill="{yellow}" stroke="{char}" stroke-width="6"/><ellipse cx="0" cy="0" rx="38" ry="10" fill="none" stroke="{char}" stroke-width="4"/></g></g>')
        tops.append((cx, base - 30 - (n - 1) * step))
    trend = "M" + " L".join(f"{x} {y - 95}" for x, y in tops)
    ylen = int(sum(math.dist((tops[i][0], tops[i][1] - 95), (tops[i + 1][0], tops[i + 1][1] - 95)) for i in range(len(tops) - 1))) + 10
    shop = lambda i, x: (f'<svg class="shop" id="{u}sh{i}" style="left:{x}px;top:540px" width="190" height="200" viewBox="0 0 190 200" fill="none" stroke="{char}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round">'
                         f'<path d="M20 70 L35 20 H155 L170 70 Z" fill="#fff"/><path d="M20 70 q18 24 37 0 q19 24 38 0 q19 24 38 0 q19 24 37 0" fill="{char}"/><rect x="30" y="86" width="130" height="96" fill="#fff"/>'
                         f'<rect x="78" y="116" width="40" height="66" fill="{yellow}"/><rect x="42" y="102" width="26" height="26" fill="{yellow}"/><rect x="126" y="102" width="26" height="26" fill="{yellow}"/></svg>')
    v.css(f"coin:{uid}", scoped(uid, CSS))
    html = f"""
  <div class="yw" id="{u}yw">
    <svg class="ylines" width="1080" height="1920" viewBox="0 0 1080 1920"><path d="M0 150 H1080 M0 1790 H1080" stroke="{char}" stroke-width="5" stroke-dasharray="26 18"/><path d="M0 853 L1080 760" stroke="{char}" stroke-width="5" stroke-dasharray="26 18"/></svg>
    <div class="ypanel"></div>
    <div class="stack" style="top:250px"><div class="line">{v.wd(f"{u}w", word, 215, char, False)}</div></div>
    {shop(0, 150)}{shop(1, 445)}{shop(2, 740)}
    <svg class="ychart" width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M90 {base} H990" stroke="{char}" stroke-width="8"/>{coin_svg}
      <path id="{u}trend" d="{trend}" stroke="{char}" stroke-width="9"/>
      <path id="{u}arr" d="M{tops[-1][0] - 52} {tops[-1][1] - 95 + 6} L{tops[-1][0] + 16} {tops[-1][1] - 140} L{tops[-1][0] + 26} {tops[-1][1] - 62}" stroke="{char}" stroke-width="11"/>
    </svg>
  </div>"""
    v.scene(uid, at, end, bg, html)
    js = tpl("""// coin growth $UID$
slam('#$U$w',$AT$,1.45,0.1); kick($AT$,14,$K$); flash($AT$,0.18,0.07);
tl.fromTo('#$U$yw',{x:700,opacity:0},{x:0,opacity:1,duration:0.26,ease:'power3.out'},$AT$);
[0,1,2].forEach(i => { tl.set('#$U$sh'+i,{scale:0,opacity:0,transformOrigin:'50% 100%'},0); tl.fromTo('#$U$sh'+i,{scale:0,opacity:0},{scale:1,opacity:1,duration:0.22,ease:'back.out(2.5)'},$AT$+0.3+i*0.22); });
$NC$.forEach((n,i) => { for (let k=0;k<n;k++) tl.fromTo('#$U$cn'+i+'_'+k,{y:-300,opacity:0},{y:0,opacity:1,duration:0.16,ease:'power2.in'},$AT$+0.28+i*0.15+k*0.026); });
tl.set('#$U$trend',{strokeDasharray:$YLEN$,strokeDashoffset:$YLEN$},0);
tl.fromTo('#$U$trend',{strokeDashoffset:$YLEN$},{strokeDashoffset:0,duration:0.45,ease:'power1.inOut'},$AT$+1.15);
tl.set('#$U$arr',{strokeDasharray:200,strokeDashoffset:200},0);
tl.fromTo('#$U$arr',{strokeDashoffset:200},{strokeDashoffset:0,duration:0.12,ease:'power2.out'},$AT$+1.6);
""", UID=uid, U=u, AT=at, K=k, NC=list(counts), YLEN=ylen)
    v.js(js)
    v.ev(at + 0.05, "slam", 1, label=word, sound="hit_s")
    v.ev(at, "transition", 1, label="yellow panel slides in", sound="card_in")
    for i in range(3):
        v.ev(at + 0.3 + i * 0.22, "pop", 1, label=f"shop {i + 1}", sound="card_in" if i == 0 else "bubble_note", note=i + 2)
    for i, n in enumerate(counts):
        v.ev(at + 0.28 + i * 0.15 + n * 0.026, "pop", 1, label=f"coin stack {i + 1}", sound="coin_note", note=i)
    v.ev(at + 1.1, "riser", 1, label="trend line climbs", t_end=at + 1.6, sound="grow")
    v.ev(at + 1.62, "notify", 2, label="arrow lands", sound="ping", note=6)
