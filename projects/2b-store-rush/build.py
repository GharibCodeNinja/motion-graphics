"""2B Store Advisor ("Saturday Rush"), 9:16. Hand-built HyperFrames composition, timed to the Egyptian Arabic voiceover.
Run: python build.py  -> index.html, timeline.json"""
import json
from pathlib import Path
from icons import P

W, H = 1080, 1920
OR, OR2, INK, BG, GR, RED = "#EE6F26", "#F5A35C", "#F5F5F5", "#0A0A0A", "#34D399", "#E5484D"
DUR = 46.0
JS, EVENTS = [], []
SCN = {}
def add(k, h): SCN.setdefault(k, []).append(h)
def js(s): JS.append(s)
def ev(t, kind, label, sound): EVENTS.append({"t": round(t, 3), "kind": kind, "label": label, "sound": sound})
def ic(name, size=40, color=OR, sw=1.8):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:{sw};stroke-linecap:round;stroke-linejoin:round;flex:none">{P[name]}</svg>'

# device mini icons (catalog tiles)
DEV = {
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M11 18.5h2"/>',
    "tv": '<rect x="2.5" y="4" width="19" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/>',
    "laptop": '<rect x="4.5" y="5" width="15" height="10" rx="1"/><path d="M2.5 18.5h19"/>',
    "head": '<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/>',
    "watch": '<rect x="7" y="7" width="10" height="10" rx="2.5"/><path d="M9 7l1-4h4l1 4M9 17l1 4h4l1-4"/>',
    "wash": '<rect x="4" y="2.5" width="16" height="19" rx="2"/><circle cx="12" cy="13" r="4.5"/><path d="M7 6h3"/>',
}
def dv(name, size=64, color=INK):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round">{DEV[name]}</svg>'

# ------------------------------------------------------------------ isometric store (SVG)
S, CX, CY = 46, 500, 360
def iso(x, y, z=0):
    return (CX + (x - y) * 0.866 * S, CY + (x + y) * 0.5 * S - z * S)
def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in (iso(*p) for p in pts))}" fill="{fill}" {extra}/>'
def box(x0, y0, z0, dx, dy, dz, top, left, right, extra="", cls=""):
    x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
    g = f'<g class="{cls}" {extra}>'
    g += poly([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], left)
    g += poly([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], right)
    g += poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top)
    return g + "</g>"

def person(pid, x, y, shirt, skin="#D9A07C", hair="#1d1d1d", extra="", tablet=False, bag=False):
    fx, fy = iso(x, y, 0)
    hy = fy - 182
    o = [f'<g id="{pid}" {extra}>',
         f'<ellipse cx="{fx:.0f}" cy="{fy:.0f}" rx="36" ry="12" fill="#000" opacity=".35"/>',
         f'<rect x="{fx-20:.0f}" y="{fy-80:.0f}" width="16" height="78" rx="6" fill="#1b1b1b"/><rect x="{fx+4:.0f}" y="{fy-80:.0f}" width="16" height="78" rx="6" fill="#1b1b1b"/>',
         f'<path d="M{fx-40:.0f},{fy-72:.0f} Q{fx-46:.0f},{fy-150:.0f} {fx:.0f},{fy-156:.0f} Q{fx+46:.0f},{fy-150:.0f} {fx+40:.0f},{fy-72:.0f} Z" fill="{shirt}"/>',
         f'<g class="head" id="{pid}_head"><rect x="{fx-8:.0f}" y="{hy+18:.0f}" width="16" height="22" fill="#C98E6B"/>',
         f'<circle cx="{fx:.0f}" cy="{hy:.0f}" r="25" fill="{skin}"/>',
         f'<path d="M{fx-26:.0f},{hy-3:.0f} Q{fx-25:.0f},{hy-32:.0f} {fx:.0f},{hy-30:.0f} Q{fx+27:.0f},{hy-32:.0f} {fx+26:.0f},{hy-5:.0f} Q{fx+10:.0f},{hy-18:.0f} {fx-26:.0f},{hy-3:.0f} Z" fill="{hair}"/>',
         f'<g id="{pid}_eo"><path d="M{fx-13:.0f},{hy+4:.0f} h8 M{fx+5:.0f},{hy+4:.0f} h8" stroke="#3a2a20" stroke-width="3" stroke-linecap="round"/><path d="M{fx-7:.0f},{hy+15:.0f} q7,-4 14,0" stroke="#3a2a20" stroke-width="2.5" fill="none"/></g>',
         f'<g id="{pid}_eh" opacity="0"><path d="M{fx-14:.0f},{hy+5:.0f} q4,-6 9,0 M{fx+5:.0f},{hy+5:.0f} q4,-6 9,0" stroke="#3a2a20" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M{fx-8:.0f},{hy+12:.0f} q8,8 16,0" stroke="#3a2a20" stroke-width="2.5" fill="none"/></g></g>']
    if tablet:
        o.append(f'<g id="{pid}_tab"><rect x="{fx-26:.0f}" y="{fy-124:.0f}" width="52" height="36" rx="5" fill="#111" stroke="#555" stroke-width="2"/>'
                 f'<rect id="tabscr" x="{fx-21:.0f}" y="{fy-119:.0f}" width="42" height="26" rx="3" fill="#2a2a2a"/></g>')
    if bag:
        o.append(f'<g id="{pid}_bag" opacity="0"><path d="M{fx+34:.0f},{fy-92:.0f} q12,-22 24,0" stroke="{OR2}" stroke-width="4" fill="none"/>'
                 f'<rect x="{fx+28:.0f}" y="{fy-92:.0f}" width="42" height="50" rx="5" fill="{OR}"/>'
                 f'<text x="{fx+49:.0f}" y="{fy-60:.0f}" text-anchor="middle" font-family="Space Grotesk" font-weight="700" font-size="20" fill="#0A0A0A">2B</text></g>')
    o.append("</g>")
    return "".join(o)

