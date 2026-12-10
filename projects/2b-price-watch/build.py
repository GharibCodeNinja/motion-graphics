"""2B Price Watch (competitor price + product-gap agent), 9:16, kinetic data style. Timed to the Egyptian Arabic voiceover."""
import json, random
from pathlib import Path
from icons import P

W, H = 1080, 1920
OR, OR2, INK, BG, GR, RED = "#EE6F26", "#F5A35C", "#F5F5F5", "#0A0A0A", "#34D399", "#E5484D"
JS, EVENTS, SCN = [], [], {}
def add(k, h): SCN.setdefault(k, []).append(h)
def js(s): JS.append(s)
def ev(t, kind, label, sound): EVENTS.append({"t": round(t, 3), "kind": kind, "label": label, "sound": sound})
def ic(name, size=40, color=OR, sw=1.8):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:{sw};stroke-linecap:round;stroke-linejoin:round;flex:none">{P[name]}</svg>'

# ------------------------------------------------------------------ timing from the voice lines
KEYS = ["hook", "customers", "many", "manual", "late", "notfault", "reveal", "tracks", "flags", "gaps", "recommends", "report", "decide", "cta", "end"]
VLEN = [4.39, 2.63, 3.26, 2.56, 3.01, 2.19, 5.63, 2.68, 2.23, 3.55, 3.71, 2.78, 2.36, 2.95, 2.63]
T, VO = {}, []
t = 0.0
for k, d in zip(KEYS, VLEN):
    a = t
    lead = 0.9 if k == "reveal" else (0.15 if k == "hook" else 0.1)
    v = a + lead
    b = v + d + (0.9 if k == "end" else 0.45)
    T[k] = (round(a, 2), round(b, 2)); VO.append(round(v, 2))
    t = b
DUR = round(t, 2)
def at(k, off): return round(T[k][0] + off, 2)
def vo(k): return VO[KEYS.index(k)]

CAP = {"hook": ("Monday, 9 AM.", "A competitor cut its price overnight."), "customers": ("Customers noticed first.", "Sales slowed down."),
       "many": ("Hundreds of products,", "dozens of competitor sites."), "manual": ("Checking prices by hand", "takes all day."),
       "late": ("By the time you know,", "the offer is over."), "notfault": ("Not your fault.", "The market moves too fast."),
       "reveal": ("Meet your new teammate:", "an AI agent that watches the market."), "tracks": ("It tracks competitor prices", "and offers, every day."),
       "flags": ("It flags what changed", "and where 2B stands."), "gaps": ("It spots products rivals sell", "that 2B doesn't have yet."),
       "recommends": ("And recommends new tech", "worth adding to 2B."), "report": ("One short report,", "every morning at 9."),
       "decide": ("You decide fast.", "You stay competitive."), "cta": ("See it on your own products", "with a Lyzr test drive.")}
for k, (l1, l2) in CAP.items():
    a, b = T[k]; v = vo(k); d = VLEN[KEYS.index(k)]
    t1 = max(v + 0.05, 0.001); t2 = round(v + d * 0.5, 2)
    add(k, f'<div class="cap" id="cap_{k}"><div class="c1">{l1}</div><div class="c2">{l2}</div></div>')
    js(f"tl.set('#cap_{k}',{{opacity:1}},{a});tl.fromTo('#cap_{k} .c1',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out',immediateRender:false}},{t1});"
       f"tl.fromTo('#cap_{k} .c2',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out',immediateRender:false}},{t2});"
       f"tl.to('#cap_{k}',{{opacity:0,duration:.25}},{b-0.25});")
    ev(t1, "text", l1, "whoosh_s"); ev(t2, "text", l2, "pop")
js("tl.set('#cap_hook .c1',{opacity:1,y:0,filter:'blur(0px)'},0);tl.set('#cap_hook .c2',{opacity:0},0);")

# ------------------------------------------------------------------ background: perspective grid (always on)
BGL = f'<div class="clip" id="sc_bg" data-start="0" data-duration="{DUR}" data-track-index="0" style="position:absolute;inset:0"><div id="gridw"><div id="grid"></div></div><div id="glow"></div><div class="vig"></div></div>'
js(f"tl.fromTo('#grid',{{backgroundPositionY:'0px'}},{{backgroundPositionY:'{int(DUR*80)}px',duration:{DUR},ease:'none'}},0);")
js(f"tl.to('#glow',{{opacity:.35,duration:.6}},{T['notfault'][0]});tl.to('#glow',{{opacity:1,scale:1.3,duration:.8}},{T['reveal'][0]+0.3});tl.to('#glow',{{scale:1,duration:.6}},{T['tracks'][0]});")
js(f"tl.to('#gridw',{{opacity:.25,duration:.6}},{T['cta'][0]});")

