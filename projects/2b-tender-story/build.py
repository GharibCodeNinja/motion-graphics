"""2B Tender Classifier, 9:16. Hand-built HyperFrames composition (the isometric night-office story from the client's
reference has no kit component). Run: python build.py  -> index.html, timeline.json"""
import json, math
from pathlib import Path
from icons import P

W, H = 1080, 1920
OR, OR2, INK, BG = "#EE6F26", "#F5A35C", "#F5F5F5", "#0A0A0A"
DUR0 = 48.5
INS = [(3.3, 1.4), (6.6, 0.3), (23.9, 1.8), (29.0, 1.2)]   # extra time for the Arabic voiceover
def warp(t): return round(t + sum(d for p, d in INS if t >= p), 3)
DUR = warp(DUR0)
JS, HTML, EVENTS = [], [], []
SCN = {}   # scene key -> list of layers (each scene is a HyperFrames clip)
def add(k, h): SCN.setdefault(k, []).append(h)

def ic(name, size=40, color=OR, sw=1.8):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:{sw};stroke-linecap:round;stroke-linejoin:round;flex:none">{P[name]}</svg>'

def js(s): JS.append(s)
def ev(t, kind, label, sound): EVENTS.append({"t": warp(t), "kind": kind, "label": label, "sound": sound})

# ------------------------------------------------------------------ isometric room (SVG)
S, CX, CY = 46, 500, 360
def iso(x, y, z=0):
    return (CX + (x - y) * 0.866 * S, CY + (x + y) * 0.5 * S - z * S)
def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in (iso(*p) for p in pts))}" fill="{fill}" {extra}/>'
def box(x0, y0, z0, dx, dy, dz, top, left, right, extra="", cls=""):
    x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
    g = f'<g class="{cls}" {extra}>'
    g += poly([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], left)      # front-left face (y = y1)
    g += poly([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], right)     # front-right face (x = x1)
    g += poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top)
    return g + "</g>"