def room_svg():
    o = ['<svg viewBox="0 0 1000 1000" width="1000" height="1000" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">',
         '<defs><radialGradient id="lampg" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#FFB070" stop-opacity=".7"/><stop offset=".45" stop-color="#EE6F26" stop-opacity=".2"/><stop offset="1" stop-color="#EE6F26" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="tv1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3b2a52"/><stop offset=".55" stop-color="#c2603a"/><stop offset="1" stop-color="#f0a35c"/></linearGradient>'
         '<linearGradient id="tv2" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#173040"/><stop offset="1" stop-color="#2f7d8c"/></linearGradient></defs>']
    o.append(poly([(0, 0, 0), (10, 0, 0), (10, 0, 7), (0, 0, 7)], "#181818"))
    o.append(poly([(0, 0, 0), (0, 10, 0), (0, 10, 7), (0, 0, 7)], "#1F1F1F"))
    o.append(poly([(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0)], "#121212"))
    for k in range(1, 10):
        a, b = iso(k, 0), iso(k, 10); c, d = iso(0, k), iso(10, k)
        o.append(f'<line x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}" stroke="#EE6F26" stroke-opacity=".06"/>')
        o.append(f'<line x1="{c[0]:.0f}" y1="{c[1]:.0f}" x2="{d[0]:.0f}" y2="{d[1]:.0f}" stroke="#EE6F26" stroke-opacity=".06"/>')
    for pts in ([(0, 0, 7), (10, 0, 7)], [(0, 0, 7), (0, 10, 7)], [(0, 0, 0), (0, 0, 7)]):
        a, b = iso(*pts[0]), iso(*pts[1])
        o.append(f'<line x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}" stroke="#EE6F26" stroke-opacity=".35" stroke-width="2"/>')
    # TV wall (back wall y=0)
    for x0, g in ((0.8, "tv1"), (3.2, "tv2"), (5.6, "tv1")):
        o.append(poly([(x0, 0, 2.7), (x0 + 2.0, 0, 2.7), (x0 + 2.0, 0, 4.0), (x0, 0, 4.0)], f"url(#{g})", 'stroke="#0b0b0b" stroke-width="5" class="tvs"'))
    o.append(box(0.6, 0.05, 2.25, 7.4, 0.6, 0.12, "#2b2b2b", "#222", "#262626"))  # TV ledge
    # 2B sign (back wall)
    o.append(poly([(1.6, 0, 4.6), (6.4, 0, 4.6), (6.4, 0, 6.5), (1.6, 0, 6.5)], "#0d0d0d", 'stroke="#EE6F26" stroke-opacity=".7" stroke-width="3"'))
    s0 = iso(1.95, 0, 6.3)
    o.append(f'<g transform="translate({s0[0]:.1f},{s0[1]:.1f}) skewY(30)"><image href="assets/images/2b-logo-hd.png" x="0" y="0" width="176" height="84"/></g>')
    # clock (back wall, right)
    o.append(poly([(7.3, 0, 4.9), (9.5, 0, 4.9), (9.5, 0, 6.1), (7.3, 0, 6.1)], "#0d0d0d", 'stroke="#EE6F26" stroke-opacity=".6" stroke-width="2"'))
    c = iso(8.4, 0, 5.5)
    o.append(f'<g transform="translate({c[0]:.0f},{c[1]:.0f}) skewY(30)"><text x="0" y="9" text-anchor="middle" font-family="Space Grotesk" font-weight="600" font-size="28" fill="#EE6F26">7:00 PM</text></g>')
    # phone shelves (left wall x=0)
    for z in (2.4, 3.6):
        o.append(box(0, 0.8, z, 0.6, 4.2, 0.1, "#2b2b2b", "#222", "#262626"))
        for i in range(6):
            o.append(box(0.15, 1.0 + i * 0.68, z + 0.1, 0.12, 0.42, 0.75, "#444", "#151515", "#ee6f26" if (i + int(z)) % 3 == 0 else "#2a2a2a"))
    # door + exit sign (left wall)
    o.append(poly([(0, 6.2, 0), (0, 8.2, 0), (0, 8.2, 4.4), (0, 6.2, 4.4)], "#262626", 'stroke="#333" stroke-width="3"'))
    k = iso(0, 6.6, 2.2); o.append(f'<circle cx="{k[0]:.0f}" cy="{k[1]:.0f}" r="5" fill="#EE6F26"/>')
    o.append(poly([(0, 6.7, 4.9), (0, 7.7, 4.9), (0, 7.7, 5.4), (0, 6.7, 5.4)], "#EE6F26", 'opacity=".9"'))
    g = iso(5.2, 3.6, 2.6)
    o.append(f'<ellipse id="glow" cx="{g[0]:.0f}" cy="{g[1]:.0f}" rx="300" ry="220" fill="url(#lampg)" opacity=".55"/>')
    # people and furniture, back to front
    o.append(person("shop1", 1.7, 3.6, "#4a4a4a", skin="#C98E6B", extra='class="crowd"'))
    o.append(person("shop2", 8.7, 2.4, "#3d4650", skin="#E0B08E", hair="#3a2a1d", extra='class="crowd"'))
    o.append(person("emp", 5.2, 2.9, OR, tablet=True))
    o.append(box(3.4, 3.8, 0, 4.0, 1.0, 1.8, "#3a3a3a", "#262626", "#2e2e2e"))       # counter
    o.append(poly([(3.4, 4.8, 1.2), (7.4, 4.8, 1.2), (7.4, 4.8, 1.4), (3.4, 4.8, 1.4)], OR))
    o.append(box(6.6, 4.0, 1.8, 0.5, 0.35, 0.5, "#222", "#151515", "#1a1a1a"))          # POS screen
    o.append(person("shop3", 2.2, 7.0, "#555", skin="#D9A07C", extra='class="crowd"'))
    cx_, cy_ = iso(5.6, 6.2, 0)
    o.append(f'<g id="custw">{person("cust", 5.6, 6.2, "#5b6b7d", skin="#C98E6B", bag=True)}'
             f'<g id="wait" opacity="0"><rect x="{cx_-70:.0f}" y="{cy_-262:.0f}" width="140" height="44" rx="22" fill="#111" stroke="{OR}" stroke-width="2"/>'
             f'<text id="waitt" x="{cx_:.0f}" y="{cy_-232:.0f}" text-anchor="middle" font-family="Space Grotesk" font-weight="600" font-size="24" fill="{OR}">0:00</text></g></g>')
    o.append(box(7.4, 6.0, 0, 1.8, 1.4, 1.3, "#3a3a3a", "#262626", "#2e2e2e"))          # display table
    for i in range(3):
        o.append(box(7.6 + i * 0.55, 6.4, 1.3, 0.35, 0.55, 0.06, "#ee6f26" if i == 1 else "#555", "#111", "#151515"))
    o.append(person("shop4", 8.4, 8.6, "#474747", skin="#E0B08E", extra='class="crowd"'))
    c = iso(5.2, 3.4, 2.7)
    o.append(f'<ellipse id="orbit" cx="{c[0]:.0f}" cy="{c[1]:.0f}" rx="230" ry="110" fill="none" stroke="#FFB070" stroke-width="5" stroke-linecap="round" stroke-dasharray="180 1400" opacity="0" style="filter:drop-shadow(0 0 10px #EE6F26)"/>')
    o.append(f'<ellipse id="orbit2" cx="{c[0]:.0f}" cy="{c[1]-40:.0f}" rx="180" ry="80" fill="none" stroke="#EE6F26" stroke-width="3" stroke-linecap="round" stroke-dasharray="120 1200" opacity="0"/>')
    o.append("</svg>")
    return "".join(o)

