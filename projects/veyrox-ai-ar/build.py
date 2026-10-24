"""Generates index.html and timeline.json for the Veyrox AI Arabic reel (script v3, beat-flip type + glass UI blend).

Timing comes from the measured track (Let's Move, 120.2 BPM):
  * build-up pulses  b(k) = 0.238 + 0.4992 k   (hook, pain flips, turn)
  * drop pulses      d(k) = 6.5   + 0.4992 k   (reveal, benefits, CTA, end card); the drop's first hit lands at 6.5 s
Arabic is animated per WORD only (never per letter) so the joined letters stay intact.
Run:  python3 build.py   then  python3 ../../scripts/sfx_plan.py . --profile punchy ; python3 ../../scripts/mixdown.py .
"""
import json
import math
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
SH = 9                                                # the reveal runs 9 beats longer than in script v2 (8 s instead of 3.5 s, about 1.5 s per step)
P, A0, DROP = 0.4992, 0.238, 6.5
W, H = 1080, 1920
DUR = round(6.5 + 0.4992 * (25 + SH) + 2.5, 2)       # end card holds 2.5 s
b = lambda k: round(A0 + P * k, 3)
d = lambda k: round(DROP + P * k, 3)

DARK, DARK2, LIGHT, INK = "#04141C", "#072734", "#CFF3FF", "#04141C"
PAPER, PINK, REDINK, BLACKINK = "#EFE7D6", "#E2D6BD", "#D8321F", "#14110F"   # the grunge-paper beat
YELLOW, CHAR = "#F8D90F", "#333333"                                           # the yellow flat infographic beat (library: yellow-flat-infographic-story)
VIOLET, V_DEEP, V_MID, V_LAV = "#270442", "#0D001D", "#461A6C", "#C6B0D8"     # the duotone silhouette beat (library: duotone-silhouette-story-short)
CYAN, AQUA, WHITE = "#19B6FF", "#2DEBD0", "#F2FBFF"

# ---------------- timeline of scenes ----------------
HOOK_T = [0.0, b(0), b(1), b(2)]                       # four words
SCENES = [  # id, start, end, bg
    ("hook", 0.0, b(3), DARK),
    ("p1", b(3), b(4), LIGHT), ("p2", b(4), b(5), DARK), ("p3", b(5), b(6), LIGHT), ("p4", b(6), b(7), DARK),
    ("q", b(7), b(9), LIGHT),
    ("turn", b(9), DROP, PAPER),
    ("rev", DROP, d(7 + SH), DARK),
    ("b1", d(7 + SH), d(9 + SH), DARK), ("b2", d(9 + SH), d(11 + SH), LIGHT), ("b3", d(11 + SH), d(13 + SH), DARK), ("b4", d(13 + SH), d(17 + SH), YELLOW),
    ("b5", d(17 + SH), d(21 + SH), VIOLET),
    ("cta", d(21 + SH), d(25 + SH), DARK),
    ("end", d(25 + SH), DUR, DARK),
]
S = {s[0]: s for s in SCENES}
EV = []  # sound events: written to timeline.json


def ev(t, kind, intensity=2, label=None, t_end=None, sound=None, note=None):
    e = {"t": round(t, 3), "kind": kind, "intensity": intensity}
    if sound:
        e["sound"] = sound
    if note is not None:
        e["note"] = note
    if label:
        e["label"] = label
    if t_end is not None:
        e["t_end"] = round(t_end, 3)
    EV.append(e)


# ---------------- text fitting (real browser measurements, cached) ----------------
WCACHE = HERE / "text_widths.json"
_W = json.loads(WCACHE.read_text()) if WCACHE.exists() else {}


def width100(text, font="Alexandria", weight="800"):
    """Rendered width of the text at 100px in the given font, measured in headless Chrome (cached)."""
    key = text if font == "Alexandria" else f"{font}|{weight}|{text}"
    if key not in _W:
        out = subprocess.run(["node", str(HERE / "measure_text.mjs"), json.dumps([text], ensure_ascii=False), font, weight], capture_output=True, text=True, check=True).stdout
        _W[key] = json.loads(out.strip().splitlines()[-1])[text]
        WCACHE.write_text(json.dumps(_W, ensure_ascii=False, indent=0))
    return _W[key]


MAXW = 920  # keeps every word inside the 1080 frame with a 80px margin each side, also while it scales up during a slam


def fit(text, size, maxw=MAXW, font="Alexandria", weight="800"):
    return min(size, int(maxw / width100(text, font, weight) * 100))


# ---------------- html helpers ----------------
def wd(id_, text, size, color, echo=True, extra="", maxw=MAXW, font="Alexandria", weight="800"):
    """An Arabic word or phrase with its faded mirrored echo underneath (the reference's signature)."""
    size = fit(text, size, maxw, font, weight)
    if font != "Alexandria":
        extra += f"font-family:'{font}',serif;font-weight:{weight};"
    e = f'<span class="e" aria-hidden="true" data-layout-ignore>{text}</span>' if echo else ""
    return f'<div class="wd" id="{id_}" style="font-size:{size}px;color:{color};{extra}"><span class="m">{text}</span>{e}</div>'


def scene(id_, inner):
    _, s0, s1, _ = S[id_]
    return f'<div class="clip sc" id="sc_{id_}" data-start="{s0}" data-duration="{round(s1 - s0, 3)}" data-track-index="1">{inner}</div>'


def box(cls, x, y, w, h, style="", inner=""):
    return f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">{inner}</div>'


parts = []

# ---- HOOK: كل يوم نفس الشغل؟ ----
hook_words = ["كل", "يوم", "نفس", "الشغل؟"]
HS = int(min(250, (MAXW - 44) / ((width100("كل") + width100("يوم")) / 100)))   # "كل يوم" shares one line
parts.append(scene("hook", f'''
  <div class="stack" style="top:470px">
    <div class="line">{wd("h0", "كل", HS, CYAN, echo=False)}{wd("h1", "يوم", HS, CYAN, echo=False)}</div>
    <div class="line">{wd("h2", "نفس", 250, CYAN, echo=False)}</div>
    <div class="line">{wd("h3", "الشغل؟", 250, AQUA, echo=True)}</div>
  </div>'''))
for i, (t, snd, inten) in enumerate(zip(HOOK_T, ["hit_s", "hit_s", "hit_m", "hit_l"], [1, 1, 2, 3])):
    ev(t, "slam", inten, label=hook_words[i], sound=snd)          # the hook builds: light, light, medium, heavy

# ---- PAIN: four hard flips with a UI fragment behind each ----
def bubbles():
    r = ""
    for i, (x, y, w, rot, side) in enumerate([(90, 250, 520, -4, 0), (380, 420, 600, 3, 1), (140, 1280, 640, 2, 0), (330, 1460, 560, -3, 1), (110, 1630, 480, 4, 0)]):
        r += box("frag bub", x, y, w, 110, f"transform:rotate({rot}deg);border-radius:{50 if side else 50}px;", "")
    return r


def cards():
    r = ""
    for i, (x, y, rot) in enumerate([(70, 190, -6), (400, 340, 5), (740, 230, -3), (160, 1330, 4), (520, 1480, -5), (800, 1300, 6)]):
        r += box("frag card", x, y, 250, 150, f"transform:rotate({rot}deg);", '<i class="av"></i><b></b><b class="s"></b>')
    return r


def files():
    r = ""
    for i, (x, y, rot) in enumerate([(80, 230, -18), (420, 150, 14), (770, 300, -8), (130, 1350, 12), (480, 1540, -15), (790, 1400, 20), (300, 1230, 7)]):
        r += box("frag file", x, y, 170, 215, f"transform:rotate({rot}deg);", "<b></b><b class='s'></b><b class='s'></b>")
    return r


def rows():
    r = ""
    for i in range(6):
        y = 1270 + i * 100
        r += box("frag row", 150, y, 780, 78, "", "<i></i><b></b>")
    r += box("frag row", 150, 240, 780, 78, "", "<i></i><b></b>") + box("frag row", 150, 345, 780, 78, "", "<i></i><b></b>")
    return r


pain = [("p1", "رسايل", "بتضيع", bubbles()), ("p2", "عملاء", "بتتنسي", cards()), ("p3", "ملفات", "متلخبطة", files()), ("p4", "شغل", "بيتكرر", rows())]
for pid, l1, l2, frag in pain:
    ink = INK if S[pid][3] == LIGHT else WHITE
    parts.append(scene(pid, f'<div class="fr">{frag}</div><div class="stack" style="top:640px"><div class="line">{wd(pid + "a", l1, 215, ink, False)}</div><div class="line">{wd(pid + "b", l2, 215, ink, False)}</div></div>'))
    # each flip sounds like what it says: a message ping, a wrong-answer buzz, shuffled paper, a ticking clock
    ev(S[pid][1], "cut", 2, label=l1 + " " + l2, sound={"p1": "message_in", "p2": "wrong", "p3": "paper", "p4": "clock"}[pid])