def enter(sel, t0, frm="{opacity:0,y:40}", to="{opacity:1,y:0,duration:.45,ease:'power3.out'}"):
    js(f"tl.fromTo('{sel}',{frm},{to[:-1]},immediateRender:false}},{t0});")
def leave(k, sel):
    js(f"tl.to('{sel}',{{opacity:0,duration:.25}},{T[k][1]-0.28});")

# 1 hook: ticker + price cut
tick = "".join((f'{m}<b>▼ {p}</b>' if i % 3 != 1 else f'{m}<em>▲ {p}</em>') for i, (m, p) in enumerate(
    [("Laptop X", "-8%"), ("Phone C", "+3%"), ("TV 55\"", "-12%"), ("Phone B", "-5%"), ("Watch S", "+2%"), ("Earbuds", "-15%")] * 3))
add("hook", f'<div class="tick" id="tick"><div id="tickin">{tick}</div></div>'
            f'<div id="hk"><div class="hk-l">Competitor · Phone A</div><div class="hk-o" id="hko">14,499</div><div class="hk-n" id="hkn">14,499</div><div class="pillr" id="hkp">▼ 8% overnight</div></div>')
js(f"tl.fromTo('#tickin',{{x:0}},{{x:-1400,duration:{T['hook'][1]},ease:'none'}},0);")
enter("#hk", 0.2)
for i in range(13):
    v = round(14499 - 1200 * (1 - (1 - i / 12) ** 2))
    js(f"tl.set('#hkn',{{textContent:'{v:,}'}},{1.2 + i*0.07:.2f});")
js("tl.set('#hkn',{textContent:'13,299'},2.1);tl.fromTo('#hko',{opacity:0,y:30},{opacity:1,y:0,duration:.3,immediateRender:false},2.1);"
   "tl.fromTo('#hkp',{opacity:0,scale:.4},{opacity:1,scale:1,duration:.35,ease:'back.out(2)',immediateRender:false},2.4);")
ev(2.1, "drop", "price cut", "buzz")
leave("hook", "#hk"); leave("hook", "#tick")
# 2 customers: 2B vs rival, sales line falls
k = "customers"; a = T[k][0]
add(k, f'<div id="vs"><div class="vsb"><i>2B</i><b>14,499</b></div><div class="vsx">vs</div><div class="vsb hot"><i>Rival</i><b>13,299</b></div></div>'
       f'<svg id="chart" width="860" height="360" viewBox="0 0 860 360"><text x="0" y="30" font-family="Space Grotesk" font-weight="700" font-size="30" fill="#aaa">2B sales · Phone A · this week</text>'
       f'<path id="ln" d="M20,110 L160,120 L300,105 L440,170 L580,230 L720,300 L840,330" fill="none" stroke="{RED}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1200" stroke-dashoffset="1200"/></svg>')
enter("#vs", a + 0.05)
js(f"tl.fromTo('#vs .hot',{{scale:1}},{{scale:1.08,duration:.25,yoyo:true,repeat:1,immediateRender:false}},{a+0.6});")
enter("#chart", a + 0.5)
js(f"tl.to('#ln',{{strokeDashoffset:0,duration:1.4,ease:'power1.in'}},{a+0.7});")
ev(a + 1.2, "drop", "sales down", "whoosh_m")
leave(k, "#vs"); leave(k, "#chart")
# 3 many: tag storm
k = "many"; a = T[k][0]; random.seed(3)
tags = "".join(f'<div class="tag" id="tg{i}" style="left:{random.randint(-40,760)}px;top:{random.randint(220,1150)}px;transform:rotate({random.randint(-18,18)}deg);font-size:{random.choice([34,40,48])}px">EGP {random.randint(3,60)},{random.randint(100,999)}</div>' for i in range(26))
add(k, f'<div id="storm">{tags}</div>')
for i in range(26):
    js(f"tl.fromTo('#tg{i}',{{opacity:0,scale:2.2}},{{opacity:1,scale:1,duration:.25,ease:'power3.out',immediateRender:false}},{a+0.1+i*0.09:.2f});")
for i in range(0, 26, 5): ev(a + 0.1 + i * 0.09, "pop", "tag", "tick")
js(f"tl.to('#storm',{{scale:1.06,duration:{T[k][1]-a},ease:'none'}},{a});")
leave(k, "#storm")
# 4 manual: browser tabs + clock 9 to 5
k = "manual"; a = T[k][0]
tabs = "".join(f'<div class="btab" id="bt{i}" style="top:{80+i*60}px;left:{60+i*36}px"><span class="dots3"><i></i><i></i><i></i></span>rival-store-{i+1}.com</div>' for i in range(7))
add(k, f'<div id="tabs">{tabs}</div><div id="clock"><svg width="300" height="300" viewBox="0 0 300 300"><circle cx="150" cy="150" r="130" fill="#111" stroke="{OR}" stroke-width="8"/>'
       + "".join(f'<line x1="150" y1="30" x2="150" y2="48" stroke="#666" stroke-width="6" transform="rotate({h*30} 150 150)"/>' for h in range(12))
       + f'<line id="hh" x1="150" y1="150" x2="150" y2="85" stroke="{INK}" stroke-width="10" stroke-linecap="round" transform="rotate(270 150 150)"/><line id="mh" x1="150" y1="150" x2="150" y2="50" stroke="{OR}" stroke-width="6" stroke-linecap="round"/><circle cx="150" cy="150" r="10" fill="{OR}"/></svg><div id="ctime">9:00</div></div>')
