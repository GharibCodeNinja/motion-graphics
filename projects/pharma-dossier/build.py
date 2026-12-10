"""Pharma Dossier Agent (EDA registration / re-registration), 9:16, top-down desk style, generic (no company). Timed to the Egyptian Arabic VO."""
import json, random
from pathlib import Path
from icons import P

W, H = 1080, 1920
BG, DESK, MINT, MINT2, INK, CORAL, AMB, MUTE = "#061716", "#0C2624", "#2EE6A6", "#9AF5D6", "#F2F7F6", "#FF6B6B", "#FFC857", "#8FB3AE"
JS, EVENTS, SCN = [], [], {}
def add(k, h): SCN.setdefault(k, []).append(h)
def js(s): JS.append(s)
def ev(t, kind, label, sound): EVENTS.append({"t": round(t, 3), "kind": kind, "label": label, "sound": sound})
def ic(name, size=40, color=MINT, sw=1.8):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:{sw};stroke-linecap:round;stroke-linejoin:round;flex:none">{P[name]}</svg>'

KEYS = ["start", "pages", "day3", "day4", "day6", "products", "returned", "notfault", "reveal", "checks", "missing", "deadlines", "drafts", "weeks", "fewer", "cta", "end"]
VLEN = [4.86, 3.30, 3.22, 3.33, 3.36, 3.05, 3.97, 2.81, 6.75, 3.95, 3.02, 3.02, 4.02, 2.50, 3.08, 3.40, 2.57]
T, VO = {}, []
t = 0.0
for k, d in zip(KEYS, VLEN):
    a = t
    lead = 0.9 if k == "reveal" else (0.15 if k == "start" else 0.1)
    v = a + lead
    b = v + d + (1.2 if k == "end" else 0.45)
    T[k] = (round(a, 2), round(b, 2)); VO.append(round(v, 2)); t = b
DUR = round(t, 2)
def vo(k): return VO[KEYS.index(k)]
def A(k): return T[k][0]

CAP = {"start": ("Sunday, 9 AM.", "The team starts a new dossier."), "pages": ("Hundreds of pages,", "dozens of documents."),
       "day3": ("Days 1 to 3:", "checking every page by hand."), "day4": ("Day 4:", "which guideline version applies?"),
       "day6": ("Day 6:", "still chasing missing papers."), "products": ("And it's not one product.", "Each has its own deadline."),
       "returned": ("Two weeks later:", "one paper missing, file returned."), "notfault": ("Not your fault.", "That's a lot of work by hand."),
       "reveal": ("Meet your new teammate:", "an AI agent for registration dossiers."), "checks": ("It checks the whole dossier", "against the latest EDA requirements."),
       "missing": ("It flags what's missing", "in minutes, not days."), "deadlines": ("It tracks every deadline", "for every product."),
       "drafts": ("It drafts the standard sections.", "Your team reviews and approves."), "weeks": ("Weeks of work,", "done in days."),
       "fewer": ("Fewer returned files.", "No missed deadlines."), "cta": ("See it on your own dossiers", "with a Lyzr test drive.")}
for k, (l1, l2) in CAP.items():
    a, b = T[k]; v = vo(k); d = VLEN[KEYS.index(k)]
    t1 = max(v + 0.05, 0.001); t2 = round(v + d * 0.5, 2)
    add(k, f'<div class="cap" id="cap_{k}"><div class="c1">{l1}</div><div class="c2">{l2}</div></div>')
    js(f"tl.set('#cap_{k}',{{opacity:1}},{a});tl.fromTo('#cap_{k} .c1',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out',immediateRender:false}},{t1});"
       f"tl.fromTo('#cap_{k} .c2',{{opacity:0,y:30,filter:'blur(10px)'}},{{opacity:1,y:0,filter:'blur(0px)',duration:.45,ease:'power3.out',immediateRender:false}},{t2});"
       f"tl.to('#cap_{k}',{{opacity:0,duration:.25}},{b-0.25});")
    ev(t1, "text", l1, "whoosh_s"); ev(t2, "text", l2, "pop")
js("tl.set('#cap_start .c1',{opacity:1,y:0,filter:'blur(0px)'},0);tl.set('#cap_start .c2',{opacity:0},0);")

