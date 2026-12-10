"""Real estate Installment Collections Agent, 9:16, top-down desk style (navy/gold), generic. Timed to the Egyptian Arabic VO."""
import json
from pathlib import Path
from icons import P

W, H = 1080, 1920
BG, DESK, GOLD, GOLD2, INK, RED, GRN, MUTE, LINE = "#07121F", "#0E2036", "#E8B04A", "#F3D08A", "#F3F6FA", "#FF6B6B", "#4ADE80", "#8EA3BF", "#1E3A5F"
JS, EVENTS, SCN = [], [], {}
def add(k, h): SCN.setdefault(k, []).append(h)
def js(s): JS.append(s)
def ev(t, kind, label, sound): EVENTS.append({"t": round(t, 3), "kind": kind, "label": label, "sound": sound})
def ic(name, size=40, color=GOLD, sw=1.8):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="stroke:{color};fill:none;stroke-width:{sw};stroke-linecap:round;stroke-linejoin:round;flex:none">{P[name]}</svg>'

KEYS = ["start", "system", "calls", "noanswer", "question", "cheque", "pileup", "notfault", "reveal", "ontop", "remind", "answers", "risk", "resched", "report", "compare", "focus", "cta", "end"]
VLEN = [3.27, 3.83, 3.74, 3.18, 3.25, 3.66, 3.03, 3.13, 6.60, 3.47, 4.11, 2.80, 2.43, 3.52, 3.17, 2.44, 2.64, 3.32, 2.45]
T, VO = {}, []
t = 0.0
for k, d in zip(KEYS, VLEN):
    a = t
    lead = 0.9 if k == "reveal" else (0.15 if k == "start" else 0.1)
    v = a + lead
    extra = 1.2 if k == "end" else (1.6 if k == "compare" else 0.45)
    b = v + d + extra
    T[k] = (round(a, 2), round(b, 2)); VO.append(round(v, 2)); t = b
DUR = round(t, 2)
def vo(k): return VO[KEYS.index(k)]
def A(k): return T[k][0]

CAP = {"start": ("First of the month.", "Thousands of installments are due."), "system": ("The system shows who's late.", "Someone still has to follow up."),
       "calls": ("Days 1 to 5:", "calling buyers one by one."), "noanswer": ("Half don't answer.", "Call again tomorrow."),
       "question": ("Same question every call:", "how much is left?"), "cheque": ("Day 9:", "a bounced cheque, noticed late."),
       "pileup": ("By month end,", "late payments pile up."), "notfault": ("Not your team's fault.", "It's too much by hand."),
       "reveal": ("Meet your new teammate:", "an AI agent for collections."), "ontop": ("It works on top of your system.", "Nothing to replace."),
       "remind": ("It reminds every buyer", "before the due date, by call or message."), "answers": ("It answers balance questions", "from your own data."),
       "risk": ("It flags late-payment risk", "early."), "resched": ("Reschedule requests go", "to your team for approval."),
       "report": ("Every morning:", "one clear collections report."), "compare": ("Faster collections,", "fewer late payments."),
       "focus": ("Your team focuses", "on the cases that need them."), "cta": ("See it on your own portfolio", "with a Lyzr test drive.")}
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
def lines(n, seed=0):
    return "".join(f'<div class="ln" style="width:{100-((i+seed)*13)%40}%"></div>' for i in range(n))

# ------------------------------------------------------------------ desk
binder = f'<div class="paper" id="binder" style="left:120px;top:330px;width:420px;height:560px;background:#EEF1F5;border-left:26px solid #1E3A5F;transform:rotate(-5deg)"><div class="pt">COLLECTIONS · THIS MONTH</div><div style="font-family:SG;font-size:40px;margin-top:10px">Payment schedules</div><div style="font-size:20px;color:#5b6b80;margin-top:6px">Compound A · Towers 1–3</div>{lines(12)}</div>'
phone = (f'<div id="phone"><div class="ph-s"><div class="ph-t">Calling…</div><div class="ph-n" id="phn">Buyer 1 · Unit B-204</div><div class="ph-r" id="phr">No answer</div></div></div>')
cal = f'<div class="paper" id="cal" style="left:730px;top:150px;width:260px;height:280px;transform:rotate(8deg);text-align:center;padding:0;overflow:hidden"><div style="background:#1E3A5F;color:#fff;font-family:SG;font-size:28px;padding:14px">DAY</div><div id="calday" style="font-family:SG;font-size:120px;line-height:1.2;color:#1b2533">1</div><div style="font-family:SG;font-size:28px;color:#1E3A5F">of the month</div></div>'
cheque = (f'<div class="paper" id="cheque" style="left:520px;top:760px;width:460px;height:210px;transform:rotate(6deg);background:#F6EFD9;padding:22px"><div style="display:flex;justify-content:space-between;font-family:SG;font-size:22px;color:#6b5a2a"><span>BANK CHEQUE</span><span>Unit C-118</span></div>'
          f'<div style="font-family:SG;font-size:40px;margin-top:20px">EGP 22,000</div>{lines(2,3)}<div class="stampr" id="stampr">RETURNED</div></div>')
