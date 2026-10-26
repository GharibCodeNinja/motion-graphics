from __future__ import annotations

from ..core import component, tpl
from ._util import scoped

CSS = """
.vw{position:absolute;left:0;top:0;width:@W@px;height:@H@px}
.vfig{position:absolute;left:0;top:0}
.vbg{position:absolute;left:0;top:0;width:@W@px;height:@H@px;background:linear-gradient(180deg,#461A6C 0%,#270442 45%,#0D001D 100%)}
.vvig{position:absolute;left:0;top:0;width:@W@px;height:@H@px;background:radial-gradient(ellipse at 50% 55%,rgba(0,0,0,0) 40%,rgba(5,0,15,.55) 100%)}
.vcap{position:absolute;left:0;top:250px;width:@W@px;display:flex;justify-content:center}
"""


@component("silhouette_calm", key=lambda at, end, p: [at + 0.45, at + 1.2, at + 1.8])
def silhouette_calm(v, uid, at, end, bg="#270442", *, word, lav="#C6B0D8", calm_at=0.85, k=0):
    """From stress to calm in one picture (library: duotone silhouette story): a hunched silhouette with hands on the head, sweat drops and a
    tangled scribble overhead, jittering at a low frame rate; at calm_at seconds the scribble straightens into a clean line, the figure sits up,
    a halo glows and a cup steams. The whole figure is one function of the scene time, so it is exact under any seek. About 2 s."""
    u = uid + "_"
    ink = "#0B0420"
    v.css(f"sil:{uid}", scoped(uid, CSS))
    html = f"""
  <div class="vw" id="{u}vw">
    <div class="vbg"></div><div class="vvig"></div>
    <div class="vcap" id="{u}vcap">{v.wd(f"{u}w", word, 150, "#EDE3F7", False)}</div>
    <svg class="vfig" width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <g transform="translate(540 1330) scale(1.3) translate(-540 -1330)">
      <defs><radialGradient id="{u}halog"><stop offset="0" stop-color="{lav}" stop-opacity=".75"/><stop offset="1" stop-color="{lav}" stop-opacity="0"/></radialGradient></defs>
      <circle id="{u}halo" cx="540" cy="1060" r="420" fill="url(#{u}halog)" opacity="0"/>
      <path id="{u}tangle" d="M390 900 C 440 780, 570 980, 630 840 S 740 760, 700 890 S 520 780, 470 910 S 610 990, 680 905 S 560 830, 430 850" stroke="{lav}" stroke-width="11"/>
      <path id="{u}calmline" d="M360 880 H720" stroke="#2DEBD0" stroke-width="16"/><circle id="{u}calmdot" cx="720" cy="880" r="22" fill="#2DEBD0" stroke="none" opacity="0"/>
      <g fill="{lav}" stroke="none"><path id="{u}d0" d="M0 0 q-14 22 0 32 q14 -10 0 -32z"/><path id="{u}d1" d="M0 0 q-14 22 0 32 q14 -10 0 -32z"/><path id="{u}d2" d="M0 0 q-14 22 0 32 q14 -10 0 -32z"/></g>
      <rect x="395" y="1160" width="290" height="300" rx="46" fill="#1a0838" stroke="none"/>
      <path id="{u}torso" d="" fill="{ink}" stroke="{lav}" stroke-width="3"/>
      <rect x="512" y="1120" width="56" height="80" fill="{ink}" stroke="none"/>
      <circle id="{u}head" cx="540" cy="1085" r="60" fill="{ink}" stroke="{lav}" stroke-width="3"/>
      <path id="{u}armL" d="" stroke="{ink}" stroke-width="46"/><path id="{u}armR" d="" stroke="{ink}" stroke-width="46"/>
      <circle id="{u}handL" r="30" fill="{ink}" stroke="none"/><circle id="{u}handR" r="30" fill="{ink}" stroke="none"/>
      <rect x="130" y="1440" width="820" height="46" rx="6" fill="{ink}" stroke="{lav}" stroke-width="3"/><rect x="190" y="1486" width="40" height="330" fill="{ink}" stroke="none"/><rect x="850" y="1486" width="40" height="330" fill="{ink}" stroke="none"/>
      <path d="M410 1440 L430 1330 H650 L670 1440 Z" fill="{ink}" stroke="{lav}" stroke-width="3"/><circle cx="540" cy="1385" r="13" fill="{lav}" stroke="none"/>
      <g id="{u}cup" opacity="0"><rect x="716" y="1384" width="62" height="56" rx="8" fill="{ink}" stroke="{lav}" stroke-width="3"/><path d="M778 1396 q28 4 0 34" stroke="{lav}" stroke-width="6"/>
        <path id="{u}st0" d="M734 1366 q-14 -22 0 -42 q14 -20 0 -40" stroke="{lav}" stroke-width="5"/><path id="{u}st1" d="M760 1366 q-14 -22 0 -42 q14 -20 0 -40" stroke="{lav}" stroke-width="5"/></g>
      </g>
    </svg>
  </div>"""
    v.scene(uid, at, end, bg, html)
    dur = round(end - at, 3)
    js = tpl("""// silhouette $UID$
slam('#$U$w',$T$,1.45,0.1); kick($T$,14,$K$); flash($T$,0.18,0.07);
tl.fromTo('#$U$vw',{x:600,opacity:0},{x:0,opacity:1,duration:0.26,ease:'power3.out'},$T$);
tl.fromTo('#$U$vcap',{opacity:0,filter:'blur(14px)'},{opacity:1,filter:'blur(0px)',duration:0.35,ease:'power2.out'},$T$+0.15);
const P_$U$ = {tt:0};
const EC_$U$ = {L:[410,1345],R:[670,1345]}, HC_$U$ = {L:[392,1416],R:[690,1416]};
const ES_$U$ = {L:[385,1195],R:[695,1195]}, HS_$U$ = {L:[468,1112],R:[612,1112]};
const DROPS_$U$ = [[470,1040],[618,1030],[648,1112]];
function render_$U$(tt) {
  const s = 1 - sm($CALM$,$CALM$+0.4,tt);
  const fr = Math.floor(tt*14);
  const j = (k,amp) => hsh(fr,k)*2*amp*s;
  const up = 16*s;
  $('$U$head').setAttribute('cx',540+j(2,3)); $('$U$head').setAttribute('cy',1085+30*s+j(1,3));
  $('$U$torso').setAttribute('d',`M428 ${1285-up} Q438 ${1196-up} 540 ${1186-up+20*s} Q642 ${1196-up} 652 ${1285-up} L662 1445 L418 1445 Z`);
  const SL=[447,1262-up], SR=[633,1262-up];
  [['L',SL,'armL','handL',4],['R',SR,'armR','handR',7]].forEach(([k,S0,arm,hand,sd]) => {
    const E=[lerp(EC_$U$[k][0],ES_$U$[k][0],s)+j(sd,3), lerp(EC_$U$[k][1],ES_$U$[k][1],s)+j(sd+1,3)];
    const H=[lerp(HC_$U$[k][0],HS_$U$[k][0],s)+j(sd+2,4), lerp(HC_$U$[k][1],HS_$U$[k][1],s)+j(sd+3,4)];
    $('$U$'+arm).setAttribute('d',`M${S0[0]} ${S0[1]} L${E[0]} ${E[1]} L${H[0]} ${H[1]}`);
    $('$U$'+hand).setAttribute('cx',H[0]); $('$U$'+hand).setAttribute('cy',H[1]);
  });
  DROPS_$U$.forEach((d,i) => { const f=((tt*2.2+i*0.33)%1)*46; $('$U$d'+i).setAttribute('transform',`translate(${d[0]} ${d[1]+f})`); $('$U$d'+i).setAttribute('opacity',Math.max(0,s*(1-f/46))); });
  $('$U$tangle').setAttribute('transform',`translate(540 880) rotate(${j(3,6)}) scale(${0.3+0.7*s}) translate(-540 -880)`);
  $('$U$tangle').setAttribute('opacity',Math.min(1,s*1.5));
  $('$U$calmline').setAttribute('stroke-dasharray',380); $('$U$calmline').setAttribute('stroke-dashoffset',380*s);
  $('$U$calmdot').setAttribute('opacity',s<0.12?1:0);
  $('$U$halo').setAttribute('opacity',0.9*(1-s));
  $('$U$cup').setAttribute('opacity',Math.min(1,(1-s)*1.5));
  [0,1].forEach(i => { const f=((tt*0.9+i*0.5)%1); $('$U$st'+i).setAttribute('transform',`translate(0 ${-f*26})`); $('$U$st'+i).setAttribute('opacity',(1-s)*(1-f)); });
}
tl.fromTo(P_$U$,{tt:0},{tt:$DUR$,duration:$DUR$,ease:'none',onUpdate:() => render_$U$(P_$U$.tt)},$T$);
render_$U$(0);
""", UID=uid, U=u, T=at, K=k, DUR=dur, CALM=calm_at)
    v.js(js)
    v.ev(at + 0.2, "slam", 1, label=word, sound="hit_s")
    v.ev(at, "transition", 2, label="violet scene slides in", sound="whoosh_m")
    for i, tt in enumerate((0.15, 0.42, 0.66)):
        v.ev(at + tt, "slam", 1, label=f"heartbeat {i + 1}", sound="heartbeat")
    v.ev(at + 0.3, "glitch", 1, label="stress stutter", sound="glitch")
    v.ev(at + 0.58, "glitch", 1, label="stress stutter", sound="glitch")
    v.ev(at + calm_at + 0.05, "transition", 2, label="scribble snaps into a line", sound="snap_shut")
    v.ev(at + calm_at + 0.15, "air", 1, label="exhale", sound="exhale")
    v.ev(at + calm_at + 0.5, "notify", 2, label="calm", sound="chime_big")
    v.ev(at + calm_at + 0.65, "notify", 1, label="steam note", sound="ping", note=3)