def enter(sel, t0, frm="{opacity:0,y:40}", to="{opacity:1,y:0,duration:.45,ease:'power3.out'}"):
    js(f"tl.fromTo('{sel}',{frm},{to[:-1]},immediateRender:false}},{t0});")
def leave(k, sel):
    js(f"tl.to('{sel}',{{opacity:0,duration:.25}},{T[k][1]-0.28});")

# ------------------------------------------------------------------ desk (persistent) + papers
def lines(n, seed=0):
    return "".join(f'<div class="ln" style="width:{100-((i+seed)*13)%40}%"></div>' for i in range(n))
random.seed(5)
DOCS = ["Stability study", "Certificate of analysis", "GMP certificate", "Pricing file", "Package leaflet", "Bioequivalence", "Labels &amp; artwork",
        "Manufacturer license", "Specifications", "Batch records", "Free sale cert.", "PV plan"]
docs = "".join(f'<div class="sp" id="dp{i}" style="left:{random.randint(-30,760)}px;top:{random.randint(60,860)}px;--r:{random.randint(-30,30)}deg"><div class="paper" style="position:relative;width:{random.randint(240,320)}px;height:{random.randint(300,380)}px;transform:rotate(var(--r))"><div class="pt">{t}</div>{lines(8,i)}</div></div>' for i, t in enumerate(DOCS))
binder = f'<div class="paper" id="binder" style="left:300px;top:330px;width:440px;height:580px;background:#E8F0EE;border-left:26px solid #0F5C55;transform:rotate(-6deg)"><div class="pt" style="font-size:22px">REGISTRATION DOSSIER</div><div style="font-family:SG;font-size:40px;margin-top:10px">Product X 500 mg</div><div style="font-size:20px;color:#5b6d6b;margin-top:6px">Modules 1–5 · CTD format</div>{lines(12)}<div class="stampr" id="stampr">RETURNED<br><span>Incomplete file</span></div></div>'
mug = '<div id="mug" style="position:absolute;left:110px;top:240px;width:150px;height:150px;border-radius:50%;background:#2a1a12;border:14px solid #ddd;box-shadow:0 20px 40px rgba(0,0,0,.5)"></div>'
cal = f'<div class="paper" id="cal" style="left:720px;top:170px;width:270px;height:290px;transform:rotate(8deg);text-align:center;padding:0;overflow:hidden"><div style="background:#0F5C55;color:#fff;font-family:SG;font-size:28px;padding:14px">DAY</div><div id="calday" style="font-family:SG;font-size:120px;line-height:1.2;color:#1b2b2a">1</div><div style="font-family:SG;font-size:30px;color:#0F5C55">of the file</div></div>'
glass = f'<div id="glass"><div class="gl"></div><div class="gh"></div></div>'
DESKL = (f'<div class="clip" id="sc_desk" data-start="0" data-duration="{DUR}" data-track-index="0" style="position:absolute;inset:0"><div id="deskw"><div class="desk"></div>'
         f'<div class="scene" id="scene">{mug}{docs}{binder}{cal}{glass}</div></div><div class="beam" id="beam"></div><div class="vig"></div></div>')

# HUD: time spent (before section)
HUD = (f'<div class="clip" id="sc_hud" data-start="{A("start")}" data-duration="{round(T["notfault"][0]-A("start"),2)}" data-track-index="2" style="position:absolute;inset:0">'
       f'<div id="hud">{ic("clock",34,AMB,2.2)}<span>Time spent</span><b id="hudv">0 h</b></div></div>')
js("tl.fromTo('#hud',{opacity:0,y:-20},{opacity:1,y:0,duration:.4,immediateRender:false},0.6);")
hrs = [(A("pages"), 2), (A("day3"), 6), (A("day3") + 1.2, 14), (A("day3") + 2.4, 24), (A("day4"), 30), (A("day6"), 46), (A("products"), 52), (A("returned"), 80), (A("returned") + 1.5, 112)]
for tt, h in hrs: js(f"tl.set('#hudv',{{textContent:'{h} h'}},{tt:.2f});")
js(f"tl.to('#hud',{{borderColor:'{CORAL}',color:'{CORAL}',duration:.3}},{A('returned')});tl.to('#hud',{{opacity:0,duration:.3}},{T['returned'][1]-0.3});")
days = [(A("start"), "1"), (A("day3") + 1.0, "2"), (A("day3") + 2.0, "3"), (A("day4"), "4"), (A("day6"), "6"), (A("returned"), "14")]
for tt, d in days: js(f"tl.set('#calday',{{textContent:'{d}'}},{tt:.2f});tl.fromTo('#cal',{{scale:1.12}},{{scale:1,duration:.3,immediateRender:false}},{tt:.2f});")