def room_svg():
    o = ['<svg viewBox="0 0 1000 1000" width="1000" height="1000" xmlns="http://www.w3.org/2000/svg">',
         '<defs><radialGradient id="lampg" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#FFB070" stop-opacity=".75"/><stop offset=".45" stop-color="#EE6F26" stop-opacity=".22"/><stop offset="1" stop-color="#EE6F26" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="screeng" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#FFD9BF" stop-opacity=".35"/><stop offset="1" stop-color="#EE6F26" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="win" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a2a4a"/><stop offset=".6" stop-color="#c2603a"/><stop offset="1" stop-color="#f0a35c"/></linearGradient></defs>']
    # walls and floor
    o.append(poly([(0, 0, 0), (10, 0, 0), (10, 0, 7), (0, 0, 7)], "#181818"))
    o.append(poly([(0, 0, 0), (0, 10, 0), (0, 10, 7), (0, 0, 7)], "#1F1F1F"))
    o.append(poly([(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0)], "#111111"))
    for k in range(1, 10):   # floor grid
        a, b = iso(k, 0), iso(k, 10); c, d = iso(0, k), iso(10, k)
        o.append(f'<line x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}" stroke="#EE6F26" stroke-opacity=".06"/>')
        o.append(f'<line x1="{c[0]:.0f}" y1="{c[1]:.0f}" x2="{d[0]:.0f}" y2="{d[1]:.0f}" stroke="#EE6F26" stroke-opacity=".06"/>')
    # wall trims (orange neon line)
    for pts in ([(0, 0, 7), (10, 0, 7)], [(0, 0, 7), (0, 10, 7)], [(0, 0, 0), (0, 0, 7)]):
        a, b = iso(*pts[0]), iso(*pts[1])
        o.append(f'<line x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}" stroke="#EE6F26" stroke-opacity=".35" stroke-width="2"/>')
    # window with stars (wall y=0)
    o.append(poly([(1.5, 0, 3), (4.8, 0, 3), (4.8, 0, 6), (1.5, 0, 6)], "url(#win)", 'stroke="#2a2a2a" stroke-width="4"'))
    p = iso(3.6, 0, 3.6); o.append(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="14" fill="#FFD9A0" opacity=".9"/>')
    # digital clock on wall y=0
    o.append(poly([(6.4, 0, 4.6), (8.8, 0, 4.6), (8.8, 0, 5.8), (6.4, 0, 5.8)], "#0d0d0d", 'stroke="#EE6F26" stroke-opacity=".6" stroke-width="2"'))
    c = iso(7.6, 0, 5.2)
    o.append(f'<g transform="translate({c[0]:.0f},{c[1]:.0f}) skewY(30)"><text id="clk1" x="0" y="9" text-anchor="middle" font-family="Space Grotesk" font-weight="600" font-size="30" fill="#EE6F26">4:55</text>'
             f'<text id="clk2" x="0" y="9" text-anchor="middle" font-family="Space Grotesk" font-weight="600" font-size="30" fill="#F5A35C" opacity="0">5:00</text></g>')
    # door on wall x=0
    o.append(poly([(0, 6.2, 0), (0, 8.2, 0), (0, 8.2, 4.4), (0, 6.2, 4.4)], "#262626", 'stroke="#333" stroke-width="3"'))
    k = iso(0, 6.6, 2.2); o.append(f'<circle cx="{k[0]:.0f}" cy="{k[1]:.0f}" r="5" fill="#EE6F26"/>')
    o.append(poly([(0, 6.7, 4.9), (0, 7.7, 4.9), (0, 7.7, 5.4), (0, 6.7, 5.4)], "#EE6F26", 'opacity=".9"'))
    # shelf with binders on wall x=0
    o.append(box(0, 1.5, 3.6, 0.6, 3.2, 0.12, "#2b2b2b", "#222", "#262626"))
    for i, col in enumerate(["#EE6F26", "#3a3a3a", "#F5A35C", "#444", "#EE6F26", "#333"]):
        o.append(box(0.05, 1.7 + i * 0.48, 3.72, 0.45, 0.38, 0.9 + (i % 3) * 0.12, "#555", col, "#2a2a2a"))
    # lamp glow (behind everything on the desk)
    g = iso(6.2, 4.8, 3.0)
    o.append(f'<ellipse id="glow" cx="{g[0]:.0f}" cy="{g[1]:.0f}" rx="330" ry="250" fill="url(#lampg)"/>')
    # chair + person (behind desk, facing viewer)
    o.append(box(4.7, 2.0, 0, 1.6, 1.4, 1.4, "#2a2a2a", "#1c1c1c", "#222"))
    o.append(box(4.7, 1.7, 1.4, 1.6, 0.35, 2.2, "#303030", "#262626", "#2c2c2c"))
    hx, hy = iso(5.5, 2.6, 3.7)
    o.append(f'<g id="person"><path d="M{hx-58:.0f},{hy+150:.0f} Q{hx-62:.0f},{hy+40:.0f} {hx:.0f},{hy+36:.0f} Q{hx+62:.0f},{hy+40:.0f} {hx+58:.0f},{hy+150:.0f} Z" fill="#EE6F26"/>'
             f'<path d="M{hx-22:.0f},{hy+40:.0f} L{hx:.0f},{hy+70:.0f} L{hx+22:.0f},{hy+40:.0f}" fill="#F5F5F5" opacity=".9"/>'
             f'<g id="head"><rect x="{hx-9:.0f}" y="{hy+18:.0f}" width="18" height="22" fill="#C98E6B"/>'
             f'<circle cx="{hx:.0f}" cy="{hy:.0f}" r="30" fill="#D9A07C"/>'
             f'<path d="M{hx-31:.0f},{hy-4:.0f} Q{hx-30:.0f},{hy-38:.0f} {hx:.0f},{hy-36:.0f} Q{hx+32:.0f},{hy-38:.0f} {hx+31:.0f},{hy-6:.0f} Q{hx+12:.0f},{hy-22:.0f} {hx-31:.0f},{hy-4:.0f} Z" fill="#1d1d1d"/>'
             f'<g id="eyes_tired"><path d="M{hx-15:.0f},{hy+4:.0f} h9 M{hx+6:.0f},{hy+4:.0f} h9" stroke="#3a2a20" stroke-width="3" stroke-linecap="round"/><path d="M{hx-8:.0f},{hy+17:.0f} q8,-5 16,0" stroke="#3a2a20" stroke-width="2.5" fill="none"/></g>'
             f'<g id="eyes_happy" opacity="0"><path d="M{hx-16:.0f},{hy+5:.0f} q5,-6 10,0 M{hx+6:.0f},{hy+5:.0f} q5,-6 10,0" stroke="#3a2a20" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M{hx-9:.0f},{hy+14:.0f} q9,8 18,0" stroke="#3a2a20" stroke-width="2.5" fill="none"/></g></g></g>')
    # desk
    o.append(box(3.6, 3.6, 0, 4.6, 2.6, 2.2, "#3a3a3a", "#262626", "#2e2e2e"))
    o.append(poly([(3.6, 3.6, 2.2), (8.2, 3.6, 2.2), (8.2, 6.2, 2.2), (3.6, 6.2, 2.2)], "none", 'stroke="#EE6F26" stroke-opacity=".25" stroke-width="2"'))
    # monitor (back of it faces viewer? keep it to the side)
    o.append(box(6.9, 3.8, 2.2, 0.25, 0.25, 0.6, "#222", "#1a1a1a", "#1e1e1e"))
    o.append(box(6.4, 3.75, 2.8, 1.3, 0.12, 1.0, "#1a1a1a", "#141414", "#191919"))
    sc = iso(7.05, 3.9, 3.3); o.append(f'<ellipse cx="{sc[0]:.0f}" cy="{sc[1]:.0f}" rx="70" ry="50" fill="url(#screeng)"/>')
    # lamp
    o.append(box(7.6, 5.4, 2.2, 0.4, 0.4, 0.08, "#333", "#222", "#2a2a2a"))
    a, b = iso(7.8, 5.6, 2.3), iso(7.5, 5.3, 3.5)
    o.append(f'<line x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}" stroke="#444" stroke-width="6"/>')
    o.append(f'<path d="M{b[0]-26:.0f},{b[1]+18:.0f} L{b[0]-6:.0f},{b[1]-14:.0f} L{b[0]+24:.0f},{b[1]-4:.0f} L{b[0]+14:.0f},{b[1]+26:.0f} Z" fill="#EE6F26"/>')
    o.append(f'<circle cx="{b[0]-2:.0f}" cy="{b[1]+24:.0f}" r="9" fill="#FFE3C7"/>')
    # paper stacks (the tenders)
    stacks = [(4.0, 4.1, 1.15), (4.0, 5.0, 0.8), (5.0, 4.15, 1.45), (5.05, 5.15, 0.55), (6.0, 5.1, 0.95)]
    for i, (x, y, h) in enumerate(stacks):
        o.append(box(x, y, 2.2, 0.85, 0.75, h, "#F2EFE9", "#D8D3CA", "#E6E1D8", cls=f"stk stk{i}"))
        for k in range(1, int(h / 0.12)):
            p1, p2 = iso(x, y + 0.75, 2.2 + k * 0.12), iso(x + 0.85, y + 0.75, 2.2 + k * 0.12)
            o.append(f'<line class="stk stk{i}" x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" stroke="#bdb6aa" stroke-width="1"/>')
    floor_st = [(1.6, 6.8, 1.2), (2.6, 7.6, 0.8), (8.6, 1.4, 1.0)]
    for i, (x, y, h) in enumerate(floor_st):
        o.append(box(x, y, 0, 0.9, 0.8, h, "#EDEAE3", "#CFCAC0", "#DEDAD1", cls=f"stk fst{i}"))
    # a coffee cup
    o.append(box(7.2, 4.6, 2.2, 0.28, 0.28, 0.38, "#F5A35C", "#EE6F26", "#d9601c"))
    # light streak (orbit) for the reveal
    c = iso(6, 4.9, 2.6)
    o.append(f'<ellipse id="orbit" cx="{c[0]:.0f}" cy="{c[1]:.0f}" rx="250" ry="120" fill="none" stroke="#FFB070" stroke-width="5" stroke-linecap="round" stroke-dasharray="180 1400" opacity="0" style="filter:drop-shadow(0 0 10px #EE6F26)"/>')
    o.append(f'<ellipse id="orbit2" cx="{c[0]:.0f}" cy="{c[1]-40:.0f}" rx="200" ry="90" fill="none" stroke="#EE6F26" stroke-width="3" stroke-linecap="round" stroke-dasharray="120 1200" opacity="0"/>')
    o.append("</svg>")
    return "".join(o)

# ------------------------------------------------------------------ scenes timing
T = {"night": (0, 3.6), "book": (3.6, 7.0), "pile": (7.0, 10.2), "which": (10.2, 13.4), "offers": (13.4, 17.0), "tired": (17.0, 20.0),
     "reveal": (20.0, 24.5), "sort": (24.5, 29.5), "summary": (29.5, 34.0), "decide": (34.0, 38.0), "calm": (38.0, 41.5), "cta": (41.5, 45.5), "end": (45.5, DUR)}
CAP = {"night": ("4:55 PM", "and the tenders keep coming."), "book": ("One tender:", "120 pages."), "pile": ("Another one.", "And another."),
       "which": ("Which team", "should get it?"), "offers": ("Offers in different formats.", "Hard to compare."), "tired": ("You're not slow.", "It's just too much."),
       "reveal": ("Meet your new teammate:", "an AI agent that reads tenders."), "sort": ("Every tender,", "sorted by category."),
       "summary": ("Every offer,", "summed up on one page."), "decide": ("Every tender,", "to the right team."), "calm": ("Home at 5.", "Every tender handled."),
       "cta": ("See it on your own tenders", "with a Lyzr test drive.")}

# captions
for k, (l1, l2) in CAP.items():
    a, b = T[k]
    add(k, f'<div class="cap" id="cap_{k}"><div class="c1">{l1}</div><div class="c2">{l2}</div></div>')
    js(f"tl.set('#cap_{k}',{{opacity:1}},{a});tl.fromTo('#cap_{k} .c1',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out'}},{a+0.15 if k!='night' else 0.001});"
       f"tl.fromTo('#cap_{k} .c2',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out'}},{a+0.65});"
       f"tl.to('#cap_{k}',{{opacity:0,duration:.25}},{b-0.25});")
    ev(a + 0.15, "text", l1, "whoosh_s"); ev(a + 0.65, "text", l2, "pop")
js("tl.set('#cap_night .c1',{opacity:1,y:0,filter:'blur(0px)'},0);")

# ------------------------------------------------------------------ room layer + camera
ROOM = f'<div class="clip" id="sc_room" data-start="0" data-duration="{DUR}" data-track-index="0" style="position:absolute;inset:0"><div id="roomwrap"><div id="room">{room_svg()}</div></div></div>'
js("tl.fromTo('#room',{scale:1.0,x:0,y:40},{scale:1.12,x:-10,y:10,duration:3.6,ease:'sine.inOut'},0);")
js("tl.fromTo('.stk',{opacity:0},{opacity:1,duration:.4,stagger:.12},0.4);")
def dim(t, on=True, d=0.45):
    js(f"tl.to('#room',{{filter:'{'blur(9px) brightness(0.42)' if on else 'blur(0px) brightness(1)'}',duration:{d},ease:'power2.inOut'}},{t});")
dim(3.5)                 # panels from 3.6 to 17
dim(16.9, False)
js("tl.to('#room',{scale:1.32,x:0,y:-60,duration:3.0,ease:'sine.inOut'},17.0);")     # push in on the tired engineer
js("tl.to('#head',{rotation:10,transformOrigin:'50% 100%',duration:.8,ease:'sine.inOut'},17.3);")
# reveal: orbit light, glow
js("tl.to('#room',{scale:1.05,y:0,duration:1.2,ease:'power2.inOut'},20.0);")
js("tl.set(['#orbit','#orbit2'],{opacity:1},20.3);tl.fromTo('#orbit',{strokeDashoffset:0},{strokeDashoffset:-3200,duration:4.0,ease:'none'},20.3);tl.fromTo('#orbit2',{strokeDashoffset:0},{strokeDashoffset:2600,duration:4.0,ease:'none'},20.3);")
js("tl.to('#glow',{scale:1.35,transformOrigin:'50% 50%',opacity:1,duration:1.2},20.4);")
ev(20.3, "reveal", "light streak", "riser")
dim(24.3)                # panels 24.5 to 38
dim(37.9, False)
# calm
js("tl.to('.stk',{opacity:0,y:-20,duration:.5,stagger:.008},38.0);tl.set('#clk1',{opacity:0},38.3);tl.set('#clk2',{opacity:1},38.3);")
js("tl.to('#head',{rotation:-4,duration:.6},38.2);tl.to('#eyes_tired',{opacity:0,duration:.2},38.4);tl.to('#eyes_happy',{opacity:1,duration:.2},38.4);")
js("tl.fromTo('#room',{scale:1.05},{scale:1.14,duration:3.5,ease:'sine.inOut'},38.0);")
ev(38.3, "calm", "5:00", "chime")
js("tl.to('#roomwrap',{opacity:.35,duration:.6},41.5);tl.to('#roomwrap',{opacity:0,duration:.5},45.3);")

# ------------------------------------------------------------------ panels
def panel(k, inner, h=640, top=250):
    a, b = T[k]
    add(k, f'<div class="pan" id="pan_{k}" style="top:{top}px;height:{h}px">{inner}</div>')
    js(f"tl.fromTo('#pan_{k}',{{opacity:0,scale:.86,y:40}},{{opacity:1,scale:1,y:0,duration:.5,ease:'back.out(1.6)'}},{a+0.05});tl.to('#pan_{k}',{{opacity:0,scale:.94,y:-30,duration:.3,ease:'power2.in'}},{b-0.3});")
    ev(a + 0.05, "panel", f"{k}-card", "whoosh_m")

# book: pages flip, counter
lines = "".join(f'<div class="ln" style="width:{w}%"></div>' for w in [92, 80, 88, 64, 90, 72, 84, 58, 86, 70])
panel("book", f'<div class="book"><div class="bk-h">TENDER BOOK</div><div class="bk-t">Network &amp; server upgrade</div>{lines}<div class="bk-p">Page <span id="pg">1</span> / 120</div></div>'
              f'<div class="flip" id="flip"></div>')
js("{const o={p:1};tl.to(o,{p:120,duration:2.6,ease:'power1.in',onUpdate:()=>{document.getElementById('pg').textContent=Math.round(o.p)}},3.9);}")
js("for(let i=0;i<9;i++){tl.fromTo('#flip',{rotationY:0,opacity:.9},{rotationY:-180,opacity:.2,duration:.26,ease:'power1.in',transformOrigin:'0% 50%'},3.95+i*0.29);}")
for i in range(5): ev(4.0 + i * 0.55, "flip", "page", "paper")
# pile
cards = "".join(f'<div class="tcard" id="tc{i}" style="top:{70+i*86}px;transform:rotate({[-4,3,-2,5,-1][i]}deg)"><div class="tc-n">T-{118+i*3}</div><div class="tc-t">{t}</div><div class="tc-d">{d}</div></div>'
                for i, (t, d) in enumerate([("Network &amp; server upgrade", "120 pages"), ("Firewall &amp; SOC services", "86 pages"), ("Access control, 3 sites", "64 pages"),
                                            ("Customer service chatbot", "40 pages"), ("Data center cabling", "102 pages")]))
panel("pile", f'<div class="pile">{cards}</div>')
for i in range(5):
    js(f"tl.fromTo('#tc{i}',{{opacity:0,y:-260,scale:1.1}},{{opacity:1,y:0,scale:1,duration:.38,ease:'back.out(1.4)'}},{7.25+i*0.5});")
    ev(7.25 + i * 0.5 + 0.3, "drop", f"T-{118+i*3}", "thud")
# which team
chips = "".join(f'<div class="chip" id="ch{i}" style="left:{x}px;top:{y}px">{ic(icn,44)}<span>{t}</span></div>' for i, (icn, t, x, y) in enumerate(
    [("server", "IT?", 60, 120), ("shield", "Security?", 330, 60), ("key", "Physical?", 80, 380), ("spark", "AI?", 420, 330)]))
panel("which", f'<div class="qmark" id="qm">?</div>{chips}<div class="tcard solo"><div class="tc-n">T-118</div><div class="tc-t">Network &amp; server upgrade</div></div>')
for i in range(4):
    js(f"tl.fromTo('#ch{i}',{{opacity:0,scale:.3}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2)'}},{10.5+i*0.3});tl.to('#ch{i}',{{y:'+=14',duration:.6,yoyo:true,repeat:3,ease:'sine.inOut'}},{10.9+i*0.3});")
    ev(10.5 + i * 0.3, "pop", f"chip{i}", "pop")
js("tl.fromTo('#qm',{opacity:0,scale:.4,rotation:-20},{opacity:.22,scale:1,rotation:0,duration:.6,ease:'back.out(1.5)'},10.4);")
# offers
panel("offers", '<div class="offer o1" id="of1"><div class="of-h">Offer A</div><div class="of-r"><i>Price</i><b>EGP 2.4M</b></div><div class="of-r"><i>Delivery</i><b>10 weeks</b></div><div class="of-r"><i>Warranty</i><b>1 year</b></div></div>'
                  '<div class="offer o2" id="of2"><div class="of-h">Offer B</div><div class="of-r"><i>Cost</i><b>$41,000 + VAT</b></div><div class="of-r"><i>Lead time</i><b>60 days</b></div><div class="of-r"><i>Support</i><b>?</b></div></div>'
                  '<div class="neq" id="neq">≠</div><div class="flag" id="flg">Can\'t compare</div>')
js("tl.fromTo('#of1',{opacity:0,x:-120,rotation:-6},{opacity:1,x:0,rotation:-3,duration:.45,ease:'power3.out'},13.6);tl.fromTo('#of2',{opacity:0,x:120,rotation:6},{opacity:1,x:0,rotation:3,duration:.45,ease:'power3.out'},13.9);")
js("tl.fromTo('#neq',{opacity:0,scale:2.4},{opacity:1,scale:1,duration:.35,ease:'back.out(2)'},14.8);tl.fromTo('#flg',{opacity:0,y:30},{opacity:1,y:0,duration:.35},15.2);tl.to('#neq',{x:'+=10',duration:.06,yoyo:true,repeat:5},15.0);")
ev(14.8, "error", "≠", "buzz")
# reveal title (logo moment)
add('reveal', f'<div id="rev"><div class="rv-t">2B Tender<br>Classifier</div><div class="rv-s">built by PIS on</div><img src="assets/images/lyzr-official-white.png" class="rv-l"/></div>')
dim(21.0)
js("tl.fromTo('#rev',{opacity:0,scale:.7,filter:'blur(16px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'power3.out'},21.2);tl.to('#rev',{opacity:0,y:-40,duration:.35},24.15);")
ev(21.2, "reveal", "2B Tender Classifier", "impact")
# sort into categories
rows = [("server", "IT infrastructure"), ("shield", "Cybersecurity"), ("key", "Physical security"), ("spark", "AI")]
rh = "".join(f'<div class="cat" id="cat{i}">{ic(icn,40)}<span>{t}</span><em id="cn{i}">0</em></div>' for i, (icn, t) in enumerate(rows))
flys = "".join(f'<div class="fly" id="fl{i}">T-{n}</div>' for i, n in enumerate([118, 121, 124, 127, 131]))
panel("sort", f'<div class="ph">{ic("list",34)}<span>Tenders this week</span></div><div class="cats">{rh}</div>{flys}', h=700, top=220)
dest = [0, 1, 2, 3, 0]
for i, d in enumerate(dest):
    t0 = 25.4 + i * 0.6
    js(f"tl.fromTo('#fl{i}',{{opacity:0,x:560,y:110,scale:1.2}},{{opacity:1,x:560,y:120,scale:1,duration:.25}},{t0});"
       f"tl.to('#fl{i}',{{x:560,y:{150+d*118},scale:.7,duration:.45,ease:'power2.inOut'}},{t0+0.3});tl.to('#fl{i}',{{opacity:0,duration:.15}},{t0+0.75});"
       f"tl.fromTo('#cat{d}',{{backgroundColor:'rgba(238,111,38,.35)'}},{{backgroundColor:'rgba(255,255,255,.04)',duration:.6,immediateRender:false}},{t0+0.7});")
    js(f"tl.call(()=>{{}},[],{t0+0.72});")
    ev(t0 + 0.72, "sort", rows[d][1], "tick")
counts = {0: [(25.4 + 0.7 + 0.0, 1), (25.4 + 4 * 0.6 + 0.72, 2)], 1: [(25.4 + 0.6 + 0.72, 1)], 2: [(25.4 + 1.2 + 0.72, 1)], 3: [(25.4 + 1.8 + 0.72, 1)]}
for d, lst in counts.items():
    for t, n in lst:
        js(f"tl.set('#cn{d}',{{textContent:'{n}'}},{t:.2f});")
        js(f"tl.fromTo('#cn{d}',{{scale:1.6}},{{scale:1,duration:.3,immediateRender:false}},{t:.2f});")
# summary card
fields = [("Category", '<span class="tag">IT infrastructure</span>'), ("Scope", "Network &amp; server upgrade"), ("Items", "24 switches · 2 core · 6 servers"),
          ("Deadline", "in 6 days"), ("Risk", "Payment terms not stated")]
fh = "".join(f'<div class="sf" id="sf{i}"><i>{k}</i><b>{v}</b><span class="ok">{ic("tick",30,"#34D399",2.6)}</span></div>' for i, (k, v) in enumerate(fields))
panel("summary", f'<div class="ph">{ic("doc",34)}<span>Offer summary · T-118</span></div><div class="sfs">{fh}</div><div class="onep" id="onep">1 page</div>', h=700, top=220)
for i in range(len(fields)):
    js(f"tl.fromTo('#sf{i}',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.35,ease:'power2.out'}},{30.0+i*0.55});tl.fromTo('#sf{i} .ok',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:.25,ease:'back.out(2)'}},{30.3+i*0.55});")
    ev(30.3 + i * 0.55, "tick", fields[i][0], "tick")
js("tl.fromTo('#onep',{opacity:0,scale:.5,rotation:-12},{opacity:1,scale:1,rotation:-8,duration:.4,ease:'back.out(2)'},33.0);")
# decide
panel("decide", f'<div class="tcard dc" id="dcard"><div class="tc-n">T-118 · IT infrastructure</div><div class="tc-t">Network &amp; server upgrade</div><div class="tc-d">Summary ready</div></div>'
                f'<div class="arrow" id="arr"></div><div class="team" id="team">{ic("server",44)}<span>IT infrastructure team</span><em id="sent">✓ Sent</em></div>'
                '', h=720, top=210)
js("tl.fromTo('#arr',{scaleY:0},{scaleY:1,transformOrigin:'50% 0%',duration:.4},35.9);tl.fromTo('#team',{opacity:0,y:30},{opacity:1,y:0,duration:.35},36.2);tl.fromTo('#sent',{opacity:0,scale:.5},{opacity:1,scale:1,duration:.3,ease:'back.out(2)'},36.7);")
ev(36.7, "success", "Sent", "chime")
# CTA
add('cta', f'<div id="cta"><div class="pill" id="pill">Book a test drive</div><div class="url">pis-it.com</div></div>')
js("tl.fromTo('#cta',{opacity:0,scale:.8},{opacity:1,scale:1,duration:.5,ease:'back.out(1.6)'},42.4);tl.to('#pill',{scale:1.06,duration:.45,yoyo:true,repeat:3,ease:'sine.inOut'},43.0);tl.to('#cta',{opacity:0,duration:.3},45.2);")
ev(42.4, "cta", "Book a test drive", "notify")
# end card
add('end', f'<div id="endc"><img src="assets/images/2b-logo-hd.png" class="e2b"/><div class="ex">× PIS</div><div class="ep">powered by</div><img src="assets/images/lyzr-official-white.png" class="el"/></div>')
js("tl.fromTo('#endc .e2b',{opacity:0,scale:.6,filter:'blur(12px)'},{opacity:1,scale:1,filter:'blur(0px)',duration:.6,ease:'power3.out'},45.6);"
   "tl.fromTo('#endc .ex',{opacity:0,y:20},{opacity:1,y:0,duration:.4},46.1);tl.fromTo(['#endc .ep','#endc .el'],{opacity:0,y:20},{opacity:1,y:0,duration:.4,stagger:.1},46.4);")
ev(45.6, "end", "2B logo", "impact")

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
.cap{{position:absolute;left:110px;right:110px;top:1225px;text-align:center;opacity:0}}
.c1{{font-family:'Space Grotesk';font-weight:700;font-size:64px;line-height:1.1;color:{INK}}}
.c2{{font-family:'Space Grotesk';font-weight:700;font-size:60px;line-height:1.15;color:{OR};margin-top:10px}}
.pan{{position:absolute;left:150px;width:780px;opacity:0;background:linear-gradient(160deg,rgba(40,40,40,.86),rgba(18,18,18,.9));border:2px solid rgba(238,111,38,.55);border-radius:34px;box-shadow:0 40px 90px rgba(0,0,0,.6),0 0 60px rgba(238,111,38,.15);overflow:hidden}}
.ph{{display:flex;gap:16px;align-items:center;padding:30px 36px;font-family:'Space Grotesk';font-weight:600;font-size:36px;border-bottom:1.5px solid rgba(255,255,255,.08)}}
.book{{position:absolute;left:150px;top:60px;width:480px;height:520px;background:#F4F1EA;border-radius:16px;padding:40px;color:#111}}
.bk-h{{font-size:20px;letter-spacing:.14em;font-weight:600;color:#777}}.bk-t{{font-family:'Space Grotesk';font-weight:700;font-size:34px;margin:10px 0 24px}}
.ln{{height:13px;border-radius:7px;background:#dcd6cb;margin-top:17px}}.bk-p{{position:absolute;bottom:26px;right:30px;font-size:26px;color:#EE6F26;font-weight:600}}
.flip{{position:absolute;left:390px;top:60px;width:240px;height:520px;background:linear-gradient(90deg,#e7e2d8,#fff);border-radius:0 16px 16px 0;opacity:0}}
.pile{{position:absolute;inset:0}}
.tcard{{position:absolute;left:110px;width:560px;padding:22px 28px;background:#F4F1EA;color:#111;border-radius:18px;box-shadow:0 14px 30px rgba(0,0,0,.45)}}
.tc-n{{font-size:22px;font-weight:600;color:#EE6F26;letter-spacing:.06em}}.tc-t{{font-family:'Space Grotesk';font-weight:700;font-size:32px;margin-top:4px}}.tc-d{{font-size:22px;color:#666;margin-top:4px}}
.tcard.solo{{top:470px;left:110px}}
.chip{{position:absolute;display:flex;gap:14px;align-items:center;padding:20px 30px;border-radius:999px;background:rgba(238,111,38,.14);border:2px solid {OR};font-family:'Space Grotesk';font-weight:700;font-size:38px}}
.qmark{{position:absolute;left:0;right:0;top:-40px;text-align:center;font-family:'Space Grotesk';font-weight:700;font-size:520px;color:{OR}}}
.offer{{position:absolute;top:90px;width:330px;padding:30px;border-radius:20px;background:#F4F1EA;color:#111}}
.o1{{left:40px}}.o2{{right:40px;background:#E9EEF4}}
.of-h{{font-family:'Space Grotesk';font-weight:700;font-size:36px;margin-bottom:18px}}
.of-r{{display:flex;flex-direction:column;border-top:1.5px solid rgba(0,0,0,.1);padding:12px 0}}.of-r i{{font-style:normal;font-size:22px;color:#777}}.of-r b{{font-size:30px;font-weight:600}}
.neq{{position:absolute;left:330px;top:250px;width:120px;height:120px;border-radius:50%;background:#E5484D;color:#fff;font-size:90px;line-height:112px;text-align:center;font-weight:700;box-shadow:0 0 40px rgba(229,72,77,.6)}}
.flag{{position:absolute;left:0;right:0;bottom:46px;text-align:center}}
.flag{{font-family:'Space Grotesk';font-weight:700;font-size:40px;color:#FFB4B6}}
#rev{{position:absolute;left:0;right:0;top:440px;text-align:center;opacity:0}}
.rv-t{{font-family:'Space Grotesk';font-weight:700;font-size:96px;line-height:1.05;color:{INK};text-shadow:0 0 40px rgba(238,111,38,.7)}}
.rv-s{{font-size:36px;color:#ddd;margin-top:40px}}.rv-l{{display:block;margin:20px auto 0;height:76px}}
.cats{{padding:20px 30px;display:flex;flex-direction:column;gap:18px}}
.cat{{display:flex;gap:20px;align-items:center;padding:24px 28px;border-radius:20px;background:rgba(255,255,255,.04);border:1.5px solid rgba(255,255,255,.08);font-family:'Space Grotesk';font-weight:600;font-size:36px}}
.cat span{{flex:1}}.cat em{{font-style:normal;min-width:64px;height:64px;border-radius:50%;background:{OR};color:#0A0A0A;text-align:center;line-height:64px;font-weight:700;font-size:34px}}
.fly{{position:absolute;left:0;top:0;padding:14px 24px;border-radius:14px;background:#F4F1EA;color:#111;font-family:'Space Grotesk';font-weight:700;font-size:32px;opacity:0;box-shadow:0 10px 26px rgba(0,0,0,.5)}}
.sfs{{padding:16px 36px}}
.sf{{display:flex;align-items:center;gap:16px;padding:24px 0;border-bottom:1.5px solid rgba(255,255,255,.08)}}
.sf i{{font-style:normal;width:170px;font-size:28px;color:#aaa}}.sf b{{flex:1;font-size:32px;font-weight:600}}.sf .ok{{display:flex}}
.tag{{background:rgba(238,111,38,.2);color:{OR2};padding:6px 16px;border-radius:999px;font-size:28px}}
.onep{{position:absolute;right:30px;bottom:26px;padding:12px 26px;border:3px solid {OR};color:{OR};border-radius:14px;font-family:'Space Grotesk';font-weight:700;font-size:34px;opacity:0}}
.tcard.dc{{top:60px;left:110px}}
.btns{{position:absolute;top:290px;left:110px;right:110px;display:flex;gap:24px}}
.btn{{flex:1;text-align:center;padding:26px 0;border-radius:20px;font-family:'Space Grotesk';font-weight:700;font-size:40px}}
.btn.no{{background:rgba(255,255,255,.06);color:#999}}.btn.yes{{background:{OR};color:#0A0A0A}}
.arrow{{position:absolute;left:388px;top:290px;width:4px;height:200px;background:linear-gradient({OR},{OR2})}}
.team{{position:absolute;left:110px;right:110px;top:530px;display:flex;gap:18px;align-items:center;padding:28px 30px;border-radius:22px;border:2px solid #34D399;background:rgba(52,211,153,.08);font-family:'Space Grotesk';font-weight:600;font-size:34px;opacity:0}}
.team span{{flex:1}}.team em{{font-style:normal;color:#34D399;font-weight:700}}
.cur{{position:absolute;left:0;top:0;width:54px;height:54px;opacity:0}}
#cta{{position:absolute;left:0;right:0;top:560px;text-align:center;opacity:0}}
.pill{{display:inline-block;padding:40px 70px;border-radius:999px;background:{OR};color:#0A0A0A;font-family:'Space Grotesk';font-weight:700;font-size:58px;box-shadow:0 0 70px rgba(238,111,38,.55)}}
.url{{margin-top:40px;font-family:'Space Grotesk';font-weight:600;font-size:48px;color:{INK}}}
#endc{{position:absolute;left:0;right:0;top:600px;text-align:center}}
.e2b{{width:520px;opacity:0}}.ex{{font-family:'Space Grotesk';font-weight:700;font-size:64px;margin-top:30px;opacity:0}}
.ep{{font-size:32px;color:#aaa;margin-top:60px;opacity:0}}.el{{height:72px;margin-top:14px;opacity:0}}
"""

html = f"""<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<title>2B Tender Classifier</title>
<script src="assets/vendor/gsap.min.js"></script>
<style>{CSS}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
{ROOM}
{chr(10).join(f'<div class="clip sc" id="sc_{k}" data-start="{warp(T[k][0])}" data-duration="{round(warp(T[k][1])-warp(T[k][0]),3)}" data-track-index="1" style="position:absolute;inset:0">' + ''.join(SCN.get(k, [])) + '</div>' for k in T)}
</div>
<script>
const tl = gsap.timeline({{paused:true}});
{chr(10).join(JS)}
{{const INS={json.dumps(sorted(INS,reverse=True))};for(const [p,d] of INS){{for(const c of tl.getChildren(false,true,true)){{if(c.startTime()>=p-1e-6)c.startTime(c.startTime()+d);}}}}}}
tl.set({{}},{{}},{DUR});
window.__timelines = window.__timelines || {{}};
window.__timelines['main'] = tl;
tl.seek(0);
</script>
</body></html>"""
Path("index.html").write_text(html)
Path("timeline.json").write_text(json.dumps({"duration": DUR, "events": sorted(EVENTS, key=lambda e: e["t"])}, indent=1, ensure_ascii=False))
print(f"[build] index.html: {sum(map(len,SCN.values()))} layers, {len(JS)} timeline calls, {len(EVENTS)} events, {DUR}s")
