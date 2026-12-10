"""2B Store Advisor, side-scrolling aisle version, 9:16. Timed to the Egyptian Arabic voiceover. Run: python build.py"""
import json
from pathlib import Path
from icons import P

W, H = 1080, 1920
OR, OR2, INK, BG, GR, RED = "#EE6F26", "#F5A35C", "#F5F5F5", "#0A0A0A", "#34D399", "#E5484D"
DUR = 46.0
JS, EVENTS, SCN = [], [], {}
def add(k, h): SCN.setdefault(k, []).append(h)
def js(s): JS.append(s)
def ev(t, kind, label, sound): EVENTS.append({"t": round(t, 3), "kind": kind, "label": label, "sound": sound})
def ic(name, size=40, color=OR, sw=1.8):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:{sw};stroke-linecap:round;stroke-linejoin:round;flex:none">{P[name]}</svg>'

# ------------------------------------------------------------------ side-view world
FLOOR = 1180
def guy(gid, x, shirt="#1a1a1a", h=1.0, rim=OR, face=1, cls="", bag=False):
    o = [f'<g id="{gid}" class="{cls}" transform="translate({x},{FLOOR})"><g transform="scale({face*h},{h})">',
         '<ellipse cx="0" cy="0" rx="70" ry="10" fill="#000" opacity=".5"/>',
         '<rect x="-22" y="-190" width="20" height="190" rx="9" fill="#111"/><rect x="4" y="-190" width="20" height="190" rx="9" fill="#141414"/>',
         f'<path d="M-46,-180 Q-52,-360 0,-372 Q52,-362 48,-180 Z" fill="{shirt}"/>',
         f'<path d="M44,-190 Q50,-350 4,-370" stroke="{rim}" stroke-width="5" fill="none" opacity=".8"/>',
         f'<g id="{gid}_head"><rect x="-12" y="-400" width="24" height="34" fill="#1c1c1c"/><circle cx="4" cy="-432" r="42" fill="#1c1c1c"/>',
         f'<path d="M30,-460 A42,42 0 0 1 44,-420" stroke="{rim}" stroke-width="5" fill="none" opacity=".9"/></g>']
    if bag:
        o.append(f'<g id="{gid}_bag" opacity="0"><path d="M40,-200 q18,-34 36,0" stroke="{OR2}" stroke-width="6" fill="none"/><rect x="30" y="-200" width="70" height="86" rx="8" fill="{OR}"/>'
                 '<text x="65" y="-146" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="32" fill="#0A0A0A">2B</text></g>')
    o.append("</g></g>")
    return "".join(o)