ev(S["p3"][1], "glitch", 1, label="files a mess", sound="glitch")

# ---- QUESTION: one word, "مزهقتش؟" (haven't you had enough?) ----
QS = fit("مزهقتش؟", 330, 940)
parts.append(scene("q", f'''
  <div class="stack" style="top:770px"><div class="line">{wd("qw", "مزهقتش؟", 330, INK, True, maxw=940)}</div></div>'''))
ev(b(7), "slam", 2, label="مزهقتش؟", sound="hit_m")
ev(b(8), "cut", 2, label="question flips", sound="wrong")

# ---- SOLUTION LEAD-IN: «تعالى أقولك الحل», grunge-paper editorial style (a deliberate break from the rest of the video) ----
RK = "Rakkas"
TS = min(fit("تعالى", 262, 880, RK, "400"), fit("أقولك", 262, 880, RK, "400"), fit("الحل", 262, 880, RK, "400"))
LH = int(TS * 1.28)
STACK_TOP = 400
dust = "".join(f'<i class="dust" style="left:{(i * 197) % 1040}px;top:{(i * 331) % 1880}px;width:{2 + i % 4}px;height:{2 + i % 3}px;opacity:{0.25 + (i % 5) / 12:.2f}"></i>' for i in range(46))
jag = lambda n, seed: ",".join(f"{100 - (seed * (i + 3) * 7) % 9}% {int(100 * i / n)}%" for i in range(n + 1))
left_edge = ",".join(f"{(i * 5 + 3) % 8}% {int(100 * i / 10)}%" for i in range(11))
right_edge = ",".join(f"{100 - (i * 7 + 2) % 9}% {int(100 - 100 * i / 10)}%" for i in range(11))
matte_clip = f"polygon({left_edge},{right_edge})"
bx0, bx1, by0, by1 = 80, 1000, STACK_TOP - 30, STACK_TOP + 3 * LH + 10
bracket = lambda cls, x, y: f'<i class="bkt {cls}" style="left:{x}px;top:{y}px"></i>'
parts.append(scene("turn", f'''
  <svg class="grain" width="1080" height="1920" viewBox="0 0 1080 1920"><filter id="nz"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="11"/><feColorMatrix values="0 0 0 0 0.2  0 0 0 0 0.15  0 0 0 0 0.1  0 0 0 0.9 0"/></filter><rect width="1080" height="1920" filter="url(#nz)" opacity="0.28"/></svg>
  <div class="vig"></div>{dust}
  <div class="stack" style="top:{STACK_TOP}px">
    <div class="line">{wd("t0", "تعالى", TS, BLACKINK, False, font=RK, weight="400", maxw=880)}</div>
    <div class="line">{wd("t1", "أقولك", TS, BLACKINK, False, font=RK, weight="400", maxw=880)}</div>
    <div class="line"><div class="mwrap"><i class="matte" id="matte" style="clip-path:{matte_clip}"></i>{wd("t2", "الحل", TS, PAPER, False, font=RK, weight="400", maxw=880)}</div></div>
  </div>
  <svg class="doodle" width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <path id="scr" d="M250 {STACK_TOP + LH + int(LH*0.92)} C 330 {STACK_TOP + LH + int(LH*0.98)}, 410 {STACK_TOP + LH + int(LH*0.86)}, 500 {STACK_TOP + LH + int(LH*0.95)} S 700 {STACK_TOP + LH + int(LH*0.88)}, 830 {STACK_TOP + LH + int(LH*0.94)}" stroke="{REDINK}" stroke-width="14"/>
    <path id="arw" d="M300 {by1 + 130} C 330 {by1 + 330}, 560 {by1 + 260}, 640 {by1 + 470}" stroke="{BLACKINK}" stroke-width="12"/>
    <path id="arh" d="M590 {by1 + 420} L 645 {by1 + 490} L 700 {by1 + 410}" stroke="{BLACKINK}" stroke-width="12"/>
    <g id="st1" stroke="{REDINK}" stroke-width="9"><path d="M140 300 v70 M105 335 h70 M115 310 l50 50 M165 310 l-50 50"/></g>
    <g id="st2" stroke="{BLACKINK}" stroke-width="8"><path d="M930 {by1 + 120} v60 M900 {by1 + 150} h60 M908 {by1 + 128} l44 44 M952 {by1 + 128} l-44 44"/></g>
  </svg>
  {bracket("tl", bx0, by0)}{bracket("tr", bx1 - 70, by0)}{bracket("bl", bx0, by1 - 70)}{bracket("br", bx1 - 70, by1 - 70)}
  <i class="wipe" id="wipe" style="clip-path:polygon({left_edge},{right_edge})"></i>
  <i class="ink" id="ink"></i>'''))
# sounds: brush wipe, three words, scribble, matte swish, arrow, and the ink circle that swallows the paper into the drop
ev(b(9), "transition", 2, label="brush wipe", sound="brush")
ev(b(9) + 0.25, "cut", 2, label="تعالى", sound="paper")
ev(b(10), "cut", 2, label="أقولك", sound="paper")
ev(b(10) + 0.2, "type", 1, label="underline scribble", t_end=b(10) + 0.45, sound="scribble")
ev(b(11) - 0.1, "transition", 1, label="red matte", sound="whoosh_s")
ev(b(11), "slam", 2, label="الحل", sound="hit_m")
ev(b(11) + 0.05, "pop", 1, label="brackets", sound="card_in")
ev(b(12), "type", 1, label="arrow", t_end=b(12) + 0.26, sound="scribble")
ev(b(12), "notify", 1, label="doodle star", sound="ping", note=1)
ev(b(9) + 0.1, "riser", 2, label="riser", t_end=DROP)
ev(DROP - 0.05, "transition", 2, label="ink swallows the page", sound="suck")

# ---- REVEAL on the drop: AI + CRM demo ----
chat = f'''
  <div class="glass" id="chat" style="left:110px;top:455px;width:860px;height:470px">
    <div class="ch-h"><i class="av"></i><span class="ar">عميل جديد</span><span class="live">LIVE</span></div>
    <div class="bub user" id="bu"><span class="ar">ممكن أعرف الأسعار؟</span></div>
    <div class="typing" id="typ"><i></i><i></i><i></i></div>
    <div class="bub ai" id="ba"><i class="spark"></i><span class="ar">أكيد! هبعتلك التفاصيل دلوقتي</span></div>
  </div>'''
crm = f'''
  <div class="glass" id="crm" style="left:110px;top:1010px;width:860px;height:430px">
    <div class="cr-h"><span class="ar">خط المبيعات</span><span class="pill">CRM</span></div>
    <div class="cols"><div class="col"><span class="ar">جديد</span></div><div class="col"><span class="ar">متابعة</span></div><div class="col won"><span class="ar">تم البيع</span></div></div>
    <div class="lead" id="lead"><i class="av"></i><span class="ar">أحمد</span><i class="tick" id="tick"></i>
      <div class="auto" id="auto"><i class="spark"></i><span class="ar">متابعة تلقائية</span></div></div>
  </div>'''
parts.append(scene("rev", f'''
  <div class="glow"></div>
  <div class="head" style="top:150px">{wd("r0", "ذكاء اصطناعي", 112, CYAN, False)}<span class="chip" id="rchip">+ CRM</span></div>
  <i class="sweep" id="sweep"></i>
  {chat}
  <i class="conn" id="conn"><i class="pk" id="pk"></i></i>
  {crm}
  <div class="steps" id="steps"><i id="st1"></i><i id="st2"></i><i id="st3"></i><i id="st4"></i></div>
  <div class="cap">
    <div class="capw" id="cap1">{wd("k1", "عميل بيسأل", 100, WHITE, False)}</div>
    <div class="capw" id="cap2">{wd("k2", "الـ AI بيرد فورًا", 100, AQUA, False)}</div>
    <div class="capw" id="cap3">{wd("k3", "بيتسجل في الـ CRM", 100, WHITE, False)}</div>
    <div class="capw" id="cap4">{wd("k4", "ويتابعه أوتوماتيك", 100, AQUA, False)}</div>
    <div class="capw" id="cap5">{wd("k5", "شغلك بيمشي لوحده", 100, CYAN, True)}</div>
  </div>'''))