mug = '<div id="mug" style="position:absolute;left:640px;top:520px;width:140px;height:140px;border-radius:50%;background:#2a1a12;border:14px solid #ddd;box-shadow:0 20px 40px rgba(0,0,0,.5)"></div>'
DESKL = (f'<div class="clip" id="sc_desk" data-start="0" data-duration="{DUR}" data-track-index="0" style="position:absolute;inset:0"><div id="deskw"><div class="desk"></div>'
         f'<div class="scene" id="scene">{mug}{binder}{cal}{cheque}</div></div><div class="beam" id="beam"></div><div class="vig"></div></div>')
HUD = (f'<div class="clip" id="sc_hud" data-start="0" data-duration="{T["notfault"][0]}" data-track-index="2" style="position:absolute;inset:0">'
       f'<div id="hud"><div>{ic("clock",30,GOLD,2.2)}<span>Calls made</span><b id="hc">0</b></div><div><span>Hours</span><b id="hh">0 h</b></div></div></div>')
js("tl.fromTo('#hud',{opacity:0,y:-20},{opacity:1,y:0,duration:.4,immediateRender:false},0.6);")
for tt, c, h in [(A("calls"), 40, 3), (A("calls") + 1.2, 180, 12), (A("calls") + 2.4, 420, 28), (A("noanswer"), 560, 36), (A("question"), 710, 45), (A("cheque"), 980, 62), (A("pileup"), 1240, 80)]:
    js(f"tl.set('#hc',{{textContent:'{c:,}'}},{tt:.2f});tl.set('#hh',{{textContent:'{h} h'}},{tt:.2f});")
js(f"tl.to('#hud',{{borderColor:'{RED}',duration:.3}},{A('pileup')});tl.to('#hud',{{opacity:0,duration:.3}},{T['pileup'][1]-0.3});")
for tt, d in [(A("start"), "1"), (A("calls") + 1.0, "3"), (A("calls") + 2.2, "5"), (A("cheque"), "9"), (A("pileup"), "30")]:
    js(f"tl.set('#calday',{{textContent:'{d}'}},{tt:.2f});tl.fromTo('#cal',{{scale:1.12}},{{scale:1,duration:.3,immediateRender:false}},{tt:.2f});")
def cam(t0, x, y, s, d=1.0, ease="sine.inOut"):
    js(f"tl.to('#deskw',{{x:{x},y:{y},scale:{s},duration:{d},ease:'{ease}'}},{t0});")
def dim(t0, on=True, d=.45):
    js(f"tl.to('#deskw',{{filter:'{'blur(8px) brightness(0.42)' if on else 'blur(0px) brightness(1)'}',duration:{d}}},{t0});")
js("tl.set('#deskw',{x:0,y:60,scale:1.15},0);tl.set(['#cheque'],{opacity:0},0);")
cam(0, 0, 0, 1.0, 3.6)
js("tl.fromTo('#binder',{opacity:0,y:-200,rotation:-20},{opacity:1,y:0,rotation:-5,duration:.7,ease:'power3.out',immediateRender:false},0.3);tl.fromTo('#cal',{opacity:0,scale:.6},{opacity:1,scale:1,duration:.4,ease:'back.out(2)',immediateRender:false},0.9);")
add("start", f'<div id="due"><span>Due this month</span><b id="duen">0</b></div>')
enter("#due", 1.2)
for i in range(11): js(f"tl.set('#duen',{{textContent:'{round(2340*(1-(1-i/10)**2)):,}'}},{1.3+i*0.08:.2f});")
leave("start", "#due")
# system: existing system list
dim(A("system") - 0.1)
sysrows = [("Unit B-204", "EGP 18,500", "Late 6 days"), ("Unit C-118", "EGP 22,000", "Late 3 days"), ("Unit A-031", "EGP 9,750", "Late 12 days"), ("Unit D-412", "EGP 14,200", "Late 2 days")]
add("system", f'<div class="win" id="sys"><div class="wbar"><i></i><i></i><i></i><span>Collections system</span></div><div class="wbody"><div class="wh">Overdue installments · 184</div>'
    + "".join(f'<div class="srow" id="sr{i}"><span>{u}</span><span>{a}</span><span style="color:{RED}">{s}</span></div>' for i, (u, a, s) in enumerate(sysrows))
    + f'<div class="todo" id="todo">{ic("user",30,GOLD,2)} Next step: <b>call each buyer</b></div></div></div>')