# ------------------------------------------------------------------ timing (fits the voiceover)
T = {"packed": (0, 3.6), "questions": (3.6, 6.0), "catalog": (6.0, 9.4), "calls": (9.4, 11.8), "walks": (11.8, 15.0), "tired": (15.0, 17.6),
     "reveal": (17.6, 23.6), "ask": (23.6, 27.2), "offers": (27.2, 30.9), "offices": (30.9, 36.6), "happy": (36.6, 39.1), "cta": (39.1, 42.3), "end": (42.3, DUR)}
VO = [0.2, 3.7, 6.1, 9.5, 11.9, 15.1, 18.1, 23.7, 27.3, 31.0, 36.7, 39.2, 42.4]   # voice line starts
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

# ------------------------------------------------------------------ room + camera
ROOM = f'<div class="clip" id="sc_room" data-start="0" data-duration="{DUR}" data-track-index="0" style="position:absolute;inset:0"><div id="roomwrap"><div id="room">{room_svg()}</div></div></div>'
js("tl.fromTo('#room',{scale:1.0,x:0,y:40},{scale:1.12,x:-10,y:10,duration:3.6,ease:'sine.inOut'},0);")
js("tl.fromTo('.crowd',{opacity:0,y:20},{opacity:1,y:0,duration:.4,stagger:.15},0.2);")
js("tl.to('.crowd',{x:'+=6',duration:.7,yoyo:true,repeat:5,ease:'sine.inOut',stagger:.2},0.8);")
def dim(t, on=True, d=0.45):
    js(f"tl.to('#room',{{filter:'{'blur(9px) brightness(0.42)' if on else 'blur(0px) brightness(1)'}',duration:{d},ease:'power2.inOut'}},{t});")