# camera on the desk
def cam(t0, x, y, s, d=1.0, ease="sine.inOut"):
    js(f"tl.to('#deskw',{{x:{x},y:{y},scale:{s},duration:{d},ease:'{ease}'}},{t0});")
js("tl.set('#deskw',{x:0,y:60,scale:1.15},0);")
cam(0, 0, 0, 1.0, 4.5)
js("tl.set('.sp',{opacity:0},0);tl.fromTo('#binder',{opacity:0,y:-200,rotation:-20},{opacity:1,y:0,rotation:-6,duration:.7,ease:'power3.out',immediateRender:false},0.3);")
js("tl.fromTo('#cal',{opacity:0,scale:.6},{opacity:1,scale:1,duration:.4,ease:'back.out(2)',immediateRender:false},1.0);")
# pages: papers rain onto the desk
for i in range(len(DOCS)):
    js(f"tl.fromTo('#dp{i}',{{opacity:0,y:-300,scale:1.4}},{{opacity:1,y:0,scale:1,duration:.35,ease:'power2.out',immediateRender:false}},{A('pages')+0.1+i*0.18:.2f});")
ev(A("pages") + 0.1, "drop", "papers", "whoosh_m")
cam(A("pages"), 0, 20, 1.05, 2.5)
# day 1-3: magnifier sweeping over papers
js(f"tl.fromTo('#glass',{{opacity:0,x:120,y:300}},{{opacity:1,x:120,y:300,duration:.3,immediateRender:false}},{A('day3')});"
   f"tl.to('#glass',{{keyframes:[{{x:600,y:200,duration:.8}},{{x:300,y:600,duration:.8}},{{x:700,y:700,duration:.8}}],ease:'sine.inOut'}},{A('day3')+0.3});"
   f"tl.to('#glass',{{opacity:0,duration:.3}},{T['day3'][1]-0.3});")
cam(A("day3"), 0, 40, 1.12, 3.0)
# dim desk for overlay scenes
def dim(t0, on=True, d=.45):
    js(f"tl.to('#deskw',{{filter:'{'blur(8px) brightness(0.45)' if on else 'blur(0px) brightness(1)'}',duration:{d}}},{t0});")
dim(A("day4") - 0.1)
# day 4: guideline versions
vers = [("Guideline v5", "2024"), ("Guideline v6", "2025"), ("Guideline v7", "2026")]
add("day4", '<div id="vers">' + "".join(f'<div class="ver" id="vr{i}" style="--i:{i}"><b>{a}</b><i>{y}</i></div>' for i, (a, y) in enumerate(vers)) + '<div id="qm">?</div></div>')
for i in range(3):
    js(f"tl.fromTo('#vr{i}',{{opacity:0,x:-120}},{{opacity:1,x:0,duration:.35,ease:'power3.out',immediateRender:false}},{A('day4')+0.2+i*0.35:.2f});")
js(f"tl.fromTo('#qm',{{opacity:0,scale:.3}},{{opacity:1,scale:1,duration:.4,ease:'back.out(2)',immediateRender:false}},{A('day4')+1.4});")
leave("day4", "#vers")
# day 6: waiting for missing papers
add("day6", f'<div id="chase"><div class="ch-h">{ic("mail",34,AMB,2)}<span>Missing documents</span></div>'
            + "".join(f'<div class="chr" id="chr{i}"><span>{t}</span><em>{s}</em></div>' for i, (t, s) in enumerate([("Stability study (latest)", "Waiting for reply"), ("GMP certificate (renewed)", "Requested 3 days ago"), ("Pricing file", "Not started")])) + '</div>')
