"""signature_visual: a scene drawn entirely in code on a canvas (a 3D field of cubes, a particle flow that condenses into a ring and bursts, a liquid blob), the 'how did they
make that' moment of a video. It needs no photo and no client asset. Every frame is a pure function of time (seeded randomness, closed-form motion), so it renders
identically on every seek."""
from __future__ import annotations

import json

from ..core import component
from ._util import readable
from .native import ALL, _fg, _finish, _pop, _scene

DRAW = {
"cubes": """
const N=5,S=58;      // N*S*1.73 must stay inside half the width, or the field is cropped
const mix=(a,b,k)=>a.map((v,i)=>Math.round(v+(b[i]-v)*k));
const col=(c,f)=>'rgb('+c.map(v=>Math.round(v*f)).join(',')+')';
function draw(t){
  g.clearRect(0,0,CW,CH);
  const u=t/D, fade=Math.min(1,u*5)*Math.min(1,(1-u)*8+0.15);
  g.globalAlpha=fade;
  const ang=t*0.32+0.5, co=Math.cos(ang), si=Math.sin(ang), items=[];
  for(let i=-N;i<=N;i++)for(let j=-N;j<=N;j++){
    const x=i*S,y=j*S,d=Math.hypot(x,y)/S;
    const h=(20+92*(0.5+0.5*Math.sin(d*0.9-t*3.1)))*Math.max(0,Math.min(1,1.3-d/(N+1)));
    const rx=x*co-y*si, ry=x*si+y*co;
    items.push({sx:(rx-ry)*0.866,sy:(rx+ry)*0.5,h,f:Math.min(1,h/150)});
  }
  items.sort((p,q)=>p.sy-q.sy);
  const a=S*0.44, ox=CW/2, oy=CH*0.56;
  for(const it of items){
    const x=ox+it.sx, y=oy+it.sy, top=y-it.h, c=mix(CA,CB,it.f);
    g.fillStyle=col(c,1.0);g.beginPath();g.moveTo(x,top-a*0.5);g.lineTo(x+a*0.866,top);g.lineTo(x,top+a*0.5);g.lineTo(x-a*0.866,top);g.closePath();g.fill();
    g.fillStyle=col(c,0.66);g.beginPath();g.moveTo(x-a*0.866,top);g.lineTo(x,top+a*0.5);g.lineTo(x,y+a*0.5);g.lineTo(x-a*0.866,y);g.closePath();g.fill();
    g.fillStyle=col(c,0.42);g.beginPath();g.moveTo(x+a*0.866,top);g.lineTo(x,top+a*0.5);g.lineTo(x,y+a*0.5);g.lineTo(x+a*0.866,y);g.closePath();g.fill();
  }
  g.globalAlpha=1;
}""",
"particles": """
const NP=900, pr=[];
for(let k=0;k<NP;k++){const r1=R(),r2=R(),r3=R(),r4=R();pr.push({bx:(r1-.5)*CW*1.05,by:(r2-.5)*CH*0.85,ph:r3*6.283,sp:.5+r4,ph2:r4*6.283,ring:k/NP*6.283,sz:3+r3*6,c:k%3});}
const sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
function draw(t){
  g.clearRect(0,0,CW,CH);
  const u=t/D, s1=sm((u-0.32)/0.32), s2=Math.pow(Math.max(0,Math.min(1,(u-0.7)/0.28)),2), RR=Math.min(CW,CH)*0.26, cols=[CA,CB,CF];
  for(const p of pr){
    const fx=CW/2+p.bx+Math.cos(t*p.sp+p.ph)*70, fy=CH/2+p.by+Math.sin(t*p.sp*0.8+p.ph2)*70;
    const rx=CW/2+Math.cos(p.ring+t*0.7)*RR, ry=CH/2+Math.sin(p.ring+t*0.7)*RR;
    let x=fx+(rx-fx)*s1, y=fy+(ry-fy)*s1;
    x+=Math.cos(p.ring)*s2*CW*0.9; y+=Math.sin(p.ring)*s2*CH*0.55;
    g.globalAlpha=Math.max(0,1-s2)*Math.min(1,u*6);
    g.fillStyle=cols[p.c];g.beginPath();g.arc(x,y,p.sz*(1-0.35*s2),0,6.283);g.fill();
  }
  g.globalAlpha=1;
}""",
"blob": """
function draw(t){
  g.clearRect(0,0,CW,CH);
  const u=t/D, m=Math.sin(Math.PI*Math.min(1,u*1.05)), Rb=Math.min(CW,CH)*0.27, cx=CW/2, cy=CH/2;
  const path=(sc)=>{g.beginPath();for(let k=0;k<=120;k++){const th=k/120*6.283;
    const r=Rb*sc*(1+m*(0.24*Math.sin(2*th+t*1.2)+0.17*Math.sin(3*th-t*1.7)+0.1*Math.sin(5*th+t*2.3)));
    const x=cx+Math.cos(th)*r,y=cy+Math.sin(th)*r;k?g.lineTo(x,y):g.moveTo(x,y);}g.closePath();};
  g.save();g.globalAlpha=Math.min(1,u*5);
  for(const [sc,al] of [[0.62,0.28],[0.8,0.4]]){path(sc);g.strokeStyle=CB;g.globalAlpha=al*Math.min(1,u*5);g.lineWidth=5;g.stroke();}
  const gr=g.createLinearGradient(cx-Rb,cy-Rb,cx+Rb,cy+Rb);gr.addColorStop(0,CA);gr.addColorStop(1,CB);
  g.globalAlpha=Math.min(1,u*5);g.shadowColor=CA;g.shadowBlur=46;g.fillStyle=gr;path(1);g.fill();
  g.restore();
}""",
}