dim(3.5); dim(11.7, False)
# walks: wait timer, then the customer leaves
js("tl.to('#room',{scale:1.2,x:10,y:-40,duration:3.0,ease:'sine.inOut'},11.8);")
js("tl.set('#wait',{opacity:1},12.0);")
for i in range(15):
    v = round(252 * i / 14)
    js(f"tl.set('#waitt',{{textContent:'{v//60}:{v%60:02d}'}},{12.0 + i*0.1:.2f});")
js("tl.to('#wait',{opacity:0,duration:.2},13.4);tl.to('#custw',{x:-251,y:-99,duration:1.3,ease:'power1.inOut'},13.5);tl.to('#custw',{opacity:0,duration:.35},14.5);")
ev(13.5, "walk", "customer leaves", "whoosh_m")
# tired: push in on the employee
js("tl.to('#room',{scale:1.38,x:-110,y:150,duration:2.4,ease:'sine.inOut'},15.0);tl.to('#emp_head',{rotation:12,transformOrigin:'50% 100%',duration:.8,ease:'sine.inOut'},15.4);")
# reveal
js("tl.to('#room',{scale:1.08,x:0,y:20,duration:1.0,ease:'power2.inOut'},17.6);tl.to('#emp_head',{rotation:0,duration:.5},17.7);")
js("tl.set(['#orbit','#orbit2'],{opacity:1},17.7);tl.fromTo('#orbit',{strokeDashoffset:0},{strokeDashoffset:-3200,duration:3.2,ease:'none'},17.7);tl.fromTo('#orbit2',{strokeDashoffset:0},{strokeDashoffset:2600,duration:3.2,ease:'none'},17.7);")
js("tl.to('#glow',{opacity:1,scale:1.3,transformOrigin:'50% 50%',duration:1.0},17.8);tl.to('#tabscr',{fill:'#EE6F26',duration:.4},18.0);")
ev(17.7, "reveal", "light streak", "riser")
add('reveal', f'<div id="rev"><div class="rv-t">2B Store<br>Advisor</div><div class="rv-s">built by PIS on</div><img src="assets/images/lyzr-official-white.png" class="rv-l"/></div>')
dim(18.7)
js("tl.fromTo('#rev',{opacity:0,scale:.7,filter:'blur(16px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'power3.out'},18.9);tl.to('#rev',{opacity:0,y:-40,duration:.35},23.25);")
ev(18.9, "reveal", "reveal title", "impact")
js("tl.set(['#orbit','#orbit2'],{opacity:0},21.0);")
dim(36.5, False)
# happy: customer back with a 2B bag, everyone smiles
js("tl.set('#custw',{x:0,y:0},36.55);tl.to('#custw',{opacity:1,duration:.35},36.6);tl.set('#cust_bag',{opacity:1},36.6);"
   "tl.set(['#cust_eo','#emp_eo'],{opacity:0},36.75);tl.set(['#cust_eh','#emp_eh'],{opacity:1},36.75);"
   "tl.fromTo('#room',{scale:1.1,x:0,y:0},{scale:1.2,x:0,y:-30,duration:2.5,ease:'sine.inOut'},36.6);")