ev(DROP, "drop", 3, label="reveal", sound="drop")
ev(d(1), "pop", 2, label="chat card", sound="card_in")
ev(d(2), "pop", 2, label="customer message", sound="message_in")
for i, dt in enumerate((0.0, 0.17, 0.34)):
    ev(d(3) + dt, "pop", 1, label="typing dot", sound="typing_dot", note=i)
ev(d(4), "notify", 2, label="AI reply", sound="ai_reply")
ev(d(6), "click", 2, label="send to CRM", sound="connect")
ev(d(7), "pop", 2, label="CRM card", sound="card_in")
ev(d(7) + 0.28, "pop", 2, label="lead appears", sound="bubble_note", note=4)
ev(d(10), "click", 2, label="lead moves to follow-up", sound="stage_move", note=1)
ev(d(11), "notify", 1, label="auto follow-up chip", sound="ping", note=3)
ev(d(13), "click", 2, label="lead moves to won", sound="stage_move", note=3)
ev(d(13) + 0.3, "notify", 3, label="won", sound="won")

# ---- BENEFITS (one per 2 beats) ----
def svg(inner, w=700, h=700):
    return f'<svg class="ic" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'


def benefit(bid, text, icon, color_ink, accent):
    return scene(bid, f'<div class="stack" style="top:300px"><div class="line">{wd(bid + "w", text, 215, accent, True)}</div></div><div class="icwrap">{icon}</div>')


# b1: clock winding back + tasks ticking
clock = svg(f'''
  <circle cx="350" cy="350" r="250" stroke="{CYAN}" stroke-width="16" opacity=".95"/>
  <g id="b1ticks" stroke="{CYAN}" stroke-width="10">{"".join(f'<line x1="350" y1="120" x2="350" y2="145" transform="rotate({a} 350 350)"/>' for a in range(0, 360, 30))}</g>
  <line id="b1hand" x1="350" y1="350" x2="350" y2="170" stroke="{AQUA}" stroke-width="18"/>
  <line id="b1hand2" x1="350" y1="350" x2="350" y2="235" stroke="{WHITE}" stroke-width="16"/>
  <circle cx="350" cy="350" r="22" fill="{AQUA}" stroke="none"/>''')
parts.append(benefit("b1", "وفّر وقتك", clock, WHITE, CYAN))
# b2: checklist filling + progress
ck = ""
for i in range(4):
    y = 60 + i * 130
    ck += f'<rect x="60" y="{y}" width="580" height="96" rx="26" stroke="{INK}" stroke-width="8" fill="none"/><circle id="b2c{i}" cx="570" cy="{y + 48}" r="30" stroke="{INK}" stroke-width="8"/><path id="b2k{i}" d="M552 {y + 48} l14 14 l26 -30" stroke="{INK}" stroke-width="10" opacity="0"/><rect x="110" y="{y + 38}" width="{300 - i * 30}" height="20" rx="10" fill="{INK}" opacity=".35" stroke="none"/>'
ck += f'<rect x="60" y="610" width="580" height="30" rx="15" stroke="{INK}" stroke-width="6" fill="none"/><rect id="b2bar" x="64" y="614" width="572" height="22" rx="11" fill="{CYAN}" stroke="none"/>'
parts.append(benefit("b2", "إنتاجية أعلى", svg(ck), INK, INK))
# b3: growth line + won badge
gl = f'''
  <path d="M60 620 H640" stroke="{CYAN}" stroke-width="6" opacity=".35"/><path d="M60 60 V620" stroke="{CYAN}" stroke-width="6" opacity=".35"/>
  <polyline id="b3line" points="80,560 200,470 300,500 420,330 530,260 640,110" stroke="{AQUA}" stroke-width="22"/>
  <path id="b3arrow" d="M590 100 L650 100 L650 160" stroke="{AQUA}" stroke-width="22"/>'''
parts.append(benefit("b3", "مبيعات أكتر", svg(gl) + '<div class="badge" id="b3badge"><i class="tick on"></i><span class="ar">تم البيع</span></div>', WHITE, CYAN))
# b4 «كبّر شغلك»: yellow flat infographic. Coin stacks grow like a bar chart, shops multiply, a dashed trend line climbs.
COLX = [190, 360, 530, 700, 870]
NCOIN = [1, 2, 4, 6, 9]
BASE, STEP = 1640, 34
coin_svg, tops = "", []
for i, (cx, n) in enumerate(zip(COLX, NCOIN)):
    for k in range(n):
        y = BASE - 30 - k * STEP
        coin_svg += (f'<g transform="translate({cx},{y})"><g id="cn{i}_{k}"><path d="M-70 0 v30 a70 20 0 0 0 140 0 v-30" fill="{YELLOW}" stroke="{CHAR}" stroke-width="6" stroke-linejoin="round"/>'
                     f'<ellipse cx="0" cy="0" rx="70" ry="20" fill="{YELLOW}" stroke="{CHAR}" stroke-width="6"/><ellipse cx="0" cy="0" rx="38" ry="10" fill="none" stroke="{CHAR}" stroke-width="4"/></g></g>')
    tops.append((cx, BASE - 30 - (n - 1) * STEP))
trend = "M" + " L".join(f"{x} {y - 95}" for x, y in tops)
YLEN = int(sum(math.dist((tops[i][0], tops[i][1] - 95), (tops[i + 1][0], tops[i + 1][1] - 95)) for i in range(len(tops) - 1))) + 10
shop = lambda i, x: (f'<svg class="shop" id="sh{i}" style="left:{x}px;top:540px" width="190" height="200" viewBox="0 0 190 200" fill="none" stroke="{CHAR}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round">'
                     f'<path d="M20 70 L35 20 H155 L170 70 Z" fill="#fff"/><path d="M20 70 q18 24 37 0 q19 24 38 0 q19 24 38 0 q19 24 37 0" fill="{CHAR}"/><rect x="30" y="86" width="130" height="96" fill="#fff"/>'
                     f'<rect x="78" y="116" width="40" height="66" fill="{YELLOW}"/><rect x="42" y="102" width="26" height="26" fill="{YELLOW}"/><rect x="126" y="102" width="26" height="26" fill="{YELLOW}"/></svg>')
parts.append(scene("b4", f'''
  <div class="yw" id="yw">
    <svg class="ylines" width="1080" height="1920" viewBox="0 0 1080 1920"><path d="M0 150 H1080 M0 1790 H1080" stroke="{CHAR}" stroke-width="5" stroke-dasharray="26 18"/><path id="ydiag" d="M0 853 L1080 760" stroke="{CHAR}" stroke-width="5" stroke-dasharray="26 18"/></svg>
    <div class="ypanel"></div>
    <div class="stack" style="top:250px"><div class="line">{wd("b4w", "كبّر شغلك", 215, CHAR, False)}</div></div>
    {shop(0, 150)}{shop(1, 445)}{shop(2, 740)}
    <svg class="ychart" width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="M90 {BASE} H990" stroke="{CHAR}" stroke-width="8"/>{coin_svg}
      <path id="ytrend" d="{trend}" stroke="{CHAR}" stroke-width="9"/>
      <path id="yarr" d="M{tops[-1][0] - 52} {tops[-1][1] - 95 + 6} L{tops[-1][0] + 16} {tops[-1][1] - 140} L{tops[-1][0] + 26} {tops[-1][1] - 62}" stroke="{CHAR}" stroke-width="11"/>
    </svg>
  </div>'''))