enter("#chase", A("day6") + 0.05)
for i in range(3): js(f"tl.fromTo('#chr{i}',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.3,immediateRender:false}},{A('day6')+0.4+i*0.35:.2f});")
leave("day6", "#chase")
# products: manual deadline sheet
prods = [("Product X 500 mg", "Re-registration", "10 days", CORAL), ("Product Y syrup", "New registration", "24 days", AMB), ("Product Z cream", "Variation", "41 days", AMB), ("Product W 20 mg", "Re-registration", "63 days", MUTE), ("Product V inj.", "Pricing update", "90 days", MUTE)]
def prow(i, a, b, d, c, pre): return f'<div class="prw" id="{pre}{i}"><div style="flex:1"><b>{a}</b><i>{b}</i></div><span class="chip" style="background:{c}22;border:2px solid {c};color:{c}">{d}</span></div>'
add("products", '<div class="sheet" id="sheet"><div class="sh-h">Deadlines.xlsx <span>· updated by hand</span></div>' + "".join(prow(i, *p, "pm") for i, p in enumerate(prods)) + '</div>')
enter("#sheet", A("products") + 0.05, "{opacity:0,rotation:-4,y:60}", "{opacity:1,rotation:-2,y:0,duration:.45,ease:'power3.out'}")
for i in range(5): js(f"tl.fromTo('#pm{i}',{{opacity:0}},{{opacity:1,duration:.2,immediateRender:false}},{A('products')+0.3+i*0.25:.2f});")
leave("products", "#sheet")
dim(A("returned") - 0.1, False)
# returned: stamp on binder
cam(A("returned"), 0, 40, 1.3, 0.8, "power2.inOut")
js(f"tl.set('.sp',{{opacity:.25}},{A('returned')});")
js(f"tl.fromTo('#stampr',{{opacity:0,scale:2.6,rotation:-30}},{{opacity:1,scale:1,rotation:-14,duration:.3,ease:'power4.in',immediateRender:false}},{vo('returned')+2.6});"
   f"tl.fromTo('#deskw',{{x:-8}},{{x:8,duration:.05,yoyo:true,repeat:5,immediateRender:false}},{vo('returned')+2.9});")
ev(vo("returned") + 2.9, "error", "returned", "thud")
# not your fault: dark desk
js(f"tl.to('#deskw',{{filter:'brightness(0.35)',duration:.6}},{A('notfault')});")
cam(A("notfault"), 0, 80, 1.25, 2.6)
# reveal: mint scan beam, everything tidies up
k = "reveal"; a = A(k)
js(f"tl.to('#deskw',{{filter:'brightness(1)',duration:.5}},{a});tl.set('#stampr',{{opacity:0}},{a});")
js(f"tl.fromTo('#beam',{{opacity:1,y:-700}},{{opacity:1,y:700,duration:1.1,ease:'power2.inOut',immediateRender:false}},{a+0.05});tl.to('#beam',{{opacity:0,duration:.2}},{a+1.15});")
ev(a + 0.05, "reveal", "scan beam", "riser")
for i in range(len(DOCS)):
    js(f"tl.to('#dp{i}',{{opacity:1,left:{60+(i%4)*240},top:{40+(i//4)*260},'--r':'0deg',duration:.6,ease:'power3.inOut'}},{a+0.3+i*0.03:.2f});")
js(f"tl.to('#binder',{{opacity:0,duration:.3}},{a+0.2});")
cam(a + 0.2, 0, 0, 1.0, 0.8)
dim(vo(k) + 0.5)
add(k, f'<div id="rev"><div class="rv-i">{ic("doc",80,MINT,1.6)}</div><div class="rv-t">Dossier Agent</div><div class="rv-s">built by PIS on <img src="assets/images/lyzr-official-white.png"/></div></div>')
enter("#rev", vo(k) + 0.6, "{opacity:0,scale:.7,filter:'blur(16px)'}", "{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'power3.out'}")
ev(vo(k) + 0.6, "reveal", "title", "impact")
leave(k, "#rev")
# checks + missing (one card across two scenes)
chk = [("Module 1 · admin forms", 1), ("Certificate of analysis", 1), ("Stability study (latest)", 0), ("GMP certificate", 1), ("Package leaflet (AR/EN)", 1), ("Pricing file", 0)]
rows = "".join(f'<div class="ckr" id="ck{i}"><span class="ckd" id="ckd{i}">…</span><span style="flex:1">{t}</span><span class="cks" id="cks{i}"></span></div>' for i, (t, ok) in enumerate(chk))
CK = (f'<div class="clip" id="sc_check" data-start="{A("checks")}" data-duration="{round(T["missing"][1]-A("checks"),2)}" data-track-index="3" style="position:absolute;inset:0">'
      f'<div class="card" id="ckc"><div class="cardh"><span>Dossier check · Product X</span><b id="ckn" style="color:{MINT}">0 / 6</b></div><div class="sub">Checked against the latest EDA requirements</div>{rows}'
      f'<div class="tcmp" id="tcmp"><div><i>By hand</i><b style="color:{CORAL}">6 days</b></div><div><i>With the agent</i><b style="color:{MINT}">4 minutes</b></div></div></div></div>')