add('happy', f'<div class="toast" id="toast">{ic("tick",40,GR,2.6)}<span>Sale closed</span></div>')
js("tl.fromTo('#toast',{opacity:0,y:-30,scale:.8},{opacity:1,y:0,scale:1,duration:.4,ease:'back.out(2)'},37.4);tl.to('#toast',{opacity:0,duration:.25},38.8);")
ev(37.4, "success", "Sale closed", "chime")
js("tl.to('#roomwrap',{opacity:.3,duration:.6},39.1);tl.to('#roomwrap',{opacity:0,duration:.5},42.0);")

# ------------------------------------------------------------------ panels
def panel(k, inner, h=640, top=250):
    a, b = T[k]
    add(k, f'<div class="pan" id="pan_{k}" style="top:{top}px;height:{h}px">{inner}</div>')
    js(f"tl.fromTo('#pan_{k}',{{opacity:0,scale:.86,y:40}},{{opacity:1,scale:1,y:0,duration:.5,ease:'back.out(1.6)'}},{a+0.05});tl.to('#pan_{k}',{{opacity:0,scale:.94,y:-30,duration:.3,ease:'power2.in'}},{b-0.3});")
    ev(a + 0.05, "panel", f"{k}-card", "whoosh_m")

# questions: four speech bubbles
qs = [("Which phone has the best camera?", 40, 50), ("Can I pay in installments?", 150, 190), ("What's the warranty?", 60, 330), ("Any offers today?", 250, 470)]
panel("questions", "".join(f'<div class="bub" id="q{i}" style="left:{x}px;top:{y}px">{t}</div>' for i, (t, x, y) in enumerate(qs)), h=640)
for i in range(4):
    js(f"tl.fromTo('#q{i}',{{opacity:0,scale:.4,y:30}},{{opacity:1,scale:1,y:0,duration:.35,ease:'back.out(2)'}},{3.85+i*0.42});")
    ev(3.85 + i * 0.42, "pop", f"q{i}", "pop")
# catalog: scrolling product grid
tiles = ["phone", "tv", "laptop", "head", "watch", "wash"] * 4
grid = "".join(f'<div class="tile">{dv(n,70)}{"<em>NEW</em>" if i in (4, 9, 14, 19) else ""}</div>' for i, n in enumerate(tiles))
panel("catalog", f'<div class="ph">{ic("list",34)}<span>Products</span><b class="cnt" id="pc">0</b></div><div class="gwin"><div class="grid" id="grid">{grid}</div></div>'
                 f'<div class="newc" id="newc">+86 new models this month</div>', h=680, top=230)
for i in range(21):
    v = round(1248 * (1 - (1 - i/20) ** 2))
    js(f"tl.set('#pc',{{textContent:'{v:,}'}},{6.2 + i*0.1:.2f});")
js("tl.fromTo('#grid',{y:0},{y:-520,duration:3.1,ease:'power1.in'},6.2);tl.fromTo('#newc',{opacity:0,y:30},{opacity:1,y:0,duration:.35,ease:'back.out(2)'},7.8);")
ev(7.8, "pop", "+86 new", "pop")
# calls: ringing, no answer
panel("calls", f'<div class="call"><div class="av">A</div><div class="cn">Ahmed · Mobiles</div><div class="cs" id="cs1">Calling<span class="dots"><i>.</i><i>.</i><i>.</i></span></div>'
               f'<div class="cs na" id="cs2">No answer</div><div class="ring" id="r1"></div><div class="ring" id="r2"></div>'
               f'<div class="btnr" id="hang">{ic("x",54,"#fff",2.6)}</div></div>', h=640)
js("for(let i=0;i<3;i++){tl.fromTo('#r1',{scale:.6,opacity:.8},{scale:1.6,opacity:0,duration:.6,ease:'power1.out'},9.6+i*0.4);tl.fromTo('#r2',{scale:.6,opacity:.8},{scale:1.6,opacity:0,duration:.6,ease:'power1.out'},9.8+i*0.4);}")
js("tl.fromTo('.dots i',{opacity:.2},{opacity:1,duration:.2,stagger:.15,repeat:2,yoyo:true},9.6);")
js("tl.set('#cs1',{opacity:0},10.8);tl.fromTo('#cs2',{opacity:0,scale:1.4},{opacity:1,scale:1,duration:.3,ease:'back.out(2)',immediateRender:false},10.8);tl.fromTo('#hang',{scale:1},{scale:1.15,duration:.15,yoyo:true,repeat:1,immediateRender:false},10.8);")
ev(10.8, "error", "No answer", "buzz")
# ask: chat with the advisor, top 3
res = [("1", "Model A", "50 MP camera", "EGP 14,499"), ("2", "Model B", "64 MP camera", "EGP 13,999"), ("3", "Model C", "48 MP camera", "EGP 12,750")]
rr = "".join(f'<div class="res" id="rs{i}"><span class="rk">{n}</span><div class="rt"><b>{m}</b><i>{c}</i></div><span class="pr">{p}</span></div>' for i, (n, m, c, p) in enumerate(res))
panel("ask", f'<div class="ph">{ic("spark",34)}<span>2B Store Advisor</span></div><div class="ub" id="ub">Best phone under EGP 15,000 with a great camera?</div>'
             f'<div class="typing" id="typ"><i></i><i></i><i></i></div><div class="rlist">{rr}</div><div class="secs" id="secs">{ic("clock",28,OR2,2)}<span>2 seconds</span></div>', h=700, top=220)