# b5 «من غير وجع دماغ»: duotone silhouette story. A stressed figure under a storm scribble relaxes as the scribble straightens into a line.
# The whole figure is drawn by one function of the scene-local time (render5), so it is exact under any seek.
parts.append(scene("b5", f'''
  <div class="vw" id="vw">
    <div class="vbg"></div><div class="vvig"></div>
    <div class="vcap" id="vcap">{wd("b5w", "من غير وجع دماغ", 150, "#EDE3F7", False)}</div>
    <svg class="vfig" width="1080" height="1920" viewBox="0 0 1080 1920" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <g transform="translate(540 1330) scale(1.3) translate(-540 -1330)">
      <defs><radialGradient id="halog"><stop offset="0" stop-color="{V_LAV}" stop-opacity=".75"/><stop offset="1" stop-color="{V_LAV}" stop-opacity="0"/></radialGradient></defs>
      <circle id="halo" cx="540" cy="1060" r="420" fill="url(#halog)" opacity="0"/>
      <path id="tangle" d="M390 900 C 440 780, 570 980, 630 840 S 740 760, 700 890 S 520 780, 470 910 S 610 990, 680 905 S 560 830, 430 850" stroke="{V_LAV}" stroke-width="11"/>
      <path id="calmline" d="M360 880 H720" stroke="#2DEBD0" stroke-width="16"/><circle id="calmdot" cx="720" cy="880" r="22" fill="#2DEBD0" stroke="none" opacity="0"/>
      <g id="drops" fill="{V_LAV}" stroke="none"><path id="d0" d="M0 0 q-14 22 0 32 q14 -10 0 -32z"/><path id="d1" d="M0 0 q-14 22 0 32 q14 -10 0 -32z"/><path id="d2" d="M0 0 q-14 22 0 32 q14 -10 0 -32z"/></g>
      <rect x="395" y="1160" width="290" height="300" rx="46" fill="#1a0838" stroke="none"/>
      <path id="torso" d="" fill="#0B0420" stroke="{V_LAV}" stroke-width="3"/>
      <rect id="neck" x="512" y="1120" width="56" height="80" fill="#0B0420" stroke="none"/>
      <circle id="head" cx="540" cy="1085" r="60" fill="#0B0420" stroke="{V_LAV}" stroke-width="3"/>
      <path id="armL" d="" stroke="#0B0420" stroke-width="46"/><path id="armR" d="" stroke="#0B0420" stroke-width="46"/>
      <circle id="handL" r="30" fill="#0B0420" stroke="none"/><circle id="handR" r="30" fill="#0B0420" stroke="none"/>
      <rect x="130" y="1440" width="820" height="46" rx="6" fill="#0B0420" stroke="{V_LAV}" stroke-width="3"/><rect x="190" y="1486" width="40" height="330" fill="#0B0420" stroke="none"/><rect x="850" y="1486" width="40" height="330" fill="#0B0420" stroke="none"/>
      <path d="M410 1440 L430 1330 H650 L670 1440 Z" fill="#0B0420" stroke="{V_LAV}" stroke-width="3"/><circle cx="540" cy="1385" r="13" fill="{V_LAV}" stroke="none"/>
      <g id="cup" opacity="0"><rect x="716" y="1384" width="62" height="56" rx="8" fill="#0B0420" stroke="{V_LAV}" stroke-width="3"/><path d="M778 1396 q28 4 0 34" stroke="{V_LAV}" stroke-width="6"/>
        <path id="st0" d="M734 1366 q-14 -22 0 -42 q14 -20 0 -40" stroke="{V_LAV}" stroke-width="5"/><path id="st1" d="M760 1366 q-14 -22 0 -42 q14 -20 0 -40" stroke="{V_LAV}" stroke-width="5"/></g>
      </g>
    </svg>
  </div>'''))
benefit_words = ["وفّر وقتك", "إنتاجية أعلى", "مبيعات أكتر", "كبّر شغلك", "من غير وجع دماغ"]
B = [S[x][1] for x in ("b1", "b2", "b3", "b4", "b5")]
for i, t in enumerate(B[:3]):
    ev(t, "slam", 2, label=benefit_words[i], sound="hit_m")
ev(B[3] + 0.05, "slam", 1, label=benefit_words[3], sound="hit_s")
ev(B[4] + 0.2, "slam", 1, label=benefit_words[4], sound="hit_s")
ev(B[0] + 0.2, "click", 1, label="clock ticks", sound="clock")
ev(B[0] + 0.7, "click", 1, label="clock ticks", sound="clock")
for i in range(4):
    ev(B[1] + 0.15 + i * 0.2, "click", 1, label=f"check {i + 1}", sound="tick_note", note=i)
ev(B[1] + 0.05, "riser", 1, label="bar fills", t_end=B[1] + 0.95, sound="grow")
ev(B[2] + 0.05, "riser", 1, label="growth line", t_end=B[2] + 0.7, sound="grow")
ev(B[2] + 0.62, "notify", 2, label="won badge", sound="chime_big")
# b4: yellow infographic. A panel slides in, shops appear one by one, coin stacks land column by column (rising notes), the trend line climbs
ev(B[3] - 0.0, "transition", 1, label="yellow panel slides in", sound="card_in")
for i in range(3):
    ev(B[3] + 0.3 + i * 0.22, "pop", 1, label=f"shop {i + 1}", sound="card_in" if i == 0 else "bubble_note", note=i + 2)
for i in range(5):
    ev(B[3] + 0.28 + i * 0.15 + NCOIN[i] * 0.026, "pop", 1, label=f"coin stack {i + 1}", sound="coin_note", note=i)
ev(B[3] + 1.1, "riser", 1, label="trend line climbs", t_end=B[3] + 1.6, sound="grow")
ev(B[3] + 1.62, "notify", 2, label="arrow lands", sound="ping", note=6)
# b5: duotone silhouette. Stress: heartbeat thumps and a glitchy stutter; calm: the scribble snaps into a line, an exhale, a soft note
ev(B[4] + 0.0, "transition", 2, label="violet scene slides in", sound="whoosh_m")
for i, tt in enumerate((0.15, 0.42, 0.66)):
    ev(B[4] + tt, "slam", 1, label=f"heartbeat {i + 1}", sound="heartbeat")
ev(B[4] + 0.3, "glitch", 1, label="stress stutter", sound="glitch")
ev(B[4] + 0.58, "glitch", 1, label="stress stutter", sound="glitch")
ev(B[4] + 0.9, "transition", 2, label="scribble snaps into a line", sound="snap_shut")
ev(B[4] + 1.0, "air", 1, label="exhale", sound="exhale")
ev(B[4] + 1.35, "notify", 2, label="calm", sound="chime_big")
ev(B[4] + 1.5, "notify", 1, label="steam note", sound="ping", note=3)

# ---- CTA ----
parts.append(scene("cta", f'''
  <div class="glow"></div>
  <div class="stack" style="top:330px"><div class="line">{wd("c0", "سيب كومنت", 190, WHITE, False)}</div></div>
  <div class="glass cbox" id="cbox" style="left:110px;top:770px;width:860px;height:150px">
    <i class="av"></i><div class="field"><span class="kw ar" id="kw">ابدأ</span><i class="caret" id="caret"></i></div><span class="post ar" id="post">نشر</span>
  </div>
  <div class="stack" style="top:1040px"><div class="line">{wd("c1", "وخد", 130, WHITE, False)}</div><div class="line">{wd("c2", "تجربتك المجانية", 150, AQUA, True)}</div></div>'''))
C = S["cta"][1]
ev(C, "transition", 2, label="cta in", sound="whoosh_m")
ev(C + 0.02, "slam", 2, label="سيب كومنت", sound="hit_m")
ev(C + 0.15, "pop", 1, label="comment box", sound="card_in")
ev(C + 0.5, "type", 1, label="ابدأ", t_end=C + 0.92)
ev(C + 0.93, "click", 2, label="post", sound="send")
ev(C + 1.0, "notify", 3, label="trial", sound="chime_big")
ev(C + 1.0, "slam", 2, label="تجربتك المجانية", sound="hit_m")

# ---- END CARD ----
parts.append(scene("end", f'''
  <div class="glow big"></div>
  <img class="lm" id="lm" src="assets/images/logo-mark.png" alt=""/>
  <img class="lw" id="lw" src="assets/images/logo-wordmark.png" alt=""/>
  <div class="lw e2" id="lwe" style="background:url(assets/images/logo-wordmark.png) center/100% 100% no-repeat;height:123px"></div>
  <div class="kwpill" id="kwp"><span class="ar">ابدأ</span></div>'''))
E = S["end"][1]
ev(E, "slam", 3, label="logo", sound="logo")
ev(E + 0.3, "transition", 1, label="wordmark", sound="whoosh_s")
ev(E + 0.45, "notify", 1, label="keyword pill", sound="ping", note=2)