for i in range(7):
    js(f"tl.fromTo('#bt{i}',{{opacity:0,x:-80}},{{opacity:1,x:0,duration:.2,immediateRender:false}},{a+0.1+i*0.16:.2f});")
enter("#clock", a + 0.2)
js(f"tl.fromTo('#mh',{{rotation:0,svgOrigin:'150 150'}},{{rotation:2880,svgOrigin:'150 150',duration:2.0,ease:'power1.inOut',immediateRender:false}},{a+0.3});"
   f"tl.fromTo('#hh',{{rotation:0,svgOrigin:'150 150'}},{{rotation:240,svgOrigin:'150 150',duration:2.0,ease:'power1.inOut',immediateRender:false}},{a+0.3});")
for i, s in enumerate(["10:00", "11:00", "12:00", "1:00", "2:00", "3:00", "4:00", "5:00"]):
    js(f"tl.set('#ctime',{{textContent:'{s}'}},{a+0.5+i*0.24:.2f});")
leave(k, "#tabs"); leave(k, "#clock")
# 5 late: offer ended stamp
k = "late"; a = T[k][0]
add(k, f'<div id="offer"><div class="of-t">Rival offer · Phone A</div><div class="of-p">EGP 13,299</div><div class="of-e" id="ofe">Ends today</div><div class="stamp" id="stamp">OFFER ENDED</div></div>')
enter("#offer", a + 0.05)
js(f"tl.fromTo('#stamp',{{opacity:0,scale:2.6,rotation:-24}},{{opacity:1,scale:1,rotation:-12,duration:.3,ease:'power4.in',immediateRender:false}},{vo(k)+1.6});"
   f"tl.to('#offer .of-p',{{color:'#555',duration:.2}},{vo(k)+1.85});tl.fromTo('#offer',{{x:-8}},{{x:8,duration:.05,yoyo:true,repeat:5,immediateRender:false}},{vo(k)+1.9});")
ev(vo(k) + 1.85, "error", "offer ended", "thud")
leave(k, "#offer")
# 6 not your fault: kinetic words
k = "notfault"; a = T[k][0]
add(k, '<div id="kw"><div id="kw1">The market</div><div id="kw2">moves</div><div id="kw3">fast.</div></div>')
for i, o in enumerate([0.1, 0.55, 1.0]):
    js(f"tl.fromTo('#kw{i+1}',{{opacity:0,x:{-200 if i%2==0 else 200},filter:'blur(12px)'}},{{opacity:1,x:0,filter:'blur(0px)',duration:.4,ease:'power3.out',immediateRender:false}},{vo(k)+o:.2f});")
js(f"tl.to('#kw3',{{x:60,duration:.8,ease:'power1.in'}},{vo(k)+1.5});")
leave(k, "#kw")
# 7 reveal: streak, radar, title
k = "reveal"; a = T[k][0]
dots = [(380, 300, OR), (620, 240, OR2), (700, 470, RED), (300, 520, OR2), (520, 650, GR), (760, 330, OR), (240, 380, OR), (640, 720, OR2)]
rad = (f'<svg id="radar" width="900" height="900" viewBox="0 0 1000 1000"><defs><radialGradient id="sw" cx="0" cy="0" r="1"><stop offset="0" stop-color="{OR}" stop-opacity=".55"/><stop offset="1" stop-color="{OR}" stop-opacity="0"/></radialGradient></defs>'
       + "".join(f'<circle cx="500" cy="500" r="{r}" fill="none" stroke="{OR}" stroke-opacity=".35" stroke-width="3"/>' for r in (120, 240, 360, 470))
       + f'<line x1="30" y1="500" x2="970" y2="500" stroke="{OR}" stroke-opacity=".25" stroke-width="2"/><line x1="500" y1="30" x2="500" y2="970" stroke="{OR}" stroke-opacity=".25" stroke-width="2"/>'
       + f'<g id="sweep"><path d="M500,500 L970,500 A470,470 0 0 0 832,168 Z" fill="url(#sw)"/><line x1="500" y1="500" x2="970" y2="500" stroke="{OR2}" stroke-width="6"/></g>'
       + "".join(f'<circle class="rdot" id="rd{i}" cx="{x}" cy="{y}" r="13" fill="{c}"/>' for i, (x, y, c) in enumerate(dots))
       + f'<circle cx="500" cy="500" r="72" fill="{BG}" stroke="{OR}" stroke-width="4"/><image href="assets/images/2b-logo-hd.png" x="448" y="475" width="104" height="50"/></svg>')