js("tl.fromTo('#ub',{opacity:0,x:60},{opacity:1,x:0,duration:.35,ease:'power3.out'},23.9);tl.fromTo('#typ',{opacity:0},{opacity:1,duration:.15},24.4);"
   "tl.fromTo('#typ i',{y:0},{y:-10,duration:.18,stagger:.1,yoyo:true,repeat:1},24.45);tl.to('#typ',{opacity:0,duration:.1},25.0);")
for i in range(3):
    js(f"tl.fromTo('#rs{i}',{{opacity:0,x:-50}},{{opacity:1,x:0,duration:.3,ease:'power3.out'}},{25.1+i*0.35});")
    ev(25.1 + i * 0.35, "tick", f"result {i+1}", "tick")
js("tl.fromTo('#secs',{opacity:0,scale:.6},{opacity:1,scale:1,duration:.3,ease:'back.out(2)'},26.2);")
# offers
fields = [("Offer", "10% off this week"), ("Installments", "12 months"), ("Warranty", "2 years"), ("In stock", "6 units nearby")]
fh = "".join(f'<div class="sf" id="sf{i}"><i>{k}</i><b>{v}</b><span class="ok">{ic("tick",30,GR,2.6)}</span></div>' for i, (k, v) in enumerate(fields))
panel("offers", f'<div class="ph">{dv("phone",36,OR)}<span>Model A · EGP 14,499</span></div><div class="sfs">{fh}</div><div class="src" id="src">{ic("doc",28,OR2,2)}Source: 2B catalog</div>', h=680, top=230)
for i, t in enumerate([27.5, 28.3, 28.9, 29.5]):
    js(f"tl.fromTo('#sf{i}',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.35,ease:'power2.out'}},{t});tl.fromTo('#sf{i} .ok',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:.25,ease:'back.out(2)'}},{t+0.25});")
    ev(t + 0.25, "tick", fields[i][0], "tick")
js("tl.fromTo('#src',{opacity:0,y:20},{opacity:1,y:0,duration:.35},29.9);")
# offices
chips = [("user", "HR"), ("chart", "Finance"), ("target", "Sales")]
chh = "".join(f'<div class="och" id="oc{i}">{ic(n,40)}<span>{t}</span></div>' for i, (n, t) in enumerate(chips))
panel("offices", f'<div class="ph">{ic("server",34)}<span>Head office</span></div><div class="ub" id="ub2">How many leave days do I have left?</div>'
                 f'<div class="ab" id="ab2">{ic("spark",30)}<span>You have 9 days left this year.</span></div><div class="ochs">{chh}</div>', h=700, top=220)
js("tl.fromTo('#ub2',{opacity:0,x:60},{opacity:1,x:0,duration:.35,ease:'power3.out'},31.3);tl.fromTo('#ab2',{opacity:0,x:-60},{opacity:1,x:0,duration:.35,ease:'power3.out'},32.1);")
for i, t in enumerate([33.0, 33.9, 34.8]):
    js(f"tl.fromTo('#oc{i}',{{opacity:0,scale:.4}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2)'}},{t});"
       f"tl.fromTo('#oc{i}',{{backgroundColor:'rgba(238,111,38,.45)'}},{{backgroundColor:'rgba(238,111,38,.12)',duration:.8,immediateRender:false}},{t+0.3});")
    ev(t, "pop", chips[i][1], "pop")