# ---------------- css ----------------
CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:@DARK@}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;background:@DARK@;font-family:'Alexandria',sans-serif;letter-spacing:0;direction:rtl}
#bg{position:absolute;left:0;top:0;width:1080px;height:1920px;background:@DARK@}
#cam{position:absolute;left:0;top:0;width:1080px;height:1920px}
.sc{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden}
.glow{position:absolute;left:-200px;top:300px;width:1480px;height:1300px;border-radius:50%;background:radial-gradient(closest-side,rgba(25,182,255,.28),rgba(25,182,255,0));pointer-events:none}
.glow.big{top:200px;background:radial-gradient(closest-side,rgba(45,235,208,.28),rgba(25,182,255,0))}
.stack{position:absolute;left:0;width:1080px;display:flex;flex-direction:column;align-items:center;gap:0}
.line{display:flex;flex-direction:row;justify-content:center;align-items:flex-start;gap:44px;width:1080px}
.wd{position:relative;font-weight:800;line-height:1.28;white-space:nowrap;text-align:center}
.wd .m{display:block}
.wd .e{display:block;position:absolute;left:0;right:0;top:calc(100% - .34em);transform:scaleY(-1);opacity:.42;-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,.85),rgba(0,0,0,0) 62%);mask-image:linear-gradient(to bottom,rgba(0,0,0,.85),rgba(0,0,0,0) 62%)}
.ar{font-family:'Alexandria',sans-serif}
/* pain fragments */
.fr{position:absolute;left:0;top:0;width:1080px;height:1920px}
.frag{position:absolute;opacity:.30}
.bub{}
.frag.bub{background:@CYAN@;opacity:.33}
.frag.card{border:7px solid @CYAN@;border-radius:26px;display:flex;flex-direction:column;gap:16px;padding:22px;opacity:.5}
.frag.card .av,.av{display:block;width:46px;height:46px;border-radius:50%;background:@CYAN@}
.frag.card b{display:block;height:14px;border-radius:7px;background:@CYAN@;width:80%}
.frag.card b.s{width:50%}
.frag.file{border:7px solid @CYAN@;border-radius:14px;padding:30px 24px;display:flex;flex-direction:column;gap:18px;opacity:.5}
.frag.file b{display:block;height:14px;border-radius:7px;background:@CYAN@;width:90%}
.frag.file b.s{width:60%}
.frag.row{border:7px solid @CYAN@;border-radius:22px;display:flex;align-items:center;gap:24px;padding:0 26px;opacity:.5}
.frag.row i{display:block;width:38px;height:38px;border:7px solid @CYAN@;border-radius:10px}
.frag.row b{display:block;height:16px;border-radius:8px;background:@CYAN@;flex:1}
#sc_p1 .frag,#sc_p3 .frag{filter:none}
/* question */
/* grunge-paper beat */
.grain{position:absolute;left:0;top:0;mix-blend-mode:multiply;pointer-events:none}
.vig{position:absolute;left:0;top:0;width:1080px;height:1920px;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 55%,rgba(60,40,15,.28) 100%)}
.dust{position:absolute;border-radius:50%;background:#2a2118}
.mwrap{position:relative;padding:0 70px}
.matte{position:absolute;left:0;right:0;top:6%;bottom:2%;background:@REDINK@;transform-origin:100% 50%}
.mwrap .wd{position:relative}
.doodle{position:absolute;left:0;top:0;pointer-events:none}
.bkt{position:absolute;width:70px;height:70px;border:0 solid @BLACKINK@}
.bkt.tl{border-left-width:9px;border-top-width:9px}.bkt.tr{border-right-width:9px;border-top-width:9px}
.bkt.bl{border-left-width:9px;border-bottom-width:9px}.bkt.br{border-right-width:9px;border-bottom-width:9px}
.wipe{position:absolute;left:0;top:0;width:1300px;height:1920px;background:@REDINK@}
.ink{position:absolute;left:480px;top:900px;width:120px;height:120px;border-radius:50%;background:@DARK@;opacity:0}
/* reveal */
.head{position:absolute;left:0;width:1080px;display:flex;flex-direction:column;align-items:center;gap:6px}
.chip{display:block;direction:ltr;font-weight:800;font-size:76px;color:@DARK@;background:@AQUA@;border-radius:60px;padding:6px 40px 10px;margin-top:6px;font-family:'Alexandria',sans-serif}
.sweep{position:absolute;left:-700px;top:120px;width:560px;height:360px;background:linear-gradient(90deg,rgba(25,182,255,0),rgba(120,230,255,.9),rgba(25,182,255,0));filter:blur(18px);transform:skewX(-14deg);opacity:0}
.glass{position:absolute;border-radius:40px;border:3px solid rgba(25,182,255,.7);background:linear-gradient(160deg,rgba(25,182,255,.20),rgba(7,39,52,.88));box-shadow:0 0 70px rgba(25,182,255,.30),inset 0 0 50px rgba(25,182,255,.10);overflow:hidden}
.ch-h,.cr-h{position:absolute;left:34px;right:34px;top:26px;height:70px;display:flex;align-items:center;gap:20px;font-size:40px;font-weight:700;color:@WHITE@}
.live{margin-right:auto;direction:ltr;font-size:28px;font-weight:800;color:@DARK@;background:@AQUA@;border-radius:30px;padding:2px 16px}
.pill{margin-right:auto;direction:ltr;font-size:30px;font-weight:800;color:@DARK@;background:@AQUA@;border-radius:30px;padding:2px 20px}
.bub.user,.bub.ai{position:absolute;display:flex;align-items:center;gap:16px;border-radius:34px;padding:0 34px;height:100px;font-size:42px;font-weight:600;color:@WHITE@;white-space:nowrap}
.bub.user{right:34px;top:130px;background:rgba(25,182,255,.28);border:3px solid rgba(25,182,255,.7)}
.bub.ai{left:34px;top:270px;background:rgba(45,235,208,.16);border:3px solid @AQUA@}
.spark{display:block;width:34px;height:34px;background:@AQUA@;clip-path:polygon(50% 0,62% 38%,100% 50%,62% 62%,50% 100%,38% 62%,0 50%,38% 38%)}
.conn{position:absolute;left:538px;top:925px;width:6px;height:85px;background:linear-gradient(@AQUA@,@CYAN@);box-shadow:0 0 24px 6px rgba(45,235,208,.5);transform-origin:50% 0}
.pk{position:absolute;left:-9px;top:-12px;width:24px;height:24px;border-radius:50%;background:@WHITE@;box-shadow:0 0 24px 8px rgba(242,251,255,.8)}
.cols{position:absolute;left:34px;right:34px;top:116px;bottom:34px;display:flex;flex-direction:row;gap:18px}
.col{flex:1;border-radius:26px;background:rgba(4,20,28,.55);border:2px dashed rgba(25,182,255,.55);display:flex;justify-content:center;padding-top:16px;font-size:34px;font-weight:700;color:rgba(242,251,255,.85)}
.col.won{border-color:@AQUA@;background:rgba(45,235,208,.10)}
.lead{position:absolute;right:56px;top:226px;width:230px;height:104px;border-radius:26px;background:@CYAN@;display:flex;align-items:center;gap:14px;padding:0 20px;font-size:38px;font-weight:800;color:@DARK@;box-shadow:0 0 40px rgba(25,182,255,.6)}
.lead .av{background:@DARK@;width:44px;height:44px}
.tick{display:block;width:44px;height:44px;border-radius:50%;background:@AQUA@;position:relative;margin-right:auto}
.tick:after{content:"";position:absolute;left:12px;top:8px;width:12px;height:22px;border:solid @DARK@;border-width:0 6px 6px 0;transform:rotate(40deg)}
.cap{position:absolute;left:0;top:1560px;width:1080px;height:200px}
.capw{position:absolute;left:0;top:0;width:1080px;display:flex;justify-content:center;opacity:0}
.steps{position:absolute;left:0;top:1498px;width:1080px;display:flex;justify-content:center;gap:22px}
.steps i{display:block;width:22px;height:22px;border-radius:50%;border:4px solid rgba(25,182,255,.55);background:transparent}
.typing{position:absolute;left:34px;top:290px;display:flex;gap:12px;padding:20px 28px;border-radius:34px;border:3px solid @AQUA@;background:rgba(45,235,208,.16);opacity:0}
.typing i{display:block;width:18px;height:18px;border-radius:50%;background:@AQUA@}
.lead .auto{position:absolute;right:-20px;top:116px;display:flex;align-items:center;gap:10px;white-space:nowrap;border-radius:30px;padding:8px 20px;background:rgba(45,235,208,.18);border:3px solid @AQUA@;font-size:30px;font-weight:700;color:@WHITE@;opacity:0}
.lead .auto .spark{width:26px;height:26px}
/* benefits */
.icwrap{position:absolute;left:0;top:760px;width:1080px;display:flex;justify-content:center;align-items:center}
.badge{position:absolute;right:140px;top:1240px;display:flex;align-items:center;gap:16px;background:@AQUA@;border-radius:50px;padding:14px 34px;font-size:48px;font-weight:800;color:@DARK@}
.badge .tick{background:@DARK@;margin:0;width:50px;height:50px}.badge .tick:after{border-color:@AQUA@;left:14px;top:9px}
/* cta */
.cbox{padding:0}
.cbox .av{position:absolute;right:36px;top:52px;width:46px;height:46px;background:@CYAN@}
.field{position:absolute;right:112px;left:190px;top:34px;height:82px;border-radius:44px;background:rgba(4,20,28,.7);border:2px solid rgba(25,182,255,.5);display:flex;align-items:center;padding:0 28px;gap:6px}
.kw{font-size:54px;font-weight:800;color:@CYAN@}
.caret{display:block;width:5px;height:50px;background:@WHITE@;border-radius:3px}
.post{position:absolute;left:34px;top:46px;font-size:36px;font-weight:800;color:@CYAN@}
/* end */
.lm{position:absolute;left:360px;top:520px;width:360px;height:auto}
.lw{position:absolute;left:190px;top:900px;width:700px;height:auto}
.e2{opacity:.28;transform:scaleY(-1);-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,.9),rgba(0,0,0,0) 55%);mask-image:linear-gradient(to bottom,rgba(0,0,0,.9),rgba(0,0,0,0) 55%)}
.lw.e2{top:1018px}
.kwpill{position:absolute;left:0;top:1360px;width:1080px;display:flex;justify-content:center}
.yw,.vw{position:absolute;left:0;top:0;width:1080px;height:1920px}
.ylines,.ychart,.vfig{position:absolute;left:0;top:0}
.ypanel{position:absolute;left:0;top:760px;width:1080px;height:1160px;background:#fff;clip-path:polygon(0 8%,100% 0,100% 100%,0 100%)}
.shop{position:absolute}
.vbg{position:absolute;left:0;top:0;width:1080px;height:1920px;background:linear-gradient(180deg,#461A6C 0%,#270442 45%,#0D001D 100%)}
.vvig{position:absolute;left:0;top:0;width:1080px;height:1920px;background:radial-gradient(ellipse at 50% 55%,rgba(0,0,0,0) 40%,rgba(5,0,15,.55) 100%)}
.vcap{position:absolute;left:0;top:250px;width:1080px;display:flex;justify-content:center}
.kwpill span{display:block;font-size:84px;font-weight:800;color:@CYAN@;border:6px solid @CYAN@;border-radius:80px;padding:6px 76px 14px;box-shadow:0 0 50px rgba(25,182,255,.4)}
#flash{position:absolute;left:0;top:0;width:1080px;height:1920px;background:#fff;opacity:0;pointer-events:none;z-index:50}
"""
for k, v in {"DARK": DARK, "CYAN": CYAN, "AQUA": AQUA, "WHITE": WHITE, "INK": INK, "REDINK": REDINK, "BLACKINK": BLACKINK, "PAPER": PAPER}.items():
    CSS = CSS.replace(f"@{k}@", v)

# ---------------- js ----------------
T = {
    "hook": HOOK_T, "hook_end": b(3), "pain": [S[p][1] for p in ("p1", "p2", "p3", "p4")], "q": [b(7), b(8)], "turn": b(9), "tb": [b(9), b(10), b(11), b(12)],
    "drop": DROP, "d": [d(k) for k in range(0, 36)], "ben": [S[x][1] for x in ("b1", "b2", "b3", "b4", "b5")],
    "cta": S["cta"][1], "key": S["cta"][1] + 0.5, "trial": S["cta"][1] + 1.0, "end": S["end"][1], "rev_end": S["rev"][2],
}
BG = [[0.0, DARK]] + [[s[1], s[3]] for s in SCENES[1:]]
BG.append([b(8), DARK])                       # the question word flips from light to dark on the second beat
BG.sort(key=lambda x: x[0])
JS = """
const T = @T@;
const BG = @BG@;
const tl = gsap.timeline({paused:true});
const q = (s) => document.querySelector(s);
tl.set('#cam',{x:0,y:0},0); tl.set('#flash',{opacity:0},0);
BG.forEach(([t,c]) => tl.set('#bg',{backgroundColor:c},t));
const slam = (sel,t,from=1.4,dur=0.1) => tl.fromTo(sel,{scale:from,opacity:0},{scale:1,opacity:1,duration:dur,ease:'power4.out'},t);
const kick = (t,a=10,k=0) => tl.fromTo('#cam',{x:(k%2?1:-1)*a,y:((k%3)-1)*a*0.5},{x:0,y:0,duration:0.14,ease:'power3.out'},t);
const flash = (t,a=0.5,d=0.1) => tl.fromTo('#flash',{opacity:a},{opacity:0,duration:d,ease:'power2.out'},t);

// HOOK: four words, per word (never per letter)
tl.fromTo('#h0',{scale:1.5,opacity:1},{scale:1,opacity:1,duration:0.1,ease:'power4.out'},0);
['#h1','#h2','#h3'].forEach((s,i) => slam(s,T.hook[i+1],1.5,0.1));
T.hook.forEach((t,i) => kick(t,12,i));
flash(T.hook[3],0.35,0.1);
tl.fromTo('#h3',{scale:1},{scale:1.06,duration:T.hook_end-T.hook[3]-0.02,ease:'none'},T.hook[3]+0.1);

// PAIN: hard flips; fragments pop with a tiny stagger
['p1','p2','p3','p4'].forEach((p,i) => {
  const t = T.pain[i];
  slam('#'+p+'a',t,1.35,0.09); slam('#'+p+'b',t+0.06,1.35,0.09);
  tl.fromTo('#sc_'+p+' .frag',{scale:0.4,opacity:0},{scale:1,opacity:1,duration:0.22,ease:'back.out(2)',stagger:0.03},t+0.02);
  kick(t,14,i+1);
});

// QUESTION: one giant word, flips from light to dark on the second beat
slam('#qw',T.q[0],1.7,0.1); kick(T.q[0],18,0); flash(T.q[0],0.4,0.1);
tl.set('#qw',{color:'@INK@'},0);
tl.set('#qw',{color:'@CYAN@'},T.q[1]);
tl.fromTo('#qw',{scale:1},{scale:1.05,duration:T.q[1]-T.q[0]-0.03,ease:'none'},T.q[0]+0.1);
tl.fromTo('#qw',{rotation:-3,scale:1.12},{rotation:0,scale:1,duration:0.28,ease:'elastic.out(1,0.45)'},T.q[1]);
kick(T.q[1],16,1);

// SOLUTION LEAD-IN (grunge paper): a red brush covers the frame and sweeps away; ink words land; a red matte brushes in behind the last word;
// doodles are drawn by hand; an ink circle swallows the page into the drop
tl.set('#wipe',{x:0},0);
tl.fromTo('#wipe',{x:0},{x:-1500,duration:0.3,ease:'power3.in'},T.tb[0]);
['#t0','#t1'].forEach((s,i) => { tl.set(s,{opacity:0},0); tl.fromTo(s,{scale:1.35,opacity:0,rotation:i?2:-2},{scale:1,opacity:1,rotation:0,duration:0.14,ease:'power4.out'},T.tb[0]+0.25+i*(T.tb[1]-T.tb[0]-0.25)); });
tl.set('#scr',{strokeDasharray:700,strokeDashoffset:700},0);
tl.fromTo('#scr',{strokeDashoffset:700},{strokeDashoffset:0,duration:0.25,ease:'power2.out'},T.tb[1]+0.2);
tl.set('#matte',{scaleX:0},0); tl.set('#t2',{opacity:0},0);
tl.fromTo('#matte',{scaleX:0},{scaleX:1,duration:0.2,ease:'power3.out'},T.tb[2]-0.1);
tl.fromTo('#t2',{scale:1.4,opacity:0,rotation:-3},{scale:1,opacity:1,rotation:0,duration:0.13,ease:'power4.out'},T.tb[2]);
kick(T.tb[2],14,2);
['tl','tr','bl','br'].forEach((c,i) => { tl.set('.bkt.'+c,{scale:0,opacity:0},0); tl.fromTo('.bkt.'+c,{scale:0,opacity:0},{scale:1,opacity:1,duration:0.16,ease:'back.out(3)'},T.tb[2]+0.05+i*0.04); });
tl.set('#arw',{strokeDasharray:600,strokeDashoffset:600},0); tl.set('#arh',{strokeDasharray:200,strokeDashoffset:200},0);
tl.fromTo('#arw',{strokeDashoffset:600},{strokeDashoffset:0,duration:0.18,ease:'power2.out'},T.tb[3]);
tl.fromTo('#arh',{strokeDashoffset:200},{strokeDashoffset:0,duration:0.08,ease:'power2.out'},T.tb[3]+0.18);
['#st1','#st2'].forEach((s,i) => { tl.set(s,{opacity:0,scale:0.2,svgOrigin:i?'930 1500':'140 335'},0); tl.fromTo(s,{opacity:0,scale:0.2},{opacity:1,scale:1,duration:0.2,ease:'back.out(3)'},T.tb[3]-0.2+i*0.12); });
tl.set('#ink',{scale:0.3,opacity:0},0);
tl.fromTo('#ink',{scale:0.3,opacity:1},{scale:22,opacity:1,duration:@INKZ@,ease:'power3.in'},T.tb[3]+0.06);

// REVEAL on the drop
flash(T.drop,0.95,0.14); kick(T.drop,20,0);
slam('#r0',T.drop,1.5,0.1);
tl.fromTo('#sweep',{x:0,opacity:1},{x:1900,opacity:1,duration:0.45,ease:'power2.inOut'},T.drop);
tl.fromTo('#rchip',{scale:0,opacity:0},{scale:1,opacity:1,duration:0.2,ease:'back.out(3)'},T.d[1]);
tl.set('#chat',{opacity:0},0); tl.set('#crm',{opacity:0},0); tl.set('#steps',{opacity:1},0);
// 1. the customer writes
tl.fromTo('#chat',{y:60,opacity:0,scale:0.92},{y:0,opacity:1,scale:1,duration:0.3,ease:'power3.out'},T.d[1]);
tl.set('#bu',{opacity:0},0); tl.set('#ba',{opacity:0},0); tl.set('#typ',{opacity:0},0);
tl.fromTo('#bu',{x:80,opacity:0},{x:0,opacity:1,duration:0.24,ease:'power3.out'},T.d[2]);
// 2. the AI types, then answers
tl.fromTo('#typ',{opacity:0,y:10},{opacity:1,y:0,duration:0.12},T.d[3]);
[0,1,2].forEach(i => tl.fromTo('#typ i:nth-child('+(i+1)+')',{scale:0.6,opacity:0.5},{scale:1.2,opacity:1,duration:0.14,yoyo:true,repeat:1},T.d[3]+i*0.17));
tl.fromTo('#typ',{opacity:1},{opacity:0,duration:0.06},T.d[4]-0.02);
tl.fromTo('#ba',{x:-80,opacity:0},{x:0,opacity:1,duration:0.24,ease:'power3.out'},T.d[4]);
tl.fromTo('#chat',{borderColor:'rgba(25,182,255,.7)'},{borderColor:'#2DEBD0',duration:0.2},T.d[4]);
// 3. the answer travels into the CRM, where the lead appears
tl.set('#conn',{scaleY:0,opacity:1},0);
tl.fromTo('#conn',{scaleY:0},{scaleY:1,duration:0.4,ease:'power2.out'},T.d[6]);
tl.set('#pk',{y:0,opacity:0},0);
tl.fromTo('#pk',{y:0,opacity:1},{y:80,opacity:1,duration:0.3,ease:'none'},T.d[6]+0.05);
tl.fromTo('#chat',{opacity:1},{opacity:0.45,duration:0.35},T.d[6]+0.1);
tl.fromTo('#crm',{y:60,opacity:0,scale:0.92},{y:0,opacity:1,scale:1,duration:0.3,ease:'power3.out'},T.d[7]);
tl.set('#lead',{x:0,scale:0,opacity:0},0);
tl.fromTo('#lead',{scale:0,opacity:0},{scale:1,opacity:1,duration:0.24,ease:'back.out(3)'},T.d[7]+0.28);
// 4. the lead moves one stage at a time (columns run right to left in RTL); an automatic follow-up fires in the middle
tl.fromTo('#lead',{x:0},{x:-268,duration:0.3,ease:'power3.out'},T.d[10]);
tl.set('#auto',{opacity:0,scale:0.7},0);
tl.fromTo('#auto',{opacity:0,scale:0.7},{opacity:1,scale:1,duration:0.2,ease:'back.out(3)'},T.d[11]);
tl.fromTo('#auto',{opacity:1},{opacity:0,duration:0.12},T.d[13]-0.08);
tl.fromTo('#lead',{x:-268},{x:-536,duration:0.3,ease:'power3.out'},T.d[13]);
tl.set('#tick',{scale:0},0);
tl.fromTo('#tick',{scale:0},{scale:1,duration:0.26,ease:'back.out(4)'},T.d[13]+0.3);
tl.fromTo('#crm',{borderColor:'rgba(25,182,255,.7)'},{borderColor:'#2DEBD0',duration:0.2},T.d[13]+0.3);
tl.fromTo('#chat',{opacity:0.45},{opacity:0.7,duration:0.3},T.d[13]);
// step captions and progress dots: one caption per step, always one on screen
const caps = [[T.d[2],T.d[4]],[T.d[4],T.d[7]],[T.d[7],T.d[10]],[T.d[10],T.d[13]],[T.d[13],T.rev_end]];
caps.forEach(([a,b],i) => {
  const id = '#cap'+(i+1);
  tl.set(id,{opacity:0},0);
  tl.fromTo(id,{opacity:0,y:30,scale:1.18},{opacity:1,y:0,scale:1,duration:0.16,ease:'power4.out'},a);
  if (i<4) tl.fromTo(id,{opacity:1},{opacity:0,duration:0.08},b-0.08);
});
kick(T.d[13],10,2);
tl.fromTo('#cap5',{scale:1},{scale:1.04,duration:T.rev_end-T.d[13]-0.2,ease:'none'},T.d[13]+0.18);
[1,2,3,4].forEach(i => { tl.set('#st'+i,{backgroundColor:'rgba(25,182,255,0)',borderColor:'rgba(25,182,255,.55)',scale:1},0); });
[[1,T.d[2]],[2,T.d[4]],[3,T.d[7]],[4,T.d[10]]].forEach(([i,t]) => {
  tl.fromTo('#st'+i,{backgroundColor:'rgba(25,182,255,0)',scale:1},{backgroundColor:'#19B6FF',borderColor:'#19B6FF',scale:1.35,duration:0.16,ease:'back.out(3)'},t);
  tl.fromTo('#st'+i,{backgroundColor:'#19B6FF'},{backgroundColor:'#2DEBD0',borderColor:'#2DEBD0',scale:1,duration:0.2},t+1.2);
});

// BENEFITS
const bw = ['#b1w','#b2w','#b3w','#b4w','#b5w'];
bw.forEach((s,i) => { slam(s,T.ben[i],1.45,0.1); kick(T.ben[i],14,i); flash(T.ben[i],0.18,0.07); });
// b1 clock winds back; tasks tick
tl.fromTo('#b1hand',{rotation:0,svgOrigin:'350 350'},{rotation:-720,svgOrigin:'350 350',duration:0.95,ease:'power2.inOut'},T.ben[0]);
tl.fromTo('#b1hand2',{rotation:0,svgOrigin:'350 350'},{rotation:-60,svgOrigin:'350 350',duration:0.95,ease:'power2.inOut'},T.ben[0]);
tl.fromTo('#b1ticks',{opacity:0.2},{opacity:1,duration:0.3},T.ben[0]);
// b2 rows check one by one, bar fills
[0,1,2,3].forEach(i => { tl.fromTo('#b2k'+i,{opacity:0},{opacity:1,duration:0.01},T.ben[1]+0.15+i*0.2); tl.fromTo('#b2c'+i,{fill:'rgba(25,182,255,0)'},{fill:'#19B6FF',duration:0.12},T.ben[1]+0.15+i*0.2); });
tl.fromTo('#b2bar',{scaleX:0,transformOrigin:'100% 50%'},{scaleX:1,transformOrigin:'100% 50%',duration:0.9,ease:'power2.out'},T.ben[1]+0.05);
// b3 line draws, badge pops
const l3 = q('#b3line'); const len3 = 760;
tl.set('#b3line',{strokeDasharray:len3,strokeDashoffset:len3},0); tl.set('#b3arrow',{opacity:0},0);
tl.fromTo('#b3line',{strokeDashoffset:len3},{strokeDashoffset:0,duration:0.65,ease:'power2.out'},T.ben[2]+0.05);
tl.fromTo('#b3arrow',{opacity:0},{opacity:1,duration:0.05},T.ben[2]+0.62);
tl.fromTo('#b3badge',{scale:0,opacity:0},{scale:1,opacity:1,duration:0.22,ease:'back.out(3)'},T.ben[2]+0.6);
// b4 (yellow flat infographic): the panel slides in, shops appear, coin stacks land column by column, the trend line climbs
const B4 = T.ben[3];
tl.fromTo('#yw',{x:700,opacity:0},{x:0,opacity:1,duration:0.26,ease:'power3.out'},B4);
[0,1,2].forEach(i => { tl.set('#sh'+i,{scale:0,opacity:0,transformOrigin:'50% 100%'},0); tl.fromTo('#sh'+i,{scale:0,opacity:0},{scale:1,opacity:1,duration:0.22,ease:'back.out(2.5)'},B4+0.3+i*0.22); });
const NC = @NCOIN@;
NC.forEach((n,i) => { for (let k=0;k<n;k++) tl.fromTo('#cn'+i+'_'+k,{y:-300,opacity:0},{y:0,opacity:1,duration:0.16,ease:'power2.in'},B4+0.28+i*0.15+k*0.026); });
tl.set('#ytrend',{strokeDasharray:@YLEN@,strokeDashoffset:@YLEN@},0);
tl.fromTo('#ytrend',{strokeDashoffset:@YLEN@},{strokeDashoffset:0,duration:0.45,ease:'power1.inOut'},B4+1.15);
tl.set('#yarr',{strokeDasharray:200,strokeDashoffset:200},0);
tl.fromTo('#yarr',{strokeDashoffset:200},{strokeDashoffset:0,duration:0.12,ease:'power2.out'},B4+1.6);

// b5 (duotone silhouette): the whole figure is a function of the scene's own time, so it is exact under any seek
const B5 = T.ben[4];
tl.fromTo('#vw',{x:600,opacity:0},{x:0,opacity:1,duration:0.26,ease:'power3.out'},B5);
tl.fromTo('#vcap',{opacity:0,filter:'blur(14px)'},{opacity:1,filter:'blur(0px)',duration:0.35,ease:'power2.out'},B5+0.15);
const P5 = {tt:0};
const lerp = (a,b,t) => a+(b-a)*t;
const sm = (a,b,x) => { const t=Math.min(1,Math.max(0,(x-a)/(b-a))); return t*t*(3-2*t); };
const hsh = (k,sd) => { const v=Math.sin(k*12.9898+sd*78.233)*43758.5453; return v-Math.floor(v)-0.5; };
const $ = (id) => document.getElementById(id);
const EC = {L:[410,1345],R:[670,1345]}, HC = {L:[392,1416],R:[690,1416]};     // calm: forearms resting on the desk, one hand by the cup
const ES = {L:[385,1195],R:[695,1195]}, HS = {L:[468,1112],R:[612,1112]};      // stressed: hands pressed to the head
const DROPS = [[470,1040],[618,1030],[648,1112]];
function render5(tt) {
  const s = 1 - sm(0.85,1.25,tt);                  // 1 = stressed, 0 = calm
  const fr = Math.floor(tt*14);                    // low frame rate: the stress jitters in steps
  const j = (k,amp) => hsh(fr,k)*2*amp*s;
  const up = 16*s;
  $('head').setAttribute('cx',540+j(2,3)); $('head').setAttribute('cy',1085+30*s+j(1,3));
  $('torso').setAttribute('d',`M428 ${1285-up} Q438 ${1196-up} 540 ${1186-up+20*s} Q642 ${1196-up} 652 ${1285-up} L662 1445 L418 1445 Z`);
  const SL=[447,1262-up], SR=[633,1262-up];
  [['L',SL,'armL','handL',4],['R',SR,'armR','handR',7]].forEach(([k,S0,arm,hand,sd]) => {
    const E=[lerp(EC[k][0],ES[k][0],s)+j(sd,3), lerp(EC[k][1],ES[k][1],s)+j(sd+1,3)];
    const H=[lerp(HC[k][0],HS[k][0],s)+j(sd+2,4), lerp(HC[k][1],HS[k][1],s)+j(sd+3,4)];
    $(arm).setAttribute('d',`M${S0[0]} ${S0[1]} L${E[0]} ${E[1]} L${H[0]} ${H[1]}`);
    $(hand).setAttribute('cx',H[0]); $(hand).setAttribute('cy',H[1]);
  });
  DROPS.forEach((d,i) => { const f=((tt*2.2+i*0.33)%1)*46; $('d'+i).setAttribute('transform',`translate(${d[0]} ${d[1]+f})`); $('d'+i).setAttribute('opacity',Math.max(0,s*(1-f/46))); });
  $('tangle').setAttribute('transform',`translate(540 880) rotate(${j(3,6)}) scale(${0.3+0.7*s}) translate(-540 -880)`);
  $('tangle').setAttribute('opacity',Math.min(1,s*1.5));
  $('calmline').setAttribute('stroke-dasharray',380); $('calmline').setAttribute('stroke-dashoffset',380*s);
  $('calmdot').setAttribute('opacity',s<0.12?1:0);
  $('halo').setAttribute('opacity',0.9*(1-s));
  $('cup').setAttribute('opacity',Math.min(1,(1-s)*1.5));
  [0,1].forEach(i => { const f=((tt*0.9+i*0.5)%1); $('st'+i).setAttribute('transform',`translate(0 ${-f*26})`); $('st'+i).setAttribute('opacity',(1-s)*(1-f)); });
}
tl.fromTo(P5,{tt:0},{tt:@B5DUR@,duration:@B5DUR@,ease:'none',onUpdate:() => render5(P5.tt)},B5);
render5(0);

// CTA
slam('#c0',T.cta,1.45,0.1); kick(T.cta,12,1);
tl.fromTo('#cbox',{y:70,opacity:0},{y:0,opacity:1,duration:0.3,ease:'power3.out'},T.cta+0.15);
tl.set('#kw',{clipPath:'inset(0 0 0 100%)'},0);
tl.fromTo('#kw',{clipPath:'inset(0 0 0 100%)'},{clipPath:'inset(0 0 0 0%)',duration:0.4,ease:'steps(4)'},T.key);
tl.fromTo('#caret',{opacity:1},{opacity:0,duration:0.01},T.key+0.43);
tl.fromTo('#post',{scale:1},{scale:1.3,duration:0.1,yoyo:true,repeat:1},T.key+0.55);
slam('#c1',T.trial-0.12,1.3,0.1); slam('#c2',T.trial,1.5,0.1); kick(T.trial,14,2); flash(T.trial,0.3,0.1);

// END CARD
flash(T.end,0.9,0.14); kick(T.end,16,0);
tl.fromTo('#lm',{scale:0.5,opacity:0},{scale:1,opacity:1,duration:0.18,ease:'back.out(2.2)'},T.end);
tl.fromTo('#lw',{y:30,opacity:0},{y:0,opacity:1,duration:0.3,ease:'power3.out'},T.end+0.3);
tl.fromTo('#lwe',{y:-30,opacity:0},{y:0,opacity:0.28,duration:0.3,ease:'power3.out'},T.end+0.3);
tl.set('#kwp',{scale:0.6,opacity:0},0);
tl.fromTo('#kwp',{scale:0.6,opacity:0},{scale:1,opacity:1,duration:0.25,ease:'back.out(3)'},T.end+0.45);
tl.fromTo('#kwp',{scale:1},{scale:1.06,duration:0.5,yoyo:true,repeat:3,ease:'sine.inOut'},T.end+0.8);

window.__timelines = window.__timelines || {};
window.__timelines['main'] = tl;
tl.seek(0);
"""
JS = (JS.replace("@T@", json.dumps(T)).replace("@BG@", json.dumps(BG))
      .replace("@NCOIN@", json.dumps(NCOIN)).replace("@YLEN@", str(YLEN)).replace("@B5DUR@", f"{S['b5'][2] - S['b5'][1]:.3f}").replace("@INKZ@", f"{round(DROP - (b(12) + 0.06), 3)}").replace("@INK@", BLACKINK).replace("@CYAN@", CYAN))

HTML = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<title>Veyrox AI</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Alexandria:wght@400;600;700;800;900&family=Rakkas&display=block" rel="stylesheet"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:g}" data-width="{W}" data-height="{H}">
{(HERE / 'mix_audio.html').read_text() if (HERE / 'mix_audio.html').exists() else ''}
<div id="bg"></div>
<div id="cam">
{chr(10).join(parts)}
</div>
<div id="flash"></div>
</div>
<script>
{JS}
</script>
</body>
</html>
"""
(HERE / "index.html").write_text(HTML)
(HERE / "timeline.json").write_text(json.dumps({"duration_s": DUR, "vo_segments": [], "events": sorted(EV, key=lambda e: (e["t"], e["kind"]))}, ensure_ascii=False, indent=1))
aj = HERE / "audio.json"
if aj.exists():
    _a = json.loads(aj.read_text())
    _a["duration_s"] = DUR
    aj.write_text(json.dumps(_a))
print(f"wrote index.html and timeline.json: {len(SCENES)} scenes, {len(EV)} sound events, {DUR}s, drop at {DROP}s, reveal {S['rev'][2] - DROP:.1f}s, end card at {S['end'][1]:.2f}s")