def shelf(x, w):
    o = f'<rect x="{x}" y="380" width="{w}" height="620" fill="#141414" stroke="#222" stroke-width="3"/>'
    for i, y in enumerate([470, 640, 810]):
        o += f'<rect x="{x}" y="{y+120}" width="{w}" height="10" fill="#2a2a2a"/>'
        for k in range(w // 110):
            px = x + 20 + k * 110
            if i == 0: o += f'<rect x="{px}" y="{y+30}" width="86" height="90" rx="6" fill="{["#1e3b4a","#3b2a52","#c2603a"][(k+x//620)%3]}" stroke="#000" stroke-width="4"/>'
            elif i == 1: o += f'<rect x="{px+22}" y="{y+40}" width="40" height="80" rx="8" fill="#0f0f0f" stroke="{OR if (k+x//620)%4==0 else "#444"}" stroke-width="3"/>'
            else: o += f'<rect x="{px+8}" y="{y+20}" width="70" height="100" rx="6" fill="#1b1b1b" stroke="#333" stroke-width="3"/><circle cx="{px+43}" cy="{y+75}" r="22" fill="none" stroke="#444" stroke-width="3"/>'
    return o

def world():
    WW = 4900
    o = [f'<svg viewBox="0 0 {WW} 1920" width="{WW}" height="1920" xmlns="http://www.w3.org/2000/svg">',
         f'<defs><linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1a1a"/><stop offset="1" stop-color="{BG}"/></linearGradient>'
         f'<radialGradient id="spot" cx="50%" cy="0%" r="80%"><stop offset="0" stop-color="#FFB070" stop-opacity=".35"/><stop offset="1" stop-color="#EE6F26" stop-opacity="0"/></radialGradient></defs>',
         f'<rect width="3600" height="{FLOOR}" fill="#101010"/><rect x="3600" width="{WW-3600}" height="{FLOOR}" fill="#0e0e0e"/>',
         f'<rect y="{FLOOR}" width="{WW}" height="740" fill="url(#fl)"/>',
         f'<rect y="{FLOOR-4}" width="{WW}" height="4" fill="{OR}" opacity=".5"/>',
         f'<rect y="300" width="3600" height="6" fill="{OR}" opacity=".35"/>']
    o.append('<g id="lights">')
    for x in range(100, 3500, 620): o.append(shelf(x, 520))
    for x in range(400, 3600, 900): o.append(f'<ellipse cx="{x}" cy="300" rx="380" ry="900" fill="url(#spot)"/><rect x="{x-60}" y="290" width="120" height="14" rx="7" fill="#FFE3C7"/>')
    o.append('</g>')
    o.append('<g transform="translate(1250,120)"><rect width="560" height="150" rx="14" fill="#0d0d0d" stroke="#EE6F26" stroke-width="4"/><image href="assets/images/2b-logo-hd.png" x="150" y="10" width="270" height="129"/></g>')
    o.append('<g transform="translate(2050,140)"><rect width="300" height="110" rx="12" fill="#0d0d0d" stroke="#EE6F26" stroke-opacity=".6" stroke-width="3"/><text x="150" y="72" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="48" fill="#EE6F26">7:00 PM</text></g>')
    # store/office divider
    o.append(f'<rect x="3600" y="0" width="90" height="{FLOOR}" fill="#1b1b1b"/><rect x="3600" y="0" width="6" height="{FLOOR}" fill="{OR}" opacity=".5"/>')
    # office (x 3700..4900)
    o.append('<g transform="translate(3700,0)">'
             '<rect x="60" y="420" width="420" height="300" rx="8" fill="#1c2a33" stroke="#000" stroke-width="6"/><rect x="600" y="420" width="420" height="300" rx="8" fill="#2a1f33" stroke="#000" stroke-width="6"/>'
             '<text x="540" y="230" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="44" fill="#444">2B HEAD OFFICE</text>'
             + "".join(f'<rect x="{x}" y="960" width="300" height="20" fill="#2a2a2a"/><rect x="{x+20}" y="980" width="14" height="200" fill="#222"/><rect x="{x+266}" y="980" width="14" height="200" fill="#222"/><rect x="{x+90}" y="860" width="120" height="90" rx="6" fill="#111" stroke="{OR}" stroke-width="3"/>' for x in (80, 700))
             + '</g>')
    o.append(guy("off1", 3930, "#3a3a3a", .95))
    o.append(guy("off2", 4550, "#2f3a44", .95, face=-1))
    # store people (back to front)
    for i, (x, sh, h, f) in enumerate([(1060, "#2b2b2b", .92, 1), (1130, "#333", 1.0, -1), (1900, "#2e2e2e", .97, 1), (1990, "#303030", 1.02, -1), (2050, "#2a2a2a", .94, 1),
                                       (2700, "#2c2c2c", .98, -1), (3100, "#313131", .95, 1)]):
        o.append(guy(f"cr{i}", x, sh, h, face=f, cls="crowd"))
    o.append(guy("cust", 1250, "#4a5866", 1.0, face=1, bag=True))
    o.append('<rect x="1380" y="900" width="420" height="280" rx="10" fill="#262626"/><rect x="1380" y="900" width="420" height="16" fill="#EE6F26"/>')
    o.append(guy("emp", 1500, OR, 1.0, rim="#FFE3C7", face=-1))
    o.append(f'<rect id="tabglow" x="1430" y="760" width="70" height="46" rx="6" fill="#FFB070" opacity="0" style="filter:drop-shadow(0 0 18px #EE6F26)"/>')
    o.append("</svg>")
    return "".join(o)

# camera: c = world x at the left edge of the screen; zoom around (540,900)
def cam(t, c, z=1.0, d=1.0, ease="sine.inOut"):
    js(f"tl.to('#cam',{{x:{-c},duration:{d},ease:'{ease}'}},{t});tl.to('#zoom',{{scale:{z},duration:{d},ease:'{ease}'}},{t});")
def look(t, f, d=0.5):
    js(f"tl.to('#cam',{{filter:'{f}',duration:{d},ease:'power2.inOut'}},{t});")
BLUR, CLEAR, DARK = "blur(10px) brightness(0.42)", "blur(0px) brightness(1)", "blur(0px) brightness(0.55)"

T = {"packed": (0, 3.6), "questions": (3.6, 6.0), "catalog": (6.0, 9.4), "calls": (9.4, 11.8), "walks": (11.8, 15.0), "tired": (15.0, 17.6),
     "reveal": (17.6, 23.6), "ask": (23.6, 27.2), "offers": (27.2, 30.9), "offices": (30.9, 36.6), "happy": (36.6, 39.1), "cta": (39.1, 42.3), "end": (42.3, DUR)}
CAP = {"packed": ("Saturday, 7 PM", "and the store is packed."), "questions": ("One customer,", "four questions."),
       "catalog": ("Hundreds of products.", "New models every month."), "calls": ("He calls a colleague.", "No answer."),
       "walks": ("The customer waits…", "then walks away."), "tired": ("Not your fault.", "That's a lot to remember."),
       "reveal": ("Meet your new teammate:", "an AI assistant for your team."), "ask": ("Ask anything,", "get the top 3 in seconds."),
       "offers": ("Offers, installments, warranty,", "all from 2B's own catalog."), "offices": ("Not only in the store:", "HR, finance and sales teams too."),
       "happy": ("Happy customer.", "Sale closed."), "cta": ("Try it with your team", "with a Lyzr test drive.")}
C2 = {"packed": 1.7, "questions": 1.0, "catalog": 1.6, "calls": 1.2, "walks": 1.6, "tired": 1.0, "reveal": 2.6, "ask": 1.4, "offers": 1.5, "offices": 1.6, "happy": 1.0, "cta": 1.2}
for k, (l1, l2) in CAP.items():
    a, b = T[k]
    add(k, f'<div class="cap" id="cap_{k}"><div class="c1">{l1}</div><div class="c2">{l2}</div></div>')
    js(f"tl.set('#cap_{k}',{{opacity:1}},{a});tl.fromTo('#cap_{k} .c1',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out',immediateRender:false}},{max(a+0.15,0.001)});"
       f"tl.fromTo('#cap_{k} .c2',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out',immediateRender:false}},{a+C2[k]});"
       f"tl.to('#cap_{k}',{{opacity:0,duration:.25}},{b-0.25});")
    ev(a + 0.15, "text", l1, "whoosh_s"); ev(a + C2[k], "text", l2, "pop")
js("tl.set('#cap_packed .c1',{opacity:1,y:0,filter:'blur(0px)'},0);tl.set('#cap_packed .c2',{opacity:0},0);")

WORLD = f'<div class="clip" id="sc_world" data-start="0" data-duration="{DUR}" data-track-index="0" style="position:absolute;inset:0"><div id="zoom"><div id="cam">{world()}</div></div><div class="vig"></div></div>'
# ---- camera path
js("tl.set('#cam',{x:-640},0);tl.set('#zoom',{scale:1},0);")
cam(0, 1000, 1.0, 3.5)
js("tl.to('.crowd',{x:'+=10',duration:.8,yoyo:true,repeat:9,ease:'sine.inOut',stagger:.15},0.3);")
cam(3.6, 820, 1.35, 0.8, "power2.inOut")                       # questions: closer on the customer
cam(6.0, 2600, 1.0, 3.3, "power1.inOut")                       # catalog: fast pan along the shelves
cam(9.4, 960, 1.6, 0.6, "power3.out")                          # calls: on the employee
cam(11.8, 1000, 1.0, 0.6, "power2.inOut")                      # walks: wide
js("tl.to('#cust',{x:'-=1300',duration:1.4,ease:'power1.in'},13.5);")
ev(13.5, "walk", "customer leaves", "whoosh_m")
cam(15.0, 960, 1.55, 2.4)                                      # tired: push in
look(15.0, DARK, 0.8)
js("tl.to('#emp_head',{rotation:-14,transformOrigin:'50% 100%',duration:.8,ease:'sine.inOut'},15.4);")
js("tl.to('#emp_head',{rotation:0,duration:.4},17.7);tl.to('#tabglow',{opacity:1,duration:.4},17.8);")
cam(17.6, 960, 1.2, 1.0, "power2.inOut")
look(17.6, CLEAR, 0.4)
look(18.7, BLUR, 0.5)
# offices: pan from store into the office
look(30.8, CLEAR, 0.4)
cam(30.9, 3700, 1.0, 1.0, "power2.inOut")
# happy: cut back to the counter
js("tl.set('#cam',{x:-1000},36.6);tl.set('#zoom',{scale:1.15},36.6);tl.set('#cust',{x:1250},36.6);tl.set('#cust_bag',{opacity:1},36.6);tl.set('#tabglow',{opacity:0},36.6);")
cam(36.6, 1000, 1.28, 2.5)
js("tl.to('#zoom',{opacity:.3,duration:.6},39.1);tl.to('#zoom',{opacity:0,duration:.5},42.0);")

# ---- light streak reveal
add('reveal', '<div class="streak" id="st1"></div><div class="streak s2" id="st2"></div>')
js("tl.fromTo('#st1',{x:-1400,opacity:1},{x:1400,duration:.9,ease:'power2.inOut'},17.7);tl.fromTo('#st2',{x:1400,opacity:1},{x:-1400,duration:1.0,ease:'power2.inOut'},17.95);")
ev(17.7, "reveal", "light streak", "riser")
add('reveal', f'<div id="rev"><div class="rv-t">2B Store<br>Advisor</div><div class="rv-s">built by PIS on</div><img src="assets/images/lyzr-official-white.png" class="rv-l"/></div>')
js("tl.fromTo('#rev',{opacity:0,scale:.7,filter:'blur(16px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'power3.out'},18.9);tl.to('#rev',{opacity:0,y:-40,duration:.35},23.25);")
ev(18.9, "reveal", "reveal title", "impact")

# ---- overlays
def bub(i, x, y, t, w=430):
    return f'<div class="bub" id="q{i}" style="left:{x}px;top:{y}px;width:{w}px">{t}</div>'
add('questions', bub(0, 70, 300, "Which phone has the best camera?") + bub(1, 560, 470, "Can I pay in installments?", 420) + bub(2, 90, 640, "What's the warranty?", 380) + bub(3, 600, 770, "Any offers today?", 380))
for i in range(4):
    js(f"tl.fromTo('#q{i}',{{opacity:0,scale:.4,y:30}},{{opacity:1,scale:1,y:0,duration:.35,ease:'back.out(2)'}},{3.85+i*0.42});tl.to('#q{i}',{{opacity:0,duration:.2}},5.75);")
    ev(3.85 + i * 0.42, "pop", f"q{i}", "pop")
add('catalog', f'<div id="big"><div class="bn" id="pc">0</div><div class="bl">products</div><div class="newc" id="newc">+86 new models this month</div></div>')
for i in range(21):
    v = round(1248 * (1 - (1 - i / 20) ** 2))
    js(f"tl.set('#pc',{{textContent:'{v:,}'}},{6.2 + i*0.1:.2f});")
js("tl.fromTo('#big',{opacity:0,y:40},{opacity:1,y:0,duration:.4,ease:'power3.out'},6.15);tl.fromTo('#newc',{opacity:0,scale:.6},{opacity:1,scale:1,duration:.35,ease:'back.out(2)'},7.8);tl.to('#big',{opacity:0,duration:.25},9.1);")
ev(7.8, "pop", "+86 new", "pop")
add('calls', f'<div class="callc" id="callc"><div class="av">A</div><div><div class="cn">Ahmed · Mobiles</div><div class="cs" id="cs1">Calling…</div><div class="cs na" id="cs2">No answer</div></div><div class="btnr" id="hang">{ic("x",38,"#fff",2.6)}</div></div>')
js("tl.fromTo('#callc',{opacity:0,y:-30},{opacity:1,y:0,duration:.35,ease:'power3.out'},9.6);tl.fromTo('#cs1',{opacity:.3},{opacity:1,duration:.25,yoyo:true,repeat:3},9.8);"
   "tl.set('#cs1',{opacity:0},10.8);tl.fromTo('#cs2',{opacity:0},{opacity:1,duration:.2,immediateRender:false},10.8);tl.fromTo('#hang',{scale:1},{scale:1.2,duration:.15,yoyo:true,repeat:1,immediateRender:false},10.8);tl.to('#callc',{opacity:0,duration:.25},11.5);")
ev(10.8, "error", "No answer", "buzz")
add('walks', f'<div class="waitc" id="waitc">{ic("clock",36,OR,2)}<span id="waitt">0:00</span></div>')
js("tl.fromTo('#waitc',{opacity:0,scale:.6},{opacity:1,scale:1,duration:.3,ease:'back.out(2)'},12.0);tl.to('#waitc',{opacity:0,duration:.2},13.4);")
for i in range(15):
    v = round(252 * i / 14)
    js(f"tl.set('#waitt',{{textContent:'{v//60}:{v%60:02d}'}},{12.0 + i*0.1:.2f});")

# phone frame (ask + offers)
res = [("1", "Model A", "50 MP camera", "EGP 14,499"), ("2", "Model B", "64 MP camera", "EGP 13,999"), ("3", "Model C", "48 MP camera", "EGP 12,750")]
rr = "".join(f'<div class="res" id="rs{i}"><span class="rk">{n}</span><div class="rt"><b>{m}</b><i>{c}</i></div><span class="pr">{p}</span></div>' for i, (n, m, c, p) in enumerate(res))
def phone(k, inner):
    a, b = T[k]
    add(k, f'<div class="phone" id="ph_{k}"><div class="phh"><span class="dot"></span>2B Store Advisor</div>{inner}<div class="phf">built by PIS on <img src="assets/images/lyzr-official-white.png"/></div></div>')
    js(f"tl.fromTo('#ph_{k}',{{opacity:0,y:120,rotationX:18}},{{opacity:1,y:0,rotationX:0,duration:.55,ease:'power3.out'}},{a+0.05});tl.to('#ph_{k}',{{opacity:0,y:-60,duration:.3,ease:'power2.in'}},{b-0.3});")
    ev(a + 0.05, "panel", f"{k}-phone", "whoosh_m")
phone("ask", f'<div class="ub" id="ub">Best phone under EGP 15,000 with a great camera?</div><div class="typing" id="typ"><i></i><i></i><i></i></div><div class="rlist">{rr}</div>'
             f'<div class="secs" id="secs">{ic("clock",28,OR2,2)}<span>2 seconds</span></div>')
js("tl.fromTo('#ub',{opacity:0,x:60},{opacity:1,x:0,duration:.35,ease:'power3.out'},23.9);tl.fromTo('#typ',{opacity:0},{opacity:1,duration:.15},24.4);"
   "tl.fromTo('#typ i',{y:0},{y:-10,duration:.18,stagger:.1,yoyo:true,repeat:1},24.45);tl.to('#typ',{opacity:0,duration:.1},25.0);")
for i in range(3):
    js(f"tl.fromTo('#rs{i}',{{opacity:0,x:-50}},{{opacity:1,x:0,duration:.3,ease:'power3.out'}},{25.1+i*0.35});")
    ev(25.1 + i * 0.35, "tick", f"result {i+1}", "tick")
js("tl.fromTo('#secs',{opacity:0,scale:.6},{opacity:1,scale:1,duration:.3,ease:'back.out(2)'},26.2);")
fields = [("Offer", "10% off this week"), ("Installments", "12 months"), ("Warranty", "2 years"), ("In stock", "6 units nearby")]
fh = "".join(f'<div class="sf" id="sf{i}"><i>{k}</i><b>{v}</b><span class="ok">{ic("tick",30,GR,2.6)}</span></div>' for i, (k, v) in enumerate(fields))
phone("offers", f'<div class="pt">Model A · EGP 14,499</div><div class="sfs">{fh}</div><div class="src" id="src">{ic("doc",28,OR2,2)}Source: 2B catalog</div>')
for i, t in enumerate([27.5, 28.3, 28.9, 29.5]):
    js(f"tl.fromTo('#sf{i}',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.35,ease:'power2.out'}},{t});tl.fromTo('#sf{i} .ok',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:.25,ease:'back.out(2)'}},{t+0.25});")
    ev(t + 0.25, "tick", fields[i][0], "tick")
js("tl.fromTo('#src',{opacity:0,y:20},{opacity:1,y:0,duration:.35},29.9);")
# offices overlays
chips = [("user", "HR", 120, 300), ("chart", "Finance", 400, 230), ("target", "Sales", 740, 300)]
add('offices', "".join(f'<div class="och" id="oc{i}" style="left:{x}px;top:{y}px">{ic(n,40)}<span>{t}</span></div>' for i, (n, t, x, y) in enumerate(chips))
    + f'<div class="bub" id="ub2" style="left:240px;top:740px;width:600px">How many leave days do I have left?</div>'
    + f'<div class="ab" id="ab2">{ic("spark",32)}<span>You have 9 days left this year.</span></div>')
js("tl.fromTo('#ub2',{opacity:0,scale:.5,y:30},{opacity:1,scale:1,y:0,duration:.35,ease:'back.out(2)'},31.6);tl.fromTo('#ab2',{opacity:0,y:30},{opacity:1,y:0,duration:.35,ease:'power3.out'},32.3);")
for i, t in enumerate([33.0, 33.9, 34.8]):
    js(f"tl.fromTo('#oc{i}',{{opacity:0,scale:.4,y:20}},{{opacity:1,scale:1,y:0,duration:.35,ease:'back.out(2)'}},{t});"
       f"tl.fromTo('#oc{i}',{{backgroundColor:'rgba(238,111,38,.6)'}},{{backgroundColor:'rgba(238,111,38,.18)',duration:.8,immediateRender:false}},{t+0.3});")
    ev(t, "pop", chips[i][1], "pop")
js("tl.to(['#oc0','#oc1','#oc2','#ub2','#ab2'],{opacity:0,duration:.25},36.3);")
add('happy', f'<div class="toast" id="toast">{ic("tick",40,GR,2.6)}<span>Sale closed</span></div>')
js("tl.fromTo('#toast',{opacity:0,y:-30,scale:.8},{opacity:1,y:0,scale:1,duration:.4,ease:'back.out(2)'},37.4);tl.to('#toast',{opacity:0,duration:.25},38.8);")
ev(37.4, "success", "Sale closed", "chime")
add('cta', f'<div id="cta"><div class="pill" id="pill">Book a Lyzr test drive</div><div class="url">pis-it.com</div></div>')
js("tl.fromTo('#cta',{opacity:0,scale:.8},{opacity:1,scale:1,duration:.5,ease:'back.out(1.6)'},39.3);tl.to('#pill',{scale:1.06,duration:.45,yoyo:true,repeat:3,ease:'sine.inOut'},40.0);tl.to('#cta',{opacity:0,duration:.3},42.0);")
ev(39.3, "cta", "Book a test drive", "notify")
add('end', f'<div id="endc"><img src="assets/images/2b-logo-hd.png" class="e2b"/><div class="ex">× PIS</div><div class="ep">powered by</div><img src="assets/images/lyzr-official-white.png" class="el"/></div>')
js("tl.fromTo('#endc .e2b',{opacity:0,scale:.6,filter:'blur(12px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.6,ease:'power3.out'},42.4);"
   "tl.fromTo('#endc .ex',{opacity:0,y:20},{opacity:1,y:0,duration:.4},43.3);tl.fromTo(['#endc .ep','#endc .el'],{opacity:0,y:20},{opacity:1,y:0,duration:.4,stagger:.1},44.2);")
ev(42.4, "end", "2B logo", "impact")

CSS = f"""
@font-face{{font-family:'Space Grotesk';src:url(assets/fonts/space-grotesk-latin-600-normal.woff2);font-weight:600}}
@font-face{{font-family:'Space Grotesk';src:url(assets/fonts/space-grotesk-latin-700-normal.woff2);font-weight:700}}
@font-face{{font-family:'Inter';src:url(assets/fonts/Inter-Medium.otf);font-weight:500}}
@font-face{{font-family:'Inter';src:url(assets/fonts/Inter-SemiBold.otf);font-weight:600}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{BG}}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{BG};font-family:'Inter',sans-serif;color:{INK};perspective:1400px}}
#zoom{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;transform-origin:540px 900px}}
#cam{{position:absolute;left:0;top:0}}
.vig{{position:absolute;inset:0;background:radial-gradient(1200px 1500px at 50% 40%,transparent 50%,#000 100%),linear-gradient(#000 0 90px,transparent 90px calc(100% - 90px),#000 calc(100% - 90px))}}
.cap{{position:absolute;left:50px;right:50px;top:1400px;text-align:center;opacity:0}}
.c1{{font-family:'Space Grotesk';font-weight:700;font-size:56px;line-height:1.1;color:{INK}}}
.c2{{font-family:'Space Grotesk';font-weight:700;font-size:54px;line-height:1.15;color:{OR};margin-top:10px}}
.bub{{position:absolute;padding:22px 28px;background:#F4F1EA;color:#111;border-radius:28px 28px 28px 6px;font-family:'Space Grotesk';font-weight:700;font-size:34px;line-height:1.2;border-left:8px solid {OR};box-shadow:0 14px 30px rgba(0,0,0,.5);opacity:0}}
#big{{position:absolute;left:0;right:0;top:330px;text-align:center;opacity:0}}
.bn{{font-family:'Space Grotesk';font-weight:700;font-size:230px;line-height:1;color:{OR};text-shadow:0 0 60px rgba(238,111,38,.5),0 6px 30px #000}}
.bl{{font-family:'Space Grotesk';font-weight:700;font-size:64px;text-shadow:0 4px 20px #000}}
.newc{{display:inline-block;margin-top:34px;padding:16px 34px;border-radius:999px;background:rgba(10,10,10,.85);border:3px solid {OR};font-family:'Space Grotesk';font-weight:700;font-size:38px;color:{OR2}}}
.callc{{position:absolute;left:170px;right:170px;top:230px;display:flex;align-items:center;gap:24px;padding:26px 30px;border-radius:30px;background:rgba(15,15,15,.92);border:2px solid rgba(238,111,38,.6);box-shadow:0 20px 50px rgba(0,0,0,.6);opacity:0}}
.callc>div:nth-child(2){{flex:1;position:relative}}
.av{{width:100px;height:100px;border-radius:50%;background:{OR};color:#0A0A0A;font-family:'Space Grotesk';font-weight:700;font-size:56px;line-height:100px;text-align:center}}
.cn{{font-family:'Space Grotesk';font-weight:700;font-size:38px}}.cs{{font-size:30px;color:#bbb;margin-top:6px}}.cs.na{{position:absolute;top:46px;color:#FFB4B6;font-weight:600;opacity:0}}
.btnr{{width:84px;height:84px;border-radius:50%;background:{RED};display:flex;align-items:center;justify-content:center}}
.waitc{{position:absolute;left:150px;top:560px;display:flex;gap:14px;align-items:center;padding:14px 28px;border-radius:999px;background:rgba(10,10,10,.9);border:3px solid {OR};font-family:'Space Grotesk';font-weight:700;font-size:44px;color:{OR};opacity:0}}
.streak{{position:absolute;left:0;right:0;margin:0 auto;top:760px;width:900px;height:8px;border-radius:8px;background:linear-gradient(90deg,transparent,#FFD0A8,{OR},transparent);box-shadow:0 0 40px {OR};opacity:0}}
.streak.s2{{top:840px;height:4px;width:700px}}
#rev{{position:absolute;left:0;right:0;top:470px;text-align:center;opacity:0}}
.rv-t{{font-family:'Space Grotesk';font-weight:700;font-size:110px;line-height:1.05;text-shadow:0 0 40px rgba(238,111,38,.7)}}
.rv-s{{font-size:36px;color:#ddd;margin-top:40px}}.rv-l{{display:block;margin:20px auto 0;height:76px}}
.phone{{position:absolute;left:190px;top:200px;width:700px;height:1080px;border-radius:60px;background:#0f0f0f;border:3px solid {OR};box-shadow:0 0 90px rgba(238,111,38,.35);padding:40px;opacity:0}}
.phh{{display:flex;align-items:center;gap:16px;font-family:'Space Grotesk';font-weight:700;font-size:36px;border-bottom:1.5px solid #222;padding-bottom:24px}}
.dot{{width:50px;height:50px;border-radius:50%;background:{OR}}}
.phf{{position:absolute;bottom:36px;left:40px;right:40px;text-align:center;font-size:26px;color:#888}}.phf img{{height:30px;vertical-align:middle;margin-left:8px}}
.ub{{margin:36px 0 0 110px;padding:22px 26px;background:{OR};color:#0A0A0A;border-radius:26px 26px 6px 26px;font-family:'Space Grotesk';font-weight:700;font-size:32px;line-height:1.2}}
.typing{{position:absolute;left:50px;top:330px;display:flex;gap:10px;opacity:0}}.typing i{{width:16px;height:16px;border-radius:50%;background:{OR2}}}
.rlist{{margin-top:26px;display:flex;flex-direction:column;gap:20px}}
.res{{display:flex;align-items:center;gap:20px;padding:20px;border-radius:20px;background:#1a1a1a;border:1.5px solid #2a2a2a}}
.rk{{width:58px;height:58px;border-radius:50%;background:{OR};color:#0A0A0A;text-align:center;line-height:58px;font-family:'Space Grotesk';font-weight:700;font-size:30px}}
.rt{{flex:1;display:flex;flex-direction:column}}.rt b{{font-family:'Space Grotesk';font-size:34px}}.rt i{{font-style:normal;font-size:24px;color:#aaa}}
.pr{{font-family:'Space Grotesk';font-weight:700;font-size:30px;color:{OR2}}}
.secs{{display:inline-flex;margin-top:30px;gap:10px;align-items:center;padding:10px 22px;border-radius:999px;border:2px solid {OR2};font-family:'Space Grotesk';font-weight:700;font-size:28px;color:{OR2};opacity:0}}
.pt{{font-family:'Space Grotesk';font-weight:700;font-size:40px;margin-top:34px;color:{OR2}}}
.sfs{{margin-top:12px}}
.sf{{display:flex;align-items:center;gap:16px;padding:28px 0;border-bottom:1.5px solid #222}}
.sf i{{font-style:normal;width:210px;font-size:28px;color:#aaa}}.sf b{{flex:1;font-size:34px;font-weight:600}}.sf .ok{{display:flex}}
.src{{display:inline-flex;margin-top:34px;gap:12px;align-items:center;padding:12px 22px;border-radius:14px;background:rgba(238,111,38,.15);color:{OR2};font-family:'Space Grotesk';font-weight:700;font-size:28px;opacity:0}}
.och{{position:absolute;display:flex;gap:12px;align-items:center;padding:16px 30px;border-radius:999px;border:3px solid {OR};background:rgba(238,111,38,.18);font-family:'Space Grotesk';font-weight:700;font-size:40px;opacity:0}}
.ab{{position:absolute;left:180px;right:120px;top:900px;display:flex;gap:16px;align-items:center;padding:22px 28px;border-radius:26px 26px 26px 6px;background:rgba(15,15,15,.92);border:2px solid {OR};font-size:32px;font-weight:600;opacity:0}}
.toast{{position:absolute;left:0;right:0;margin:0 auto;top:250px;width:420px;display:flex;gap:16px;align-items:center;justify-content:center;padding:22px 0;border-radius:999px;background:rgba(10,10,10,.85);border:2px solid {GR};font-family:'Space Grotesk';font-weight:700;font-size:40px;opacity:0}}
#cta{{position:absolute;left:0;right:0;top:620px;text-align:center;opacity:0}}
.pill{{display:inline-block;padding:40px 64px;border-radius:999px;background:{OR};color:#0A0A0A;font-family:'Space Grotesk';font-weight:700;font-size:54px;box-shadow:0 0 70px rgba(238,111,38,.55)}}
.url{{margin-top:40px;font-family:'Space Grotesk';font-weight:600;font-size:48px}}
#endc{{position:absolute;left:0;right:0;top:600px;text-align:center}}
.e2b{{width:520px;opacity:0}}.ex{{font-family:'Space Grotesk';font-weight:700;font-size:64px;margin-top:30px;opacity:0}}
.ep{{font-size:32px;color:#aaa;margin-top:60px;opacity:0}}.el{{height:72px;margin-top:14px;opacity:0}}
"""
html = f"""<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<title>2B Store Advisor</title>
<script src="assets/vendor/gsap.min.js"></script>
<style>{CSS}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
{WORLD}
{chr(10).join(f'<div class="clip sc" id="sc_{k}" data-start="{T[k][0]}" data-duration="{round(T[k][1]-T[k][0],3)}" data-track-index="1" style="position:absolute;inset:0">' + ''.join(SCN.get(k, [])) + '</div>' for k in T)}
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
Path("timeline.json").write_text(json.dumps({"duration": DUR, "events": sorted(EVENTS, key=lambda e: e["t"])}, indent=1, ensure_ascii=False))
print(f"[build] {sum(map(len,SCN.values()))} layers, {len(JS)} calls, {len(EVENTS)} events, {DUR}s")