RADAR = f'<div class="clip" id="sc_radar" data-start="{T["reveal"][0]}" data-duration="{round(T["flags"][0]-T["reveal"][0],2)}" data-track-index="2" style="position:absolute;inset:0"><div id="radw">{rad}</div></div>'
add(k, '<div class="streak" id="st1"></div><div class="streak s2" id="st2"></div>'
       f'<div id="rev"><div class="rv-t">2B Price Watch</div><div class="rv-s">built by PIS on <img src="assets/images/lyzr-official-white.png"/></div></div>')
js(f"tl.fromTo('#st1',{{x:-1400,opacity:1}},{{x:1400,duration:.8,ease:'power2.inOut',immediateRender:false}},{a+0.05});tl.fromTo('#st2',{{x:1400,opacity:1}},{{x:-1400,duration:.9,ease:'power2.inOut',immediateRender:false}},{a+0.25});")
ev(a + 0.05, "reveal", "light streak", "riser")
js(f"tl.fromTo('#radw',{{opacity:0,scale:.4,rotation:-40}},{{opacity:1,scale:1,rotation:0,duration:.8,ease:'power3.out',immediateRender:false}},{a+0.7});")
js(f"tl.fromTo('#sweep',{{rotation:0,svgOrigin:'500 500'}},{{rotation:-{int((T['flags'][0]-a)*140)},svgOrigin:'500 500',duration:{round(T['flags'][0]-a-0.7,2)},ease:'none',immediateRender:false}},{a+0.7});")
for i in range(len(dots)):
    js(f"tl.fromTo('#rd{i}',{{opacity:0,scale:0,transformOrigin:'50% 50%'}},{{opacity:1,scale:1,duration:.25,ease:'back.out(3)',immediateRender:false}},{a+1.2+i*0.25:.2f});")
enter("#rev", vo(k) + 0.3, "{opacity:0,scale:.7,filter:'blur(16px)'}", "{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'power3.out'}")
ev(vo(k) + 0.3, "reveal", "reveal title", "impact")
leave(k, "#rev")
# 8 tracks: labels pop near radar dots
k = "tracks"; a = T[k][0]
labs = [(150, 330, "Rival A · Phone A", "13,299 ▼"), (560, 280, "Rival B · TV 55\"", "18,750 ▼"), (520, 760, "Rival C · Laptop X", "31,900 ▲"), (110, 640, "Rival A · Earbuds", "2,199 ▼")]
add(k, "".join(f'<div class="lab" id="lb{i}" style="left:{x}px;top:{y}px"><i>{n}</i><b>{p}</b></div>' for i, (x, y, n, p) in enumerate(labs)))
for i in range(4):
    js(f"tl.fromTo('#lb{i}',{{opacity:0,scale:.5,y:20}},{{opacity:1,scale:1,y:0,duration:.3,ease:'back.out(2)',immediateRender:false}},{a+0.2+i*0.45:.2f});")
    ev(a + 0.2 + i * 0.45, "pop", labs[i][2], "pop")
leave(k, ".lab")
js(f"tl.to('#radw',{{opacity:0,scale:.8,duration:.3}},{T['tracks'][1]-0.3});")
# 9 flags: comparison rows
k = "flags"; a = T[k][0]
rows = [("Phone A", "14,499", "13,299", "▼ 8%", RED), ("TV 55\"", "21,000", "18,750", "▼ 11%", RED), ("Laptop X", "31,500", "31,900", "▲ 1%", GR)]
rh = "".join(f'<div class="crow" id="cr{i}"><span class="cn">{n}</span><span><i>2B</i>{b}</span><span><i>Lowest rival</i>{r}</span><span class="cc" style="color:{c}">{ch}</span></div>' for i, (n, b, r, ch, c) in enumerate(rows))
add(k, f'<div class="card" id="flg"><div class="cardh">{ic("compare",36)}<span>What changed</span></div>{rh}<div class="badge" id="fb">2B is 9% higher on Phone A</div></div>')
enter("#flg", a + 0.05, "{opacity:0,y:60,rotationX:20}", "{opacity:1,y:0,rotationX:0,duration:.5,ease:'power3.out'}")
for i in range(3):
    js(f"tl.fromTo('#cr{i}',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.3,immediateRender:false}},{a+0.4+i*0.3:.2f});")
    ev(a + 0.4 + i * 0.3, "tick", rows[i][0], "tick")