enter("#ckc", A("checks") + 0.05, "{opacity:0,y:60,rotationX:20}", "{opacity:1,y:0,rotationX:0,duration:.5,ease:'power3.out'}")
n = 0
for i, (tt, ok) in enumerate(chk):
    t0 = A("checks") + 0.5 + i * 0.4
    if ok: n += 1
    col = MINT if ok else CORAL
    js(f"tl.set('#ckd{i}',{{textContent:'{'✓' if ok else '!'}',backgroundColor:'{col}',color:'#062'}},{t0:.2f});tl.set('#cks{i}',{{textContent:'{'OK' if ok else 'Missing'}',color:'{col}'}},{t0:.2f});tl.set('#ckn',{{textContent:'{n} / 6'}},{t0:.2f});")
    ev(t0, "tick", tt, "tick" if ok else "buzz")
for i in (2, 5):
    js(f"tl.fromTo('#ck{i}',{{backgroundColor:'rgba(255,107,107,0)'}},{{backgroundColor:'rgba(255,107,107,.18)',duration:.3,immediateRender:false}},{A('missing')+0.2});")
js(f"tl.fromTo('#tcmp',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.4,immediateRender:false}},{vo('missing')+1.2});")
js(f"tl.to('#ckc',{{opacity:0,duration:.25}},{T['missing'][1]-0.28});")
# deadlines: agent tracker
dl = [("Product X 500 mg", "Re-registration", "10 days", CORAL), ("Product Y syrup", "New registration", "24 days", AMB), ("Product Z cream", "Variation", "41 days", MINT), ("Product W 20 mg", "Re-registration", "63 days", MINT), ("Product V inj.", "Pricing update", "90 days", MINT)]
add("deadlines", f'<div class="card" id="dlc"><div class="cardh"><span>Deadline tracker</span><b style="color:{MINT}">5 products</b></div>' + "".join(prow(i, *p, "dl") for i, p in enumerate(dl))
    + f'<div class="alert" id="dla"><b style="color:{CORAL}">This week:</b> submit Product X (2 items left).</div></div>')
enter("#dlc", A("deadlines") + 0.05, "{opacity:0,y:60,rotationX:20}", "{opacity:1,y:0,rotationX:8,duration:.5,ease:'power3.out'}")
for i in range(5): js(f"tl.fromTo('#dl{i}',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.25,immediateRender:false}},{A('deadlines')+0.3+i*0.18:.2f});")
js(f"tl.fromTo('#dla',{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:.3,ease:'back.out(2)',immediateRender:false}},{A('deadlines')+1.4});")
leave("deadlines", "#dlc")
# drafts: section being written + review
txt = ["Product name and strength", "Qualitative and quantitative composition", "Pharmaceutical form", "Storage conditions", "Shelf life"]
add("drafts", f'<div class="card" id="drc"><div class="cardh"><span>Module 1 · draft</span><b class="dtag">DRAFT · for review</b></div>'
    + "".join(f'<div class="drl" id="drl{i}"><b>{t}</b>{lines(1,i)}</div>' for i, t in enumerate(txt))
    + f'<div class="appr" id="appr">{ic("user",30,"#062",2.4)}<span>Approved by regulatory team</span></div></div>')