enter("#sys", A("system") + 0.05)
for i in range(4): js(f"tl.fromTo('#sr{i}',{{opacity:0}},{{opacity:1,duration:.2,immediateRender:false}},{A('system')+0.4+i*0.2:.2f});")
js(f"tl.fromTo('#todo',{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2)',immediateRender:false}},{vo('system')+2.0});")
leave("system", "#sys")
dim(A("calls") - 0.1, False)
# calls + no answer: wall of 9 phones
dim(A("calls") - 0.1)
import random
rr = random.Random(4)
WALL = '<div id="wall">'
res = ["No answer", "No answer", "Busy", "No answer", "Call back later", "No answer", "Wrong number", "No answer", "No answer"]
for i in range(9):
    x = 60 + (i % 3) * 330 + rr.randint(-15, 15); y = 170 + (i // 3) * 400 + rr.randint(-15, 15); rot = rr.randint(-10, 10)
    WALL += f'<div class="wph" id="wp{i}" style="left:{x}px;top:{y}px;--rot:{rot}deg"><div class="wps"><div class="wt">Calling…</div><div class="wn">Buyer {i+1}</div><div class="wr" id="wr{i}">ringing</div><div class="wb" id="wb{i}"></div></div></div>'
WALL += '</div>'
add("calls", WALL)
for i in range(9):
    t0 = A("calls") + 0.2 + i * 0.28
    c = RED if ("No" in res[i] or "Wrong" in res[i]) else GOLD
    js(f"tl.fromTo('#wp{i}',{{opacity:0,scale:.5,rotation:0}},{{opacity:1,scale:1,rotation:'var(--rot)',duration:.3,ease:'back.out(2)',immediateRender:false}},{t0:.2f});")
    js(f"tl.fromTo('#wp{i}',{{x:-5}},{{x:5,duration:.06,yoyo:true,repeat:9,immediateRender:false}},{t0+0.3:.2f});")
    js(f"tl.set('#wr{i}',{{textContent:'{res[i]}',color:'{c}'}},{A('calls')+1.9+i*0.15:.2f});")
    ev(t0, "pop", f"phone {i+1}", "tick")
js(f"tl.to('#wall',{{opacity:0,duration:.3}},{T['calls'][1]-0.3});")
WALL2 = WALL.replace('id="wall"', 'id="wall2"').replace('id="wp', 'id="vp').replace('id="wr', 'id="vr').replace('id="wb', 'id="vb')
for i in range(9):
    WALL2 = WALL2.replace(f'id="vr{i}">ringing<', f'id="vr{i}" style="color:{RED if ("No" in res[i] or "Wrong" in res[i]) else GOLD}">{res[i]}<')
add("noanswer", WALL2 + f'<div id="tom">{ic("clock",40,GOLD,2)} Call again tomorrow</div>')
js(f"tl.fromTo('#wall2',{{opacity:0}},{{opacity:1,duration:.2,immediateRender:false}},{A('noanswer')});")
for i in [0, 1, 3, 5, 7, 8]:
    js(f"tl.to('#vp{i}',{{opacity:.25,duration:.25}},{A('noanswer')+0.4+i*0.12:.2f});")
js(f"tl.fromTo('#tom',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.35,immediateRender:false}},{vo('noanswer')+1.4});")
leave("noanswer", "#wall2"); leave("noanswer", "#tom")
js(f"tl.set('#deskw',{{filter:'blur(8px) brightness(0.42)'}},{A('question')});")

# same question bubbles
qs = [("How much is left?", 80, 300), ("When is my next installment?", 380, 470), ("How much is left?", 120, 640), ("Can I get my balance?", 420, 810), ("How much is left?", 160, 980)]
add("question", "".join(f'<div class="bub" id="qb{i}" style="left:{x}px;top:{y}px">{t}</div>' for i, (t, x, y) in enumerate(qs)))
for i in range(5): js(f"tl.fromTo('#qb{i}',{{opacity:0,scale:.4}},{{opacity:1,scale:1,duration:.3,ease:'back.out(2)',immediateRender:false}},{A('question')+0.2+i*0.45:.2f});")
leave("question", ".bub")
dim(A("cheque") - 0.1, False)
# cheque bounced
js(f"tl.fromTo('#cheque',{{opacity:0,y:-200,rotation:-10}},{{opacity:1,y:0,rotation:6,duration:.5,ease:'power3.out',immediateRender:false}},{A('cheque')+0.1});")
cam(A("cheque"), -160, -200, 1.4, 0.8, "power2.inOut")
js(f"tl.fromTo('#stampr',{{opacity:0,scale:2.6,rotation:-30}},{{opacity:1,scale:1,rotation:-12,duration:.3,ease:'power4.in',immediateRender:false}},{vo('cheque')+1.6});")
ev(vo("cheque") + 1.9, "error", "cheque returned", "thud")
# pile up: cheque tower
cam(A("pileup"), 0, 0, 1.0, 0.8)
dim(A("pileup") + 0.1)
rr = random.Random(7)
TOW = f'<div id="tower"><div id="towin">'
for i in range(16):
    y = 1180 - i * 58; x = 300 + rr.randint(-30, 30) + int(i * i * 0.3); rot = rr.randint(-5, 5) + i * 0.7; bad = i in (4, 8, 12)
    TOW += (f'<div class="chq{" bad" if bad else ""}" id="cq{i}" style="left:{x}px;top:{y}px;--r:{rot}deg">CHEQUE · Unit {rr.choice("ABCD")}-{rr.randint(10,420)}'
            f'<span>EGP {rr.randint(8,30)},{rr.randint(100,999)}</span>{"<em>RETURNED</em>" if bad else ""}</div>')
TOW += f'</div></div><div id="pile"><span>Late payments</span><b id="pilen">37</b></div>'
add("pileup", TOW)
enter("#pile", A("pileup") + 0.1)
for i in range(16):
    js(f"tl.fromTo('#cq{i}',{{opacity:0,y:-500,rotation:0}},{{opacity:1,y:0,rotation:'var(--r)',duration:.22,ease:'power2.in',immediateRender:false}},{A('pileup')+0.15+i*0.13:.2f});")
for i, v in enumerate([37, 64, 98, 131, 162, 184]):
    js(f"tl.set('#pilen',{{textContent:'{v}'}},{A('pileup')+0.3+i*0.35:.2f});")
js(f"tl.to('#towin',{{rotation:14,x:120,transformOrigin:'40% 100%',duration:.6,ease:'power2.in'}},{A('pileup')+2.4});")
ev(A("pileup") + 2.9, "drop", "tower tips", "thud")
leave("pileup", "#tower"); leave("pileup", "#pile")
js(f"tl.to('#deskw',{{filter:'blur(0px) brightness(0.32)',duration:.6}},{A('notfault')});")
cam(A("notfault"), 0, 60, 1.2, 2.8)
# reveal
k = "reveal"; a = A(k)
js(f"tl.to('#deskw',{{filter:'blur(0px) brightness(1)',duration:.5}},{a});tl.set('#stampr',{{opacity:0}},{a});")
js(f"tl.fromTo('#beam',{{opacity:1,y:-700}},{{opacity:1,y:700,duration:1.1,ease:'power2.inOut',immediateRender:false}},{a+0.05});tl.to('#beam',{{opacity:0,duration:.2}},{a+1.15});")
ev(a + 0.05, "reveal", "scan beam", "riser")
cam(a + 0.2, 0, 0, 1.0, 0.8)
dim(vo(k) + 0.5)
add(k, f'<div id="rev"><div class="rv-i">{ic("bell",80,GOLD,1.6)}</div><div class="rv-t">Collections Agent</div><div class="rv-s">built by PIS on <img src="assets/images/lyzr-official-white.png"/></div></div>')
enter("#rev", vo(k) + 0.6, "{opacity:0,scale:.7,filter:'blur(16px)'}", "{opacity:1,scale:1,filter:'blur(0px)',duration:.7,ease:'power3.out'}")
ev(vo(k) + 0.6, "reveal", "title", "impact")
leave(k, "#rev")
# on top of your system
add("ontop", f'<div id="stack"><div class="lay ag" id="lay1">{ic("spark",44,"#1b1b1b",2.2)}<div><b>Collections Agent</b><i>Reminders · answers · risk · reports</i></div></div>'
    f'<div class="arrows" id="arr">↑ reads &nbsp;&nbsp; ↓ updates</div><div class="lay sy" id="lay2">{ic("server",44,GOLD,2)}<div><b>Your current system</b><i>Due dates · cheques · payments</i></div></div><div class="keep" id="keep">{ic("tick",34,GRN,2.6)} Nothing to replace</div></div>')
js(f"tl.fromTo('#lay2',{{opacity:0,y:60}},{{opacity:1,y:0,duration:.4,immediateRender:false}},{A('ontop')+0.1});tl.fromTo('#lay1',{{opacity:0,y:-80}},{{opacity:1,y:0,duration:.45,ease:'back.out(1.6)',immediateRender:false}},{A('ontop')+0.6});"
   f"tl.fromTo('#arr',{{opacity:0}},{{opacity:1,duration:.3,immediateRender:false}},{A('ontop')+1.0});tl.fromTo('#keep',{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2)',immediateRender:false}},{vo('ontop')+1.9});")
leave("ontop", "#stack")
# remind: skyline lights up as reminders go out
rr = random.Random(2)
def tower(x, w, fl, cols, seed, pre):
    r2 = random.Random(seed); o = f'<rect x="{x}" y="{1250-fl*58}" width="{w}" height="{fl*58}" fill="#0B1B2B" stroke="{LINE}" stroke-width="3"/>'
    cw = (w - 20) / cols; n = 0
    for f in range(fl):
        for c in range(cols):
            o += f'<rect class="win{r2.randint(0,5)}" x="{x+10+c*cw+4:.0f}" y="{1250-(f+1)*58+12}" width="{cw-8:.0f}" height="36" rx="4" fill="#1A2E48"/>'
    return o
SKY = (f'<svg id="sky" width="1080" height="1300" viewBox="0 0 1080 1300"><ellipse cx="540" cy="900" rx="600" ry="400" fill="{GOLD}" opacity=".08"/>'
       f'{tower(60,260,13,4,1,"a")}{tower(380,320,17,5,2,"b")}{tower(760,260,11,4,3,"c")}<line x1="0" y1="1250" x2="1080" y2="1250" stroke="{GOLD}" stroke-width="3"/></svg>')
SKYL = f'<div class="clip" id="sc_sky" data-start="{A("remind")}" data-duration="{round(T["remind"][1]-A("remind"),2)}" data-track-index="2" style="position:absolute;inset:0">{SKY}' \
       + "".join(f'<div class="rchip" id="rc{i}" style="left:{x}px;top:{y}px">✓ Reminder sent · {u}</div>' for i, (x, y, u) in enumerate([(60, 250, "B-204"), (560, 180, "C-118"), (420, 420, "A-031"), (120, 560, "D-412"), (600, 640, "B-077")])) \
       + f'<div id="rcount">{ic("send",30,GRN,2)}<b id="rcn">0</b> reminders · <b>0 h</b> by hand</div></div>'
js(f"tl.fromTo('#sky',{{opacity:0,y:80}},{{opacity:1,y:0,duration:.5,immediateRender:false}},{A('remind')+0.05});")
for g in range(6):
    t0 = A("remind") + 0.6 + g * 0.45
    js(f"tl.to('.win{g}',{{fill:'{GRN if g < 4 else GOLD}',duration:.25,stagger:{{each:.01,from:'random'}}}},{t0:.2f});")
for i in range(5):
    js(f"tl.fromTo('#rc{i}',{{opacity:0,scale:.5,y:20}},{{opacity:1,scale:1,y:0,duration:.3,ease:'back.out(2)',immediateRender:false}},{A('remind')+0.7+i*0.55:.2f});")
    ev(A("remind") + 0.7 + i * 0.55, "pop", "reminder", "pop")
js(f"tl.fromTo('#rcount',{{opacity:0}},{{opacity:1,duration:.3,immediateRender:false}},{A('remind')+0.4});")
for i in range(11): js(f"tl.set('#rcn',{{textContent:'{round(1180*i/10):,}'}},{A('remind')+0.5+i*0.3:.2f});")
js(f"tl.to(['#sky','.rchip','#rcount'],{{opacity:0,duration:.25}},{T['remind'][1]-0.28});")
dim(A("remind") - 0.1, False)
js(f"tl.to('#deskw',{{opacity:0,duration:.3}},{A('remind')});tl.to('#deskw',{{opacity:1,duration:.3}},{A('answers')});")

# answers
add("answers", f'<div class="card" id="ans"><div class="hd"><span>Buyer question · Unit B-204</span></div>'
    f'<div class="msg b" id="m2">How much is left on my unit?</div><div class="msg a" id="m3">After this payment: EGP 412,000, across 22 installments.</div>'
    f'<div class="src" id="src">{ic("server",28,GOLD,2)} From your collections system</div></div>')
dim(A("answers"))
enter("#ans", A("answers") + 0.05)
js(f"tl.fromTo('#m2',{{opacity:0,x:40}},{{opacity:1,x:0,duration:.3,immediateRender:false}},{A('answers')+0.4});tl.fromTo('#m3',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.3,immediateRender:false}},{A('answers')+1.1});tl.fromTo('#src',{{opacity:0}},{{opacity:1,duration:.3,immediateRender:false}},{A('answers')+1.8});")
leave("answers", "#ans")
# risk
rk = [("Unit A-031", "2 bounced cheques", "High"), ("Unit C-305", "Late 3 months in a row", "High"), ("Unit B-077", "Paid late last 2 months", "Medium")]
add("risk", f'<div class="card" id="rsk"><div class="hd"><span>Late-payment risk</span><span style="color:{GOLD}">12 flagged</span></div>'
    + "".join(f'<div class="rrow" id="rk{i}"><div><b>{u}</b><i>{r}</i></div><span class="chip" style="border-color:{RED if l=="High" else GOLD};color:{RED if l=="High" else GOLD}">{l}</span></div>' for i, (u, r, l) in enumerate(rk)) + '</div>')
enter("#rsk", A("risk") + 0.05)
for i in range(3): js(f"tl.fromTo('#rk{i}',{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.25,immediateRender:false}},{A('risk')+0.3+i*0.25:.2f});")
leave("risk", "#rsk")
# reschedule
add("resched", f'<div class="card" id="rq"><div class="hd"><span>Reschedule request · Unit D-412</span></div>'
    f'<div class="two"><div>Requested<b>Move 2 installments by 3 months</b></div></div><div class="pol" id="pol">{ic("doc",28,GOLD,2)} Within company policy · penalty rules applied</div>'
    f'<div class="btns"><div class="bt no">Decline</div><div class="bt yes" id="yes">Approve</div></div><div class="who" id="who">Waiting for finance manager</div></div>')
enter("#rq", A("resched") + 0.05)
js(f"tl.fromTo('#pol',{{opacity:0}},{{opacity:1,duration:.3,immediateRender:false}},{A('resched')+0.7});tl.fromTo('#yes',{{scale:1}},{{scale:1.12,duration:.2,yoyo:true,repeat:1,immediateRender:false}},{vo('resched')+2.6});"
   f"tl.set('#who',{{textContent:'Approved by finance manager',color:'{GRN}'}},{vo('resched')+2.8});")
ev(vo("resched") + 2.8, "success", "approved", "chime")
leave("resched", "#rq")
# report
rows = [("Due this week", "EGP 41.2 M", INK), ("Reminders sent", "1,180", GRN), ("Paid on time", "86%", GRN), ("Late > 30 days", "37 buyers", RED), ("High risk", "12 buyers", GOLD), ("Requests to approve", "5", GOLD)]
add("report", f'<div class="card" id="rep"><div class="hd"><span>Collections report</span><span style="color:{GOLD}">8:00 AM</span></div>'
    + "".join(f'<div class="rrow" id="rp{i}"><span>{a}</span><b style="color:{c}">{v}</b></div>' for i, (a, v, c) in enumerate(rows)) + '</div>')
enter("#rep", A("report") + 0.05, "{opacity:0,y:60,rotationX:20}", "{opacity:1,y:0,rotationX:6,duration:.5,ease:'power3.out'}")
for i in range(6): js(f"tl.fromTo('#rp{i}',{{opacity:0}},{{opacity:1,duration:.2,immediateRender:false}},{A('report')+0.3+i*0.2:.2f});")
leave("report", "#rep")
# compare: full split screen
cmp = [("Calls by hand", "9 h / day", "0 h"), ("Bounced cheques", "Seen on day 9", "Same day"), ("Balance questions", "Finance team", "Instant"), ("Month-end report", "2 days", "8:00 AM daily")]
SPL = (f'<div id="spl"><div class="sl" id="sl"></div><div class="sr" id="sr"></div><div class="slh" id="slh">Without AI</div><div class="srh" id="srh">With the agent</div>'
       + "".join(f'<div class="cl" id="cl{i}" style="top:{260+i*270}px"><i>{k}</i><b>{a}</b></div><div class="cR" id="cR{i}" style="top:{260+i*270}px"><i>{k}</i><b>{b}</b></div>' for i, (k, a, b) in enumerate(cmp)) + '</div>')
add("compare", SPL)
js("tl.set('#sl',{xPercent:-110},0);tl.set('#sr',{xPercent:110},0);")
js(f"tl.fromTo('#sl',{{xPercent:-100}},{{xPercent:0,duration:.45,ease:'power3.out',immediateRender:false}},{A('compare')});tl.fromTo('#sr',{{xPercent:100}},{{xPercent:0,duration:.45,ease:'power3.out',immediateRender:false}},{A('compare')});")
js(f"tl.fromTo(['#slh','#srh'],{{opacity:0,y:-20}},{{opacity:1,y:0,duration:.3,immediateRender:false}},{A('compare')+0.35});")
for i in range(4):
    t0 = A("compare") + 0.6 + i * 0.6
    js(f"tl.fromTo('#cl{i}',{{opacity:0,x:-60}},{{opacity:1,x:0,duration:.3,immediateRender:false}},{t0:.2f});tl.fromTo('#cR{i}',{{opacity:0,x:60}},{{opacity:1,x:0,duration:.3,immediateRender:false}},{t0+0.25:.2f});")
    ev(t0 + 0.25, "tick", cmp[i][0], "tick")
leave("compare", "#spl")

# focus
add("focus", f'<div class="card" id="foc"><div class="hd"><span>Today for your team</span></div>'
    f'<div class="big"><b>12</b><span>high-risk buyers to call personally</span></div><div class="big"><b>5</b><span>requests to approve</span></div>'
    f'<div class="auto">{ic("tick",30,GRN,2.6)} Everything else handled by the agent</div></div>')
enter("#foc", A("focus") + 0.05)
leave("focus", "#foc")
js(f"tl.to('#deskw',{{opacity:.2,duration:.6}},{A('cta')});tl.to('#deskw',{{opacity:0,duration:.5}},{A('end')});")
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
.desk{{position:absolute;left:-200px;right:-200px;top:120px;height:1300px;background:radial-gradient(700px 500px at 50% 45%,#1A3352,{DESK} 70%);transform:perspective(1600px) rotateX(28deg);transform-origin:50% 100%;border-radius:40px}}
.scene{{position:absolute;left:0;right:0;top:150px;height:1180px;transform:perspective(1600px) rotateX(28deg);transform-origin:50% 100%}}
.paper{{position:absolute;background:#F4F6F9;color:#1b2533;border-radius:10px;box-shadow:0 30px 50px rgba(0,0,0,.55);padding:26px}}
.pt{{{SG};font-size:20px;color:#1E3A5F}}.ln{{height:10px;background:#d2d9e3;border-radius:5px;margin:12px 0}}
.stampr{{position:absolute;left:60px;right:60px;top:60px;padding:12px 0;border:9px solid {RED};border-radius:16px;color:{RED};{SG};font-size:60px;text-align:center;background:rgba(246,239,217,.85);opacity:0}}
#phone{{position:absolute;left:600px;top:200px;width:300px;height:560px;border-radius:44px;background:#0b0f16;border:8px solid #2b3442;box-shadow:0 30px 50px rgba(0,0,0,.6);transform:rotate(-8deg);padding:30px 20px}}
.ph-s{{height:100%;border-radius:26px;background:linear-gradient(#13263D,#0B1B2B);text-align:center;padding-top:80px}}.ph-t{{font-size:24px;color:{MUTE}}}.ph-n{{{SG};font-size:30px;margin-top:20px;padding:0 10px}}.ph-r{{{SG};font-size:32px;margin-top:40px;color:{RED}}}
.beam{{position:absolute;left:-100px;right:-100px;top:900px;height:16px;background:linear-gradient(90deg,transparent,{GOLD},transparent);box-shadow:0 0 60px {GOLD},0 0 120px {GOLD};opacity:0}}
.vig{{position:absolute;inset:0;background:radial-gradient(1200px 1500px at 50% 40%,transparent 55%,#000 100%)}}
#hud{{position:absolute;right:50px;top:90px;display:flex;gap:26px;align-items:center;padding:14px 26px;border-radius:999px;background:rgba(7,18,31,.92);border:3px solid {GOLD};color:{GOLD};{SG};opacity:0}}
#hud>div{{display:flex;gap:10px;align-items:center}}#hud span{{font-size:22px;color:{MUTE}}}#hud b{{font-size:36px}}
.cap{{position:absolute;left:50px;right:50px;top:1430px;text-align:center;opacity:0;text-shadow:0 4px 24px #000,0 0 40px #000}}
.c1{{{SG};font-size:56px;line-height:1.1}}.c2{{{SG};font-size:50px;line-height:1.15;color:{GOLD};margin-top:10px}}
#due{{position:absolute;left:80px;top:220px;padding:20px 30px;border-radius:24px;background:rgba(7,18,31,.9);border:2px solid {GOLD};opacity:0}}#due span{{display:block;font-size:26px;color:{MUTE}}}#due b{{{SG};font-size:80px;color:{GOLD}}}
.win{{position:absolute;left:70px;right:70px;top:300px;border-radius:24px;overflow:hidden;background:#EEF1F5;color:#1b2533;box-shadow:0 30px 60px rgba(0,0,0,.6);opacity:0}}
.wbar{{display:flex;gap:10px;align-items:center;padding:16px 22px;background:#D8DEE7;font-size:24px;color:#475569}}.wbar i{{width:16px;height:16px;border-radius:50%;background:#9aa6b6}}.wbar span{{margin-left:14px}}
.wbody{{padding:28px}}.wh{{{SG};font-size:36px;margin-bottom:10px}}.srow{{display:flex;justify-content:space-between;padding:20px 0;border-top:1.5px solid #d2d9e3;font-size:30px}}
.todo{{display:flex;gap:12px;align-items:center;margin-top:20px;padding:18px 22px;border-radius:16px;background:#1E3A5F;color:#fff;font-size:30px;opacity:0}}.todo b{{color:{GOLD}}}
#na{{position:absolute;left:80px;right:80px;top:260px;display:grid;grid-template-columns:1fr 1fr;gap:22px}}
.nac{{padding:28px;border-radius:20px;border:4px solid {RED};color:{RED};{SG};font-size:42px;text-align:center;background:rgba(7,18,31,.88);transform:rotate(-4deg);opacity:0}}
#tom{{grid-column:1/3;display:flex;gap:14px;justify-content:center;align-items:center;margin-top:20px;padding:24px;border-radius:999px;background:rgba(7,18,31,.92);border:3px solid {GOLD};{SG};font-size:40px;color:{GOLD};opacity:0}}
.bub{{position:absolute;max-width:560px;padding:24px 32px;background:#F4F6F9;color:#111;border-radius:30px 30px 30px 6px;{SG};font-size:36px;border-left:8px solid {GOLD};box-shadow:0 14px 30px rgba(0,0,0,.5);opacity:0}}
#pile{{position:absolute;left:70px;top:130px;{SG};opacity:0}}#pile span{{display:block;font-size:44px;color:{MUTE}}}#pile b{{display:block;font-size:180px;color:{RED};line-height:1;text-shadow:0 0 60px {RED}66}}
#rev{{position:absolute;left:0;right:0;top:470px;text-align:center;opacity:0}}.rv-i{{display:inline-flex;padding:30px;border-radius:40px;border:3px solid {GOLD};box-shadow:0 0 60px {GOLD}66;background:{BG}}}
.rv-t{{{SG};font-size:100px;margin-top:30px;text-shadow:0 0 40px {GOLD}aa}}.rv-s{{font-size:36px;color:#dde;margin-top:20px}}.rv-s img{{height:44px;vertical-align:middle;margin-left:10px}}
#stack{{position:absolute;left:90px;right:90px;top:330px}}.lay{{display:flex;gap:22px;align-items:center;padding:34px;border-radius:28px;opacity:0}}.lay b{{display:block;{SG};font-size:42px}}.lay i{{font-style:normal;font-size:28px}}
.lay.ag{{background:{GOLD};color:#1b1b1b}}.lay.ag i{{color:#3a2c0a}}.lay.sy{{background:#12263D;border:3px solid {LINE}}}.lay.sy i{{color:{MUTE}}}
.arrows{{text-align:center;{SG};font-size:38px;color:{GOLD};padding:26px 0;opacity:0}}.keep{{display:flex;gap:12px;justify-content:center;align-items:center;margin-top:40px;{SG};font-size:44px;color:{GRN};opacity:0}}
.card{{position:absolute;left:80px;right:80px;top:280px;padding:38px;border-radius:30px;background:rgba(11,27,43,.96);border:2px solid {GOLD};box-shadow:0 0 70px {GOLD}22;opacity:0}}
.hd{{display:flex;justify-content:space-between;align-items:center;{SG};font-size:38px;margin-bottom:18px}}
.chip{{padding:8px 20px;border-radius:999px;border:2px solid;{SG};font-size:26px}}
.two{{display:flex;gap:20px;margin-bottom:20px}}.two div{{flex:1;padding:20px;border-radius:18px;background:#12263D;font-size:26px;color:{MUTE}}}.two b{{display:block;{SG};font-size:40px;color:{INK};margin-top:4px}}
.msg{{padding:22px 26px;font-size:32px;margin-top:16px;max-width:88%;opacity:0}}.msg.a{{background:#12263D;border-radius:26px 26px 26px 6px}}.msg.b{{background:{GOLD};color:#1b1b1b;{SG};border-radius:26px 26px 6px 26px;margin-left:12%}}
.sent,.src,.pol,.auto{{display:flex;gap:12px;align-items:center;margin-top:24px;font-size:28px;color:{MUTE};opacity:0}}.auto{{opacity:1;color:{GRN};{SG}}}.pol{{color:{GOLD2}}}
.rrow{{display:flex;justify-content:space-between;align-items:center;padding:22px 0;border-top:1.5px solid {LINE};font-size:32px}}.rrow b{{{SG};font-size:36px}}.rrow div b{{display:block;font-size:34px}}.rrow i{{font-style:normal;font-size:24px;color:{MUTE}}}
.btns{{display:flex;gap:20px;margin-top:26px}}.bt{{flex:1;text-align:center;padding:22px;border-radius:18px;{SG};font-size:34px}}.bt.no{{border:2px solid {LINE};color:{MUTE}}}.bt.yes{{background:{GRN};color:#062}}
.who{{margin-top:18px;text-align:center;font-size:28px;color:{MUTE}}}
#cmp{{position:absolute;left:50px;right:50px;top:300px;opacity:0}}.ch,.cr{{display:grid;grid-template-columns:1fr 1.25fr 1.25fr;gap:12px;align-items:center}}.ch{{{SG};font-size:30px;margin-bottom:14px}}
.cr{{margin-top:14px;opacity:0}}.ck{{font-size:28px;color:{MUTE}}}.cw,.ca{{padding:22px 18px;border-radius:16px;font-size:28px;line-height:1.25}}.cw{{background:#2A1212;color:#F6C6C6}}.ca{{background:#12263D;color:#FFF1D6;border:2px solid {GOLD}}}
.big{{display:flex;gap:24px;align-items:center;padding:20px 0;border-top:1.5px solid {LINE}}}.big b{{{SG};font-size:100px;color:{GOLD};min-width:150px;text-align:center}}.big span{{font-size:34px}}
.wph{{position:absolute;width:250px;height:380px;border-radius:36px;background:#0b0f16;border:7px solid #2b3442;box-shadow:0 20px 40px rgba(0,0,0,.6);padding:18px 12px;opacity:0}}
.wps{{height:100%;border-radius:22px;background:linear-gradient(#13263D,#0B1B2B);text-align:center;padding-top:50px}}.wt{{font-size:20px;color:{MUTE}}}.wn{{{SG};font-size:28px;margin-top:12px}}.wr{{{SG};font-size:28px;color:{MUTE};margin-top:44px}}.wb{{margin:34px auto 0;width:66px;height:66px;border-radius:50%;background:{RED}}}
#wall,#wall2{{position:absolute;inset:0}}#wall2 .wph{{opacity:1;transform:rotate(var(--rot))}}
#tom{{position:absolute;left:150px;right:150px;top:1240px;display:flex;gap:14px;justify-content:center;align-items:center;padding:22px;border-radius:999px;background:rgba(7,18,31,.95);border:3px solid {GOLD};{SG};font-size:40px;color:{GOLD};opacity:0}}
#tower{{position:absolute;inset:0}}#towin{{position:absolute;inset:0}}
.chq{{position:absolute;width:480px;height:110px;border-radius:10px;background:#F6EFD9;transform:rotate(var(--r));box-shadow:0 12px 24px rgba(0,0,0,.5);padding:14px 20px;color:#3a3020;{SG};font-size:22px;opacity:0}}.chq span{{float:right}}.chq.bad{{background:#F3D6D6}}
.chq em{{display:inline-block;margin-top:12px;font-style:normal;color:{RED};font-size:28px;border:4px solid {RED};padding:2px 12px;transform:rotate(-6deg)}}
#sky{{position:absolute;left:0;top:60px;opacity:0}}.rchip{{position:absolute;padding:12px 20px;border-radius:999px;background:#07121Fee;border:2px solid {GRN};color:{GRN};{SG};font-size:26px;opacity:0}}
#rcount{{position:absolute;left:0;right:0;margin:0 auto;top:80px;width:max-content;display:flex;gap:12px;align-items:center;padding:12px 26px;border-radius:999px;border:3px solid {GRN};color:{GRN};{SG};font-size:34px;background:#07121Fdd;opacity:0}}
#spl{{position:absolute;inset:0}}.sl{{position:absolute;left:0;top:0;width:540px;height:1390px;background:linear-gradient(#2A1212,#120808);border-right:4px solid {GOLD}}}.sr{{position:absolute;left:540px;top:0;width:540px;height:1390px;background:linear-gradient(#13284A,#0B1B2B)}}
.slh,.srh{{position:absolute;top:120px;width:540px;text-align:center;{SG};font-size:46px;opacity:0}}.slh{{left:0;color:{RED}}}.srh{{left:540px;color:{GOLD}}}
.cl,.cR{{position:absolute;width:480px;padding:28px;border-radius:24px;text-align:center;opacity:0}}.cl{{left:30px;background:#00000055}}.cR{{left:570px;background:#00000040;border:2px solid {GOLD}}}
.cl i,.cR i{{display:block;font-style:normal;font-size:26px;color:{MUTE}}}.cl i{{color:#F6C6C6}}.cl b,.cR b{{display:block;{SG};font-size:54px;margin-top:6px}}.cl b{{color:{RED}}}.cR b{{color:{GRN}}}
#cta{{position:absolute;left:0;right:0;top:620px;text-align:center;opacity:0}}
.pill{{display:inline-block;padding:40px 64px;border-radius:999px;background:{GOLD};color:#1b1b1b;{SG};font-size:54px;box-shadow:0 0 70px {GOLD}88}}
.url{{margin-top:40px;{SG};font-size:48px}}
#endc{{position:absolute;left:0;right:0;top:640px;text-align:center}}.pis{{{SG};font-size:200px;letter-spacing:12px;color:{INK};text-shadow:0 0 50px {GOLD}66;opacity:0}}
.ep{{font-size:34px;color:{MUTE};margin-top:40px;opacity:0}}.el{{height:76px;margin-top:14px;opacity:0}}
"""
html = f"""<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<title>Collections Agent</title>
<script src="assets/vendor/gsap.min.js"></script>
<style>{CSS}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
{DESKL}
{HUD}
{SKYL}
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