js(f"tl.fromTo('#fb',{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.3,ease:'back.out(2)',immediateRender:false}},{a+1.5});")
leave(k, "#flg")
# 10 gaps: category tiles, missing ones light green
k = "gaps"; a = T[k][0]
cats = [("Phones", 1), ("Laptops", 1), ("TVs", 1), ("Smart rings", 0), ("Foldable phones", 0), ("Robot vacuums", 0)]
th = "".join(f'<div class="cat {"have" if h else "miss"}" id="ct{i}"><b>{n}</b><i>{"At 2B" if h else "Rivals only"}</i></div>' for i, (n, h) in enumerate(cats))
add(k, f'<div id="cats"><div class="cats-h">Rivals sell · 2B doesn\'t yet</div><div class="cgrid">{th}</div></div>')
enter("#cats", a + 0.05)
for i in range(6):
    js(f"tl.fromTo('#ct{i}',{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.25,immediateRender:false}},{a+0.2+i*0.12:.2f});")
for j, i in enumerate([3, 4, 5]):
    js(f"tl.fromTo('#ct{i}',{{borderColor:'#333',backgroundColor:'rgba(255,255,255,.03)'}},{{borderColor:'{GR}',backgroundColor:'rgba(52,211,153,.16)',duration:.3,immediateRender:false}},{vo(k)+1.4+j*0.35:.2f});")
    ev(vo(k) + 1.4 + j * 0.35, "pop", cats[i][0], "pop")
leave(k, "#cats")
# 11 recommends
k = "recommends"; a = T[k][0]
recs = [("Smart rings", "Sold by 3 rivals · fast-growing"), ("Foldable phones", "Sold by 4 rivals · high margin"), ("Robot vacuums", "Sold by 2 rivals · new in Egypt")]
rh = "".join(f'<div class="rec" id="rc{i}"><span class="rup">{ic("spark",34,"#0A0A0A",2.2)}</span><div><b>{n}</b><i>{r}</i></div></div>' for i, (n, r) in enumerate(recs))
add(k, f'<div class="card" id="recs"><div class="cardh">{ic("target",36,GR)}<span>Recommended to add</span></div>{rh}</div>')
enter("#recs", a + 0.05, "{opacity:0,y:60,rotationX:20}", "{opacity:1,y:0,rotationX:0,duration:.5,ease:'power3.out'}")
for i in range(3):
    js(f"tl.fromTo('#rc{i}',{{opacity:0,x:50}},{{opacity:1,x:0,duration:.3,ease:'power3.out',immediateRender:false}},{vo(k)+0.5+i*0.5:.2f});")
    ev(vo(k) + 0.5 + i * 0.5, "tick", recs[i][0], "tick")
leave(k, "#recs")
# 12 report
k = "report"; a = T[k][0]
rrows = [("Phone A", "13,299", "14,499", "▼ 8%", RED), ("Laptop X", "31,900", "31,500", "▲ 1%", GR), ("TV 55\"", "18,750", "21,000", "▼ 11%", RED), ("Earbuds", "2,199", "2,350", "▼ 6%", OR2)]
rr = "".join(f'<div class="rrow" id="rr{i}"><span style="flex:1.4;font-family:Space Grotesk;font-weight:700">{n}</span><span style="flex:1">{r}</span><span style="flex:1;color:#aaa">{b}</span><span style="flex:.8;color:{c};font-family:Space Grotesk;font-weight:700">{ch}</span></div>' for i, (n, r, b, ch, c) in enumerate(rrows))
add(k, f'<div class="card rep" id="rep"><div class="reph"><span>Morning price report</span><span style="color:{OR}">9:00 AM</span></div>'
       f'<div class="rhead"><span style="flex:1.4">Product</span><span style="flex:1">Lowest rival</span><span style="flex:1">2B</span><span style="flex:.8">Change</span></div>{rr}'
       f'<div class="act" id="act1"><b style="color:{OR}">2 actions today:</b> review Phone A price, match TV 55" offer.</div>'
       f'<div class="act g" id="act2"><b style="color:{GR}">New to consider:</b> smart rings, foldable phones.</div></div>')
enter("#rep", a + 0.05, "{opacity:0,y:80,rotationX:25}", "{opacity:1,y:0,rotationX:8,duration:.55,ease:'power3.out'}")
for i in range(4):
    js(f"tl.fromTo('#rr{i}',{{opacity:0}},{{opacity:1,duration:.2,immediateRender:false}},{a+0.4+i*0.18:.2f});")