enter("#drc", A("drafts") + 0.05, "{opacity:0,y:60}", "{opacity:1,y:0,duration:.45,ease:'power3.out'}")
for i in range(5): js(f"tl.fromTo('#drl{i}',{{opacity:0,clipPath:'inset(0 100% 0 0)'}},{{opacity:1,clipPath:'inset(0 0% 0 0)',duration:.35,ease:'none',immediateRender:false}},{A('drafts')+0.3+i*0.3:.2f});")
js(f"tl.fromTo('#appr',{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2)',immediateRender:false}},{vo('drafts')+2.2});")
ev(vo("drafts") + 2.2, "success", "approved", "chime")
leave("drafts", "#drc")
# weeks -> days
add("weeks", f'<div id="wk"><div class="wk-a" id="wka">Weeks</div><div class="wk-r">{ic("flow",70,MINT,2)}</div><div class="wk-b" id="wkb">Days</div></div>')
js(f"tl.fromTo('#wka',{{opacity:0,x:-120}},{{opacity:1,x:0,duration:.4,immediateRender:false}},{A('weeks')+0.1});tl.to('#wka',{{opacity:.35,duration:.3}},{A('weeks')+0.9});"
   f"tl.fromTo('#wk .wk-r',{{opacity:0}},{{opacity:1,duration:.3,immediateRender:false}},{A('weeks')+0.7});tl.fromTo('#wkb',{{opacity:0,scale:1.5}},{{opacity:1,scale:1,duration:.4,ease:'back.out(2)',immediateRender:false}},{A('weeks')+0.9});")
leave("weeks", "#wk")
# fewer
add("fewer", f'<div id="fw"><div class="fwc" id="fw0">{ic("doc",60,MINT,2)}<b>Fewer</b><i>returned files</i></div><div class="fwc" id="fw1">{ic("clock",60,MINT,2)}<b>0</b><i>missed deadlines</i></div></div>')
for i in range(2): js(f"tl.fromTo('#fw{i}',{{opacity:0,y:60}},{{opacity:1,y:0,duration:.4,ease:'back.out(1.6)',immediateRender:false}},{A('fewer')+0.15+i*0.9:.2f});")
leave("fewer", "#fw")
js(f"tl.to('#deskw',{{opacity:.2,duration:.6}},{A('cta')});tl.to('#deskw',{{opacity:0,duration:.5}},{A('end')});")
# CTA + end
add("cta", f'<div id="cta"><div class="pill" id="pill">Book a Lyzr test drive</div><div class="url">pis-it.com</div></div>')
js(f"tl.fromTo('#cta',{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:.5,ease:'back.out(1.6)',immediateRender:false}},{A('cta')+0.1});tl.to('#pill',{{scale:1.06,duration:.45,yoyo:true,repeat:3,ease:'sine.inOut'}},{A('cta')+0.8});")
leave("cta", "#cta")
add("end", f'<div id="endc"><div class="pis">PIS</div><div class="ep">powered by</div><img src="assets/images/lyzr-official-white.png" class="el"/></div>')
js(f"tl.fromTo('#endc .pis',{{opacity:0,scale:.6,filter:'blur(12px)'}},{{opacity:1,scale:1,filter:'blur(0px)',duration:.6,ease:'power3.out',immediateRender:false}},{A('end')+0.1});"
   f"tl.fromTo(['#endc .ep','#endc .el'],{{opacity:0,y:20}},{{opacity:1,y:0,duration:.4,stagger:.1,immediateRender:false}},{A('end')+0.9});")
ev(A("end") + 0.1, "end", "PIS", "impact")