# CTA
add('cta', f'<div id="cta"><div class="pill" id="pill">Book a Lyzr test drive</div><div class="url">pis-it.com</div></div>')
js("tl.fromTo('#cta',{opacity:0,scale:.8},{opacity:1,scale:1,duration:.5,ease:'back.out(1.6)'},39.3);tl.to('#pill',{scale:1.06,duration:.45,yoyo:true,repeat:3,ease:'sine.inOut'},40.0);tl.to('#cta',{opacity:0,duration:.3},42.0);")
ev(39.3, "cta", "Book a test drive", "notify")
# end card
add('end', f'<div id="endc"><img src="assets/images/2b-logo-hd.png" class="e2b"/><div class="ex">× PIS</div><div class="ep">powered by</div><img src="assets/images/lyzr-official-white.png" class="el"/></div>')
js("tl.fromTo('#endc .e2b',{opacity:0,scale:.6,filter:'blur(12px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.6,ease:'power3.out'},42.4);"
   "tl.fromTo('#endc .ex',{opacity:0,y:20},{opacity:1,y:0,duration:.4},43.3);tl.fromTo(['#endc .ep','#endc .el'],{opacity:0,y:20},{opacity:1,y:0,duration:.4,stagger:.1},44.2);")
ev(42.4, "end", "2B logo", "impact")