def _rgb(h: str) -> list[int]:
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


@component("signature_visual", formats=ALL, key=lambda at, end, p: [at + (end - at) * 0.3, at + (end - at) * 0.62, end - 0.4])
def signature_visual(v, uid, at, end, bg="dark", *, kind="cubes", caption=None, seed=3):
    """A visual drawn in code on a canvas: kind = cubes (a 3D field rippling from the centre while the view turns), particles (a flow that condenses into a ring, then bursts
    outward) or blob (a liquid shape that morphs and settles). Colours come from the palette (accent, accent2 and the text colour); caption = an optional line under it.
    Needs at least 3 s; 4 to 6 s shows the whole motion."""
    if kind not in DRAW:
        raise SystemExit(f"signature_visual: kind must be one of {', '.join(DRAW)}, not '{kind}'")
    if end - at < 2.5:
        raise SystemExit(f"signature_visual '{uid}' needs at least 2.5 s (the beat is {end - at:.1f} s)")
    t = v.t
    x0, y0, x1, y1 = v.safe()
    fg, pop = _fg(v, bg), _pop(v, bg)
    cap_room = 170 if caption else 0
    ch = int(min(y1 - y0 - cap_room, v.h * 0.64))
    cy = y0 + max(0, (y1 - y0 - cap_room - ch) // 2)
    D = round(end - at, 3)
    html = f'<canvas id="{uid}_cv" width="{v.w}" height="{ch}" style="position:absolute;left:0;top:{cy}px"></canvas>'
    js = f"// signature {uid} ({kind})\n"
    js += (f"(function(){{const cv=$('{uid}_cv'),g=cv.getContext('2d'),CW=cv.width,CH=cv.height,D={D},CA={json.dumps(_rgb(v.color(pop)) if kind == 'cubes' else v.color(pop))},"
           f"CB={json.dumps(_rgb(v.color('accent2')) if kind == 'cubes' else v.color('accent2'))},CF={json.dumps(v.color(fg))};\n"
           f"let s={int(seed)};const R=()=>(s=(s+0x6D2B79F5)|0,t=Math.imul(s^(s>>>15),1|s),t^=t+Math.imul(t^(t>>>7),61|t),((t^(t>>>14))>>>0)/4294967296);let t;\n"
           f"{DRAW[kind]}\n"
           f"const P={{p:0}};tl.to(P,{{p:1,duration:D,ease:'none',onUpdate:()=>draw(P.p*D)}},{round(at, 3)});draw(0);}})();\n")
    if caption:
        csz = v.fit(caption, 76, x1 - x0)
        cwid = v.text_w(caption, csz) + 6
        html += f'<div class="tl" style="left:{(v.w - cwid) // 2}px;top:{cy + ch + 40}px;width:{cwid}px">{v.wd(f"{uid}_cap", caption, csz, fg, False)}</div>'
        js += v.enter(f"#{uid}_cap", round(at + D * 0.45, 3), "blur")
        v.ev(at + D * 0.45, "pop", 1, label=caption, sound="click")
    if kind == "cubes":
        v.ev(at + 0.05, "transition", 2, sound="whoosh_m")
        v.ev(at + D * 0.5, "notify", 2, sound="chime")
    elif kind == "particles":
        v.ev(at, "riser", 2, t_end=at + D * 0.66, sound="riser")
        v.ev(at + D * 0.66, "slam", 3, sound="hit_l")
        v.ev(at + D * 0.7, "transition", 3, sound="whoosh_l")
    else:
        v.ev(at + 0.05, "transition", 1, sound="whoosh_s")
        v.ev(at + D * 0.5, "notify", 2, sound="chime")
    v.focus = (v.w // 2, cy + ch // 2)
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))