js(f"tl.fromTo('#act1',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.3,immediateRender:false}},{a+1.3});tl.fromTo('#act2',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.3,immediateRender:false}},{a+1.7});")
ev(a + 0.05, "panel", "report", "whoosh_m")
leave(k, "#rep")
# 13 decide: price updated, sales up
k = "decide"; a = T[k][0]
add(k, f'<div id="dec"><div class="dc-l">2B · Phone A</div><div class="dc-o">14,499</div><div class="dc-n" id="dcn">13,199</div><div class="pillg" id="dcp">{ic("tick",36,"#0A0A0A",2.8)} Price updated</div></div>'
       f'<svg id="chart2" width="860" height="300" viewBox="0 0 860 300"><path id="ln2" d="M20,250 L160,240 L300,230 L440,170 L580,120 L720,70 L840,40" fill="none" stroke="{GR}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1200" stroke-dashoffset="1200"/></svg>')
enter("#dec", a + 0.05)
js(f"tl.fromTo('#dcn',{{opacity:0,y:40,scale:1.4}},{{opacity:1,y:0,scale:1,duration:.4,ease:'back.out(2)',immediateRender:false}},{a+0.4});tl.fromTo('#dcp',{{opacity:0,scale:.5}},{{opacity:1,scale:1,duration:.3,ease:'back.out(2)',immediateRender:false}},{a+0.8});")
enter("#chart2", a + 0.9)
js(f"tl.to('#ln2',{{strokeDashoffset:0,duration:1.2,ease:'power1.out'}},{a+1.0});")
ev(a + 0.8, "success", "price updated", "chime")
leave(k, "#dec"); leave(k, "#chart2")
# 14 cta, 15 end
k = "cta"; a = T[k][0]
add(k, f'<div id="cta"><div class="pill" id="pill">Book a Lyzr test drive</div><div class="url">pis-it.com</div></div>')
js(f"tl.fromTo('#cta',{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:.5,ease:'back.out(1.6)',immediateRender:false}},{a+0.1});tl.to('#pill',{{scale:1.06,duration:.45,yoyo:true,repeat:3,ease:'sine.inOut'}},{a+0.8});")
ev(a + 0.1, "cta", "Book a test drive", "notify")
leave(k, "#cta")
k = "end"; a = T[k][0]
add(k, f'<div id="endc"><img src="assets/images/2b-logo-hd.png" class="e2b"/><div class="ex">× PIS</div><div class="ep">powered by</div><img src="assets/images/lyzr-official-white.png" class="el"/></div>')
js(f"tl.fromTo('#endc .e2b',{{opacity:0,scale:.6,filter:'blur(12px)'}},{{opacity:1,scale:1,filter:'blur(0px)',duration:.6,ease:'power3.out',immediateRender:false}},{a+0.1});"
   f"tl.fromTo('#endc .ex',{{opacity:0,y:20}},{{opacity:1,y:0,duration:.4,immediateRender:false}},{a+0.9});tl.fromTo(['#endc .ep','#endc .el'],{{opacity:0,y:20}},{{opacity:1,y:0,duration:.4,stagger:.1,immediateRender:false}},{a+1.6});")
ev(a + 0.1, "end", "2B logo", "impact")