CSS = f"""
@font-face{{font-family:'Space Grotesk';src:url(assets/fonts/space-grotesk-latin-500-normal.woff2);font-weight:500}}
@font-face{{font-family:'Space Grotesk';src:url(assets/fonts/space-grotesk-latin-600-normal.woff2);font-weight:600}}
@font-face{{font-family:'Space Grotesk';src:url(assets/fonts/space-grotesk-latin-700-normal.woff2);font-weight:700}}
@font-face{{font-family:'Inter';src:url(assets/fonts/Inter-Medium.otf);font-weight:500}}
@font-face{{font-family:'Inter';src:url(assets/fonts/Inter-SemiBold.otf);font-weight:600}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{BG}}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:radial-gradient(900px 900px at 50% 35%,#1a120c 0%,{BG} 70%);font-family:'Inter',sans-serif;color:{INK}}}
#roomwrap{{position:absolute;left:40px;top:170px;width:1000px;height:1000px}}
#room{{width:1000px;height:1000px;transform-origin:50% 50%}}
.cap{{position:absolute;left:50px;right:50px;top:1225px;text-align:center;opacity:0}}
.c1{{font-family:'Space Grotesk';font-weight:700;font-size:56px;line-height:1.1;color:{INK}}}
.c2{{font-family:'Space Grotesk';font-weight:700;font-size:54px;line-height:1.15;color:{OR};margin-top:10px}}
.pan{{position:absolute;left:150px;width:780px;opacity:0;background:linear-gradient(160deg,rgba(40,40,40,.86),rgba(18,18,18,.9));border:2px solid rgba(238,111,38,.55);border-radius:34px;box-shadow:0 40px 90px rgba(0,0,0,.6),0 0 60px rgba(238,111,38,.15);overflow:hidden}}
.ph{{display:flex;gap:16px;align-items:center;padding:28px 36px;font-family:'Space Grotesk';font-weight:600;font-size:36px;border-bottom:1.5px solid rgba(255,255,255,.08)}}
.ph span{{flex:1}}.cnt{{color:{OR};font-size:40px}}
.bub{{position:absolute;max-width:520px;padding:24px 32px;background:#F4F1EA;color:#111;border-radius:30px 30px 30px 6px;font-family:'Space Grotesk';font-weight:700;font-size:34px;line-height:1.2;box-shadow:0 14px 30px rgba(0,0,0,.45);border-left:8px solid {OR}}}
.gwin{{position:absolute;left:30px;right:30px;top:110px;bottom:100px;overflow:hidden}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}}
.tile{{position:relative;height:150px;border-radius:20px;background:rgba(255,255,255,.05);border:1.5px solid rgba(255,255,255,.08);display:flex;align-items:center;justify-content:center}}
.tile em{{position:absolute;top:10px;right:10px;font-style:normal;background:{OR};color:#0A0A0A;font-size:18px;font-weight:700;padding:3px 10px;border-radius:8px}}
.newc{{position:absolute;left:30px;right:30px;bottom:24px;text-align:center;padding:16px;border-radius:16px;background:rgba(238,111,38,.18);border:2px solid {OR};font-family:'Space Grotesk';font-weight:700;font-size:32px;color:{OR2};opacity:0}}
.call{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;padding-top:110px}}
.av{{position:relative;z-index:2;width:170px;height:170px;border-radius:50%;background:{OR};color:#0A0A0A;font-family:'Space Grotesk';font-weight:700;font-size:90px;line-height:170px;text-align:center}}
.ring{{position:absolute;top:110px;left:305px;width:170px;height:170px;border-radius:50%;border:4px solid {OR};opacity:0}}
.cn{{font-family:'Space Grotesk';font-weight:700;font-size:44px;margin-top:36px}}
.cs{{font-size:34px;color:#bbb;margin-top:14px;height:44px}}.cs.na{{position:absolute;top:388px;color:#FFB4B6;font-weight:600;font-size:40px;opacity:0}}
.dots i{{font-style:normal}}
.btnr{{position:absolute;bottom:36px;width:110px;height:110px;border-radius:50%;background:{RED};display:flex;align-items:center;justify-content:center}}
.ub{{margin:30px 36px 0 140px;padding:22px 28px;background:{OR};color:#0A0A0A;border-radius:26px 26px 6px 26px;font-family:'Space Grotesk';font-weight:700;font-size:32px;line-height:1.2}}
.ab{{display:flex;gap:16px;align-items:center;margin:22px 140px 0 36px;padding:22px 26px;background:rgba(255,255,255,.07);border:1.5px solid rgba(255,255,255,.12);border-radius:26px 26px 26px 6px;font-size:30px;font-weight:600}}
.typing{{position:absolute;left:40px;top:290px;display:flex;gap:10px;opacity:0}}.typing i{{width:16px;height:16px;border-radius:50%;background:{OR2}}}
.rlist{{padding:26px 36px 0;display:flex;flex-direction:column;gap:16px}}
.res{{display:flex;align-items:center;gap:20px;padding:18px 22px;border-radius:20px;background:rgba(255,255,255,.05);border:1.5px solid rgba(255,255,255,.1)}}
.rk{{width:56px;height:56px;border-radius:50%;background:{OR};color:#0A0A0A;text-align:center;line-height:56px;font-family:'Space Grotesk';font-weight:700;font-size:30px}}
.rt{{flex:1;display:flex;flex-direction:column}}.rt b{{font-family:'Space Grotesk';font-size:32px}}.rt i{{font-style:normal;font-size:24px;color:#aaa}}
.pr{{font-family:'Space Grotesk';font-weight:700;font-size:28px;color:{OR2}}}
.secs{{position:absolute;right:30px;bottom:24px;display:flex;gap:10px;align-items:center;padding:10px 20px;border-radius:999px;border:2px solid {OR2};font-family:'Space Grotesk';font-weight:700;font-size:28px;color:{OR2};opacity:0}}
.sfs{{padding:12px 36px}}
.sf{{display:flex;align-items:center;gap:16px;padding:24px 0;border-bottom:1.5px solid rgba(255,255,255,.08)}}
.sf i{{font-style:normal;width:210px;font-size:28px;color:#aaa}}.sf b{{flex:1;font-size:32px;font-weight:600}}.sf .ok{{display:flex}}
.src{{position:absolute;left:36px;bottom:30px;display:flex;gap:12px;align-items:center;padding:12px 22px;border-radius:14px;background:rgba(238,111,38,.15);color:{OR2};font-family:'Space Grotesk';font-weight:700;font-size:28px;opacity:0}}
.ochs{{position:absolute;left:36px;right:36px;bottom:40px;display:flex;gap:18px}}
.och{{flex:1;display:flex;flex-direction:column;align-items:center;gap:10px;padding:22px 0;border-radius:22px;border:2px solid {OR};background:rgba(238,111,38,.12);font-family:'Space Grotesk';font-weight:700;font-size:32px}}
.toast{{position:absolute;left:0;right:0;margin:0 auto;top:250px;width:420px;display:flex;gap:16px;align-items:center;justify-content:center;padding:22px 0;border-radius:999px;background:rgba(10,10,10,.85);border:2px solid {GR};font-family:'Space Grotesk';font-weight:700;font-size:40px;opacity:0}}
#rev{{position:absolute;left:0;right:0;top:440px;text-align:center;opacity:0}}
.rv-t{{font-family:'Space Grotesk';font-weight:700;font-size:100px;line-height:1.05;color:{INK};text-shadow:0 0 40px rgba(238,111,38,.7)}}
.rv-s{{font-size:36px;color:#ddd;margin-top:40px}}.rv-l{{display:block;margin:20px auto 0;height:76px}}
#cta{{position:absolute;left:0;right:0;top:560px;text-align:center;opacity:0}}
.pill{{display:inline-block;padding:40px 64px;border-radius:999px;background:{OR};color:#0A0A0A;font-family:'Space Grotesk';font-weight:700;font-size:54px;box-shadow:0 0 70px rgba(238,111,38,.55)}}
.url{{margin-top:40px;font-family:'Space Grotesk';font-weight:600;font-size:48px;color:{INK}}}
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
{ROOM}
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
Path("timeline.json").write_text(json.dumps({"duration": DUR, "vo": VO, "events": sorted(EVENTS, key=lambda e: e["t"])}, indent=1, ensure_ascii=False))
print(f"[build] index.html: {sum(map(len,SCN.values()))} layers, {len(JS)} timeline calls, {len(EVENTS)} events, {DUR}s")