SG = "font-family:SG;font-weight:700"
CSS = f"""
@font-face{{font-family:SG;src:url(assets/fonts/space-grotesk-latin-700-normal.woff2);font-weight:700}}
@font-face{{font-family:IN;src:url(assets/fonts/Inter-SemiBold.otf);font-weight:600}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{BG}}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{BG};font-family:IN;color:{INK};perspective:1400px}}
#deskw{{position:absolute;inset:0;transform-origin:540px 700px}}
.desk{{position:absolute;left:-200px;right:-200px;top:120px;height:1300px;background:radial-gradient(700px 500px at 50% 45%,#12403B,{DESK} 70%);transform:perspective(1600px) rotateX(28deg);transform-origin:50% 100%;border-radius:40px}}
.scene{{position:absolute;left:0;right:0;top:150px;height:1180px;transform:perspective(1600px) rotateX(28deg);transform-origin:50% 100%}}
.paper{{position:absolute;background:#F4F7F6;color:#1b2b2a;border-radius:10px;box-shadow:0 30px 50px rgba(0,0,0,.55);padding:26px}}
.sp{{position:absolute}}
.pt{{{SG};font-size:20px;color:#0F5C55}}.ln{{height:10px;background:#cdd8d6;border-radius:5px;margin:12px 0}}
.stampr{{position:absolute;left:30px;right:30px;top:200px;padding:16px 0;border:10px solid {CORAL};border-radius:18px;color:{CORAL};{SG};font-size:64px;text-align:center;line-height:1;background:rgba(244,247,246,.9);opacity:0}}.stampr span{{font-size:28px}}
#glass{{position:absolute;left:0;top:0;opacity:0}}.gl{{width:200px;height:200px;border-radius:50%;border:16px solid #2b2b2b;background:rgba(200,240,230,.25);box-shadow:0 20px 40px rgba(0,0,0,.5)}}.gh{{position:absolute;left:170px;top:170px;width:120px;height:30px;border-radius:15px;background:#2b2b2b;transform:rotate(45deg);transform-origin:0 50%}}
.beam{{position:absolute;left:-100px;right:-100px;top:900px;height:16px;background:linear-gradient(90deg,transparent,{MINT},transparent);box-shadow:0 0 60px {MINT},0 0 120px {MINT};opacity:0}}
.vig{{position:absolute;inset:0;background:radial-gradient(1200px 1500px at 50% 40%,transparent 55%,#000 100%)}}
#hud{{position:absolute;right:60px;top:90px;display:flex;gap:12px;align-items:center;padding:14px 24px;border-radius:999px;background:rgba(6,23,22,.9);border:3px solid {AMB};color:{AMB};{SG};font-size:30px;opacity:0}}#hud span{{font-size:24px;color:{MUTE}}}#hud b{{font-size:38px}}
.cap{{position:absolute;left:50px;right:50px;top:1430px;text-align:center;opacity:0;text-shadow:0 4px 24px #000,0 0 40px #000}}
.c1{{{SG};font-size:56px;line-height:1.1}}.c2{{{SG};font-size:52px;line-height:1.15;color:{MINT};margin-top:10px}}
#vers{{position:absolute;left:120px;right:120px;top:340px;height:700px}}
.ver{{position:absolute;left:calc(var(--i)*60px);top:calc(var(--i)*150px);width:620px;padding:34px;border-radius:24px;background:#F4F7F6;color:#1b2b2a;box-shadow:0 20px 40px rgba(0,0,0,.5);opacity:0}}.ver b{{display:block;{SG};font-size:46px}}.ver i{{font-style:normal;font-size:28px;color:#5b6d6b}}
#qm{{position:absolute;right:-20px;top:-40px;width:160px;height:160px;border-radius:50%;background:{AMB};color:#1b1b1b;{SG};font-size:120px;line-height:160px;text-align:center;opacity:0}}
#chase,#sheet,.card{{position:absolute;left:80px;right:80px;top:280px;padding:40px;border-radius:32px;opacity:0}}
#chase{{background:rgba(6,23,22,.94);border:2px solid {AMB}}}.ch-h{{display:flex;gap:14px;align-items:center;{SG};font-size:40px;margin-bottom:10px}}
.chr{{display:flex;justify-content:space-between;align-items:center;padding:26px 0;border-top:1.5px solid #1f4744;font-size:32px}}.chr em{{font-style:normal;font-size:26px;color:{AMB}}}
#sheet{{background:#F4F7F6;color:#1b2b2a}}.sh-h{{{SG};font-size:38px;margin-bottom:10px}}.sh-h span{{font-size:24px;color:#5b6d6b}}
#sheet .prw{{border-top:1.5px solid #cdd8d6}}#sheet .prw i{{color:#5b6d6b}}
.prw{{display:flex;align-items:center;gap:16px;padding:22px 0;border-top:1.5px solid #1f4744}}.prw b{{display:block;{SG};font-size:34px}}.prw i{{font-style:normal;font-size:24px;color:{MUTE}}}
.chip{{padding:10px 22px;border-radius:999px;{SG};font-size:30px}}
.card{{background:rgba(9,32,30,.95);border:2px solid {MINT};box-shadow:0 0 80px {MINT}26}}
.cardh{{display:flex;justify-content:space-between;align-items:center;{SG};font-size:40px;padding-bottom:10px}}.sub{{font-size:24px;color:{MUTE};margin-bottom:12px}}
.ckr{{display:flex;align-items:center;gap:18px;padding:18px 10px;border-top:1.5px solid #1f4744;font-size:32px;border-radius:10px}}
.ckd{{width:48px;height:48px;border-radius:50%;display:flex;align-items:center;justify-content:center;{SG};font-size:28px;background:#1f4744;color:{MUTE}}}.cks{{{SG};font-size:26px}}
.tcmp{{display:flex;gap:20px;margin-top:24px;opacity:0}}.tcmp div{{flex:1;padding:20px;border-radius:20px;background:#0F2E2B;text-align:center}}.tcmp i{{display:block;font-style:normal;font-size:24px;color:{MUTE}}}.tcmp b{{{SG};font-size:50px}}
.alert{{margin-top:22px;padding:20px 24px;border-radius:18px;background:{CORAL}22;border:2px solid {CORAL};font-size:28px;opacity:0}}.alert b{{{SG}}}
.dtag{{font-size:22px;padding:8px 16px;border-radius:10px;background:{AMB};color:#1b1b1b}}
.drl{{padding:20px 0;border-top:1.5px solid #1f4744}}.drl b{{display:block;{SG};font-size:30px;margin-bottom:4px}}.drl .ln{{background:#24524d}}
.appr{{display:inline-flex;gap:12px;align-items:center;margin-top:24px;padding:14px 28px;border-radius:999px;background:{MINT};color:#062;{SG};font-size:32px;opacity:0}}
#rev{{position:absolute;left:0;right:0;top:470px;text-align:center;opacity:0}}.rv-i{{display:inline-flex;padding:30px;border-radius:40px;border:3px solid {MINT};box-shadow:0 0 60px {MINT}66;background:{BG}}}
.rv-t{{{SG};font-size:110px;margin-top:30px;text-shadow:0 0 40px {MINT}aa}}.rv-s{{font-size:36px;color:#cfe;margin-top:20px}}.rv-s img{{height:44px;vertical-align:middle;margin-left:10px}}
#wk{{position:absolute;left:0;right:0;top:420px;text-align:center;{SG}}}.wk-a{{font-size:170px;color:{CORAL};text-decoration:line-through;text-decoration-thickness:10px;opacity:0}}.wk-r{{margin:10px 0;transform:rotate(90deg);display:inline-block;opacity:0}}.wk-b{{font-size:220px;color:{MINT};text-shadow:0 0 60px {MINT}88;opacity:0}}
#fw{{position:absolute;left:80px;right:80px;top:380px;display:flex;flex-direction:column;gap:40px}}
.fwc{{display:flex;flex-direction:column;align-items:center;padding:44px;border-radius:34px;border:3px solid {MINT};background:#0B2422;opacity:0}}.fwc b{{{SG};font-size:110px;color:{MINT};line-height:1.1}}.fwc i{{font-style:normal;font-size:40px}}
#cta{{position:absolute;left:0;right:0;top:620px;text-align:center;opacity:0}}
.pill{{display:inline-block;padding:40px 64px;border-radius:999px;background:{MINT};color:#062;{SG};font-size:54px;box-shadow:0 0 70px {MINT}88}}
.url{{margin-top:40px;{SG};font-size:48px}}
#endc{{position:absolute;left:0;right:0;top:640px;text-align:center}}.pis{{{SG};font-size:200px;letter-spacing:12px;color:{INK};text-shadow:0 0 50px {MINT}66;opacity:0}}
.ep{{font-size:34px;color:{MUTE};margin-top:40px;opacity:0}}.el{{height:76px;margin-top:14px;opacity:0}}
"""
html = f"""<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<title>Dossier Agent</title>
<script src="assets/vendor/gsap.min.js"></script>
<style>{CSS}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
{DESKL}
{HUD}
{CK}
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
print(f"[build] {DUR}s vo={VO}")