SG = "font-family:'Space Grotesk';font-weight:700"
CSS = f"""
@font-face{{font-family:'Space Grotesk';src:url(assets/fonts/space-grotesk-latin-600-normal.woff2);font-weight:600}}
@font-face{{font-family:'Space Grotesk';src:url(assets/fonts/space-grotesk-latin-700-normal.woff2);font-weight:700}}
@font-face{{font-family:'Inter';src:url(assets/fonts/Inter-Medium.otf);font-weight:500}}
@font-face{{font-family:'Inter';src:url(assets/fonts/Inter-SemiBold.otf);font-weight:600}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{BG}}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{BG};font-family:'Inter',sans-serif;color:{INK};perspective:1400px}}
#gridw{{position:absolute;left:-400px;right:-400px;top:900px;height:1400px;transform:perspective(900px) rotateX(62deg);transform-origin:50% 0}}
#grid{{position:absolute;inset:0;background-image:linear-gradient({OR}33 2px,transparent 2px),linear-gradient(90deg,{OR}33 2px,transparent 2px);background-size:120px 120px}}
#glow{{position:absolute;left:0;right:0;top:700px;height:500px;background:radial-gradient(500px 240px at 50% 50%,{OR}44,transparent)}}
.vig{{position:absolute;inset:0;background:radial-gradient(1200px 1500px at 50% 40%,transparent 55%,#000 100%)}}
.cap{{position:absolute;left:50px;right:50px;top:1400px;text-align:center;opacity:0}}
.c1{{{SG};font-size:56px;line-height:1.1}}.c2{{{SG};font-size:54px;line-height:1.15;color:{OR};margin-top:10px}}
.tick{{position:absolute;left:0;right:0;top:180px;height:70px;background:#111;border-top:2px solid {OR}55;border-bottom:2px solid {OR}55;white-space:nowrap;{SG};font-size:34px;line-height:66px;color:#bbb;overflow:hidden}}
#tickin{{display:inline-block;padding-left:20px}}.tick b{{color:{RED};margin:0 30px 0 8px}}.tick em{{font-style:normal;color:{GR};margin:0 30px 0 8px}}
#hk{{position:absolute;left:0;right:0;top:420px;text-align:center;{SG};opacity:0}}
.hk-l{{font-size:44px;color:#aaa}}.hk-o{{font-size:150px;color:#666;text-decoration:line-through;text-decoration-color:{RED};text-decoration-thickness:12px;margin-top:10px;opacity:0;height:170px}}
.hk-n{{font-size:210px;color:{OR};line-height:1;text-shadow:0 0 60px {OR}88}}
.pillr{{display:inline-block;margin-top:30px;padding:14px 34px;border-radius:999px;background:{RED};font-size:44px;opacity:0}}
#vs{{position:absolute;left:90px;right:90px;top:260px;display:flex;align-items:center;gap:24px;opacity:0}}
.vsb{{flex:1;padding:30px;border-radius:30px;background:#141414;border:2px solid #333;text-align:center}}.vsb i{{display:block;font-style:normal;font-size:36px;color:#aaa}}.vsb b{{display:block;{SG};font-size:84px}}
.vsb.hot{{border-color:{RED};box-shadow:0 0 40px {RED}55}}.vsb.hot b{{color:{RED}}}.vsx{{{SG};font-size:44px;color:#777}}
#chart{{position:absolute;left:110px;top:640px;opacity:0}}#chart2{{position:absolute;left:110px;top:880px;opacity:0}}
.tag{{position:absolute;background:#F4F1EA;color:#111;border-radius:18px;padding:20px 30px 20px 50px;{SG};box-shadow:0 20px 40px rgba(0,0,0,.6);opacity:0}}
.tag:before{{content:"";position:absolute;left:18px;top:50%;width:16px;height:16px;margin-top:-8px;border-radius:50%;background:{BG}}}
#storm{{position:absolute;inset:0;transform-origin:50% 40%}}
.btab{{position:absolute;width:620px;padding:22px 28px;border-radius:18px 18px 0 0;background:#1a1a1a;border:2px solid #333;font-size:32px;color:#ccc;display:flex;gap:20px;align-items:center;box-shadow:0 -10px 30px rgba(0,0,0,.5);opacity:0}}
.dots3{{display:flex;gap:8px}}.dots3 i{{width:14px;height:14px;border-radius:50%;background:#444}}.dots3 i:first-child{{background:{RED}}}
#clock{{position:absolute;left:640px;top:520px;text-align:center;opacity:0}}#ctime{{{SG};font-size:60px;color:{OR};margin-top:10px}}
#offer{{position:absolute;left:150px;right:150px;top:380px;padding:50px;border-radius:36px;background:#F4F1EA;color:#111;text-align:center;opacity:0}}
.of-t{{font-size:38px;color:#666}}.of-p{{{SG};font-size:120px;margin:16px 0}}.of-e{{display:inline-block;padding:10px 28px;border-radius:999px;background:{OR};{SG};font-size:36px}}
.stamp{{position:absolute;left:40px;right:40px;top:150px;padding:20px 0;border:10px solid {RED};border-radius:20px;color:{RED};{SG};font-size:86px;background:rgba(244,241,234,.85);opacity:0}}
#kw{{position:absolute;left:80px;right:80px;top:360px;{SG};line-height:1.05}}
#kw1{{font-size:120px;opacity:0}}#kw2{{font-size:200px;color:{OR};opacity:0}}#kw3{{font-size:200px;opacity:0;text-align:right}}
.streak{{position:absolute;left:0;right:0;margin:0 auto;top:700px;width:900px;height:8px;border-radius:8px;background:linear-gradient(90deg,transparent,#FFD0A8,{OR},transparent);box-shadow:0 0 40px {OR};opacity:0}}
.streak.s2{{top:780px;height:4px;width:700px}}
#radw{{position:absolute;left:90px;top:230px;width:900px;height:900px;opacity:0}}
#rev{{position:absolute;left:0;right:0;top:1170px;text-align:center;opacity:0}}
.rv-t{{{SG};font-size:84px;text-shadow:0 0 30px {OR}}}.rv-s{{font-size:32px;color:#bbb;margin-top:10px}}.rv-s img{{height:36px;vertical-align:middle;margin-left:8px}}
.lab{{position:absolute;padding:14px 22px;border-radius:16px;background:rgba(10,10,10,.92);border:2px solid {OR};opacity:0}}.lab i{{display:block;font-style:normal;font-size:24px;color:#bbb}}.lab b{{{SG};font-size:36px;color:{OR2}}}
.card{{position:absolute;left:70px;right:70px;top:240px;padding:40px;border-radius:36px;background:#121212;border:2px solid {OR};box-shadow:0 0 80px {OR}33;opacity:0}}
.cardh{{display:flex;gap:16px;align-items:center;{SG};font-size:42px;padding-bottom:24px;border-bottom:1.5px solid #222}}
.crow{{display:flex;align-items:center;gap:10px;padding:26px 0;border-bottom:1.5px solid #222;font-size:34px}}.crow span{{flex:1}}.crow .cn{{{SG};flex:1.2}}.crow i{{display:block;font-style:normal;font-size:22px;color:#888}}.cc{{{SG};text-align:right}}
.badge{{margin-top:30px;padding:20px 26px;border-radius:20px;background:{RED}22;border:2px solid {RED};{SG};font-size:34px;color:#FFB4B6;opacity:0}}
#cats{{position:absolute;left:70px;right:70px;top:250px;opacity:0}}.cats-h{{{SG};font-size:46px;text-align:center;margin-bottom:34px}}
.cgrid{{display:grid;grid-template-columns:1fr 1fr;gap:22px}}
.cat{{padding:34px 28px;border-radius:26px;border:3px solid #333;background:rgba(255,255,255,.03);opacity:0}}.cat b{{display:block;{SG};font-size:40px}}.cat i{{font-style:normal;font-size:26px;color:#999}}
.cat.have b{{color:#888}}.cat.miss i{{color:{GR}}}
.rec{{display:flex;gap:22px;align-items:center;padding:28px 0;border-bottom:1.5px solid #222;opacity:0}}.rec b{{display:block;{SG};font-size:42px}}.rec i{{font-style:normal;font-size:28px;color:#aaa}}
.rup{{width:72px;height:72px;border-radius:50%;background:{GR};display:flex;align-items:center;justify-content:center;flex:none}}
#recs{{border-color:{GR};box-shadow:0 0 80px {GR}33}}
.rep{{top:200px}}.reph{{display:flex;justify-content:space-between;{SG};font-size:42px}}
.rhead{{display:flex;font-size:24px;color:#888;margin-top:30px}}.rrow{{display:flex;align-items:center;padding:24px 0;border-top:1.5px solid #222;font-size:32px;opacity:0}}
.act{{margin-top:22px;padding:22px 26px;border-radius:20px;background:{OR}22;border:2px solid {OR};font-size:30px;opacity:0}}.act b{{{SG}}}.act.g{{background:{GR}22;border-color:{GR}}}
#dec{{position:absolute;left:0;right:0;top:300px;text-align:center;opacity:0;{SG}}}
.dc-l{{font-size:44px;color:#aaa}}.dc-o{{font-size:110px;color:#666;text-decoration:line-through;text-decoration-color:#666;text-decoration-thickness:8px}}
.dc-n{{font-size:200px;color:{OR};line-height:1;text-shadow:0 0 60px {OR}88;opacity:0}}
.pillg{{display:inline-flex;gap:12px;align-items:center;margin-top:26px;padding:14px 34px;border-radius:999px;background:{GR};color:#0A0A0A;font-size:42px;opacity:0}}
#cta{{position:absolute;left:0;right:0;top:620px;text-align:center;opacity:0}}
.pill{{display:inline-block;padding:40px 64px;border-radius:999px;background:{OR};color:#0A0A0A;{SG};font-size:54px;box-shadow:0 0 70px rgba(238,111,38,.55)}}
.url{{margin-top:40px;font-family:'Space Grotesk';font-weight:600;font-size:48px}}
#endc{{position:absolute;left:0;right:0;top:600px;text-align:center}}
.e2b{{width:520px;opacity:0}}.ex{{{SG};font-size:64px;margin-top:30px;opacity:0}}
.ep{{font-size:32px;color:#aaa;margin-top:60px;opacity:0}}.el{{height:72px;margin-top:14px;opacity:0}}
"""
html = f"""<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<title>2B Price Watch</title>
<script src="assets/vendor/gsap.min.js"></script>
<style>{CSS}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
{BGL}
{RADAR}
{chr(10).join(f'<div class="clip sc" id="sc_{k}" data-start="{T[k][0]}" data-duration="{round(T[k][1]-T[k][0],3)}" data-track-index="1" style="position:absolute;inset:0">' + ''.join(SCN.get(k, [])) + '</div>' for k in KEYS)}
</div>
<script>
const tl = gsap.timeline({{paused:true}});
{chr(10).join(JS)}
tl.set({{}},{{}},{DUR});
window.__timelines = window.__timelines || {{}};
window.__timelines['main'] = tl;
tl.seek(0);
</script>
</body></html>"""
Path("index.html").write_text(html)
Path("timeline.json").write_text(json.dumps({"duration": DUR, "vo": VO, "events": sorted(EVENTS, key=lambda e: e["t"])}, indent=1, ensure_ascii=False))
print(f"[build] {DUR}s; vo={VO}")
print({k: T[k] for k in KEYS})
