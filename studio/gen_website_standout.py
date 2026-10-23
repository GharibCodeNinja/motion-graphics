"""Generates studio/index.html: the "Let's make your website stand out" vertical short.

Pick a look and a track with environment variables:
    PALETTE=red TRACK=836 python3 gen_website_standout.py

Timing is derived from the track's measurements (tracks.json, made by analyze_track.py):
  * the drop's first hit lands at video time 6.5 s (data-media-start = drop time in the file - 6.5),
  * design cuts follow the drop's beat period `cut` from 6.5 s on,
  * the build-up (words, rows, ring) follows the build-up pulses: a0 + period*k.
Everything is deterministic (no randomness), as HyperFrames requires.
"""
import json
import os
from pathlib import Path

HERE = Path(__file__).parent
W, H = 1080, 1920
DROP = 6.5
END = 14.5

# ---------- palette ----------
# roles: dark (dark background and ink on light), light (second background), accent (highlight, ring, end card),
# onaccent (ink on the accent).
PALETTES = {
    "original": dict(dark="#0E0E0E", light="#CBEEF6", accent="#FFD21F", onaccent="#0E0E0E"),
    "electric": dict(dark="#0A0B14", light="#EEF1FF", accent="#2F4BFF", onaccent="#FFFFFF"),
    "orange": dict(dark="#121212", light="#FFF1E0", accent="#FF5A1F", onaccent="#121212"),
    "lime": dict(dark="#0A0A0A", light="#F4F4EE", accent="#C8FF00", onaccent="#0A0A0A"),
    "pink": dict(dark="#14052E", light="#F3E8FF", accent="#FF3D9A", onaccent="#14052E"),
    "red": dict(dark="#0A0A0A", light="#FFFFFF", accent="#FF2A2A", onaccent="#FFFFFF"),
    "mint": dict(dark="#07130F", light="#E9FFF7", accent="#1FE3AC", onaccent="#07130F"),
}
_P = PALETTES[os.environ.get("PALETTE", "original")]
BLACK, CYAN, YELLOW, WHITE = _P["dark"], _P["light"], _P["accent"], "#FFFFFF"
ON_ACCENT = _P["onaccent"]


def _lum(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wall_ink(bg):  # faint background wall: light ink on dark or dark-ish backgrounds, dark ink otherwise
    return WHITE if (bg == BLACK or (bg == YELLOW and _lum(YELLOW) < 0.45)) else BLACK


# ---------- track ----------
TRACK = json.loads((HERE / "tracks.json").read_text())[os.environ.get("TRACK", "836")]
P, C, A0, MS = TRACK["period"], TRACK["cut"], TRACK["a0"], TRACK["media_start"]

# Optional end-card line under "STAND OUT." (empty until a studio name / URL is provided)
CTA_TEXT = os.environ.get("CTA_TEXT", "")

# ---------- design footage ----------
CARD_W = 1000
SRC = {  # file, crop x, y, w, h inside the source frame
    "a": ("design-a.mp4", 0, 395, 720, 490),
    "b": ("design-b.mp4", 0, 405, 720, 460),
    "c": ("design-c.mp4", 0, 0, 1280, 960),
    "d": ("design-d.mp4", 24, 172, 672, 378),
    "e": ("design-e.mp4", 0, 0, 1440, 900),      # recorded live scroll of the Veyrox Clothes site
}
PROBE = {"a": (720, 1280), "b": (720, 1280), "c": (1280, 960), "d": (720, 720), "e": (1440, 900)}
# Directed cut: the exploded watch opens on the drop; the Veyrox site returns three times as the one-beat
# shots (hero, scroll through the collection, the black "fewer pieces" section) and closes the run with a
# two-beat scroll down to the big VEYROX wordmark, right before the end card.
FIRST = ("d", 9.70)
SINGLES = [  # source, media start (s)
    ("c", 4.00), ("e", 0.10), ("b", 58.20), ("d", 1.40), ("e", 2.30), ("a", 4.30), ("c", 6.90),
    ("e", 3.60), ("b", 60.00), ("a", 2.50), ("c", 2.00), ("b", 61.60), ("d", 6.00), ("a", 0.20),
]
LAST = ("e", 4.85)
BGS = [YELLOW, BLACK, CYAN]

N = int(6.0 / C + 1e-9)               # cut slots between the drop and the end card
SHOTS = [(FIRST[0], FIRST[1], 2, BGS[0])]
for i in range(N - 4):
    src, ms = SINGLES[i % len(SINGLES)]
    SHOTS.append((src, ms, 1, BGS[(i + 1) % 3]))
SHOTS.append((LAST[0], LAST[1], 2, BGS[(N - 4 + 1) % 3]))
assert sum(s[2] for s in SHOTS) == N
CUT_END = DROP + N * C                # the end card starts here
END_DUR = END - CUT_END


def f(x):
    return f"{x:.3f}".rstrip("0").rstrip(".")


# ---------- build-up grid ----------
m = 0
while A0 + P * m < 0.35:
    m += 1
B0 = A0 + P * m                       # first pulse the words can switch on
BOUND = [B0 + C * j for j in range(60)]
WORD_T = [0.0, BOUND[0], BOUND[1], BOUND[2], BOUND[3]]
R0 = BOUND[3]                          # rows start
RE = max(b for b in BOUND if b <= 5.3)  # rows end, ring starts


def spaced(times, gap=0.14):
    out = []
    for t_ in sorted(times):
        if not out or t_ - out[-1] >= gap:
            out.append(t_)
    return out


RING_PULSES = spaced([b for b in BOUND if RE <= b < 6.1] + [6.12])
FLASHES = spaced([b for b in BOUND if R0 <= b <= RE] + RING_PULSES[1:])

# ---------- markup ----------
parts = []
WORDS = [("LET’S", BLACK, WHITE, 270), ("MAKE", CYAN, BLACK, 285), ("YOUR", BLACK, WHITE, 285), ("WEBSITE", CYAN, BLACK, 215)]
for i, (t, bg, ink, size) in enumerate(WORDS):
    s0, s1 = WORD_T[i], WORD_T[i + 1]
    bar = '<i class="hl"></i>' if t == "WEBSITE" else ""
    parts.append(
        f'<div class="clip word" id="w{i}" data-start="{f(s0)}" data-duration="{f(s1 - s0)}" data-track-index="1">'
        f'<span class="wt" style="font-size:{size}px;color:{ink}">{bar}<b class="tx">{t}</b></span></div>'
    )

ROW_H = 112
CENTER = 8
order = [0]
for k in range(1, 9):
    order += [-k, k]
rows_html = []
for off in order:
    i = CENTER + off
    top = 960 - ROW_H // 2 + off * ROW_H
    start = R0 + 0.125 * abs(off)
    cls = "row center" if off == 0 else "row"
    txt = 'STAND <span class="yo">O</span>UT' if off == 0 else "STAND OUT&nbsp;&nbsp;&nbsp;STAND OUT&nbsp;&nbsp;&nbsp;STAND OUT"
    rows_html.append(
        f'<div class="clip {cls}" id="r{i}" data-start="{f(start)}" data-duration="{f(RE - start)}" data-track-index="2" '
        f'style="top:{top}px"><span class="rt">{txt}</span></div>'
    )
parts.append('<div id="rows">' + "".join(rows_html) + "</div>")
parts.append(f'<div class="clip" id="ringwrap" data-start="{f(RE)}" data-duration="{f(DROP - RE)}" data-track-index="3"><i id="ring"></i></div>')

wall_rows = "".join(
    f'<div class="wr" id="wr{i}" style="top:{i * 170 - 60}px"><span>' + "STAND OUT&nbsp;&nbsp;" * 5 + "</span></div>" for i in range(12)
)
parts.append(f'<div class="clip" id="wall" data-start="{f(DROP)}" data-duration="{f(N * C)}" data-track-index="2" aria-hidden="true">{wall_rows}</div>')

t = DROP
shot_meta = []
for n_, (src, ms, beats, bg) in enumerate(SHOTS):
    fn, cx, cy, cw, ch = SRC[src]
    dur = beats * C
    scale = CARD_W / cw
    shot_meta.append((n_, src, ms, t, dur, bg, round(ch * scale), scale, cx, cy))
    t += dur
for n_, src, ms, t0, dur, bg, card_h, scale, cx, cy in shot_meta:
    fn = SRC[src][0]
    sw, sh = PROBE[src]
    parts.append(
        f'<div class="card" id="card{n_}" style="width:{CARD_W}px;height:{card_h}px;left:{(W - CARD_W) // 2}px;top:{900 - card_h // 2}px;opacity:0">'
        f'<video id="v{n_}" src="assets/footage/{fn}" data-start="{f(t0)}" data-duration="{f(dur)}" data-media-start="{f(ms)}" muted playsinline '
        f'style="width:{round(sw * scale)}px;height:{round(sh * scale)}px;left:{-round(cx * scale)}px;top:{-round(cy * scale)}px"></video></div>'
    )
parts.append(f'<div class="clip" id="bar" data-start="{f(DROP)}" data-duration="{f(N * C)}" data-track-index="5"><i id="barfill"></i></div>')
parts.append(
    f'<div class="clip" id="end" data-start="{f(CUT_END)}" data-duration="{f(END_DUR)}" data-track-index="6">'
    '<span id="endt"><b>STAND</b><b>OUT.</b></span>' + (f'<span id="endc">{CTA_TEXT}</span>' if CTA_TEXT else "") + "</div>"
)

# ---------- timeline ----------
bg_events = [(0.0, BLACK), (WORD_T[1], CYAN), (WORD_T[2], BLACK), (WORD_T[3], CYAN), (WORD_T[4], BLACK)]
t = R0
cur = 0
while t < RE - 1e-6:
    bg_events.append((t, [BLACK, CYAN][cur % 2]))
    cur += 1
    t += C if t < 4.2 else C / 2
bg_events.append((RE, BLACK))
bg_events.append((DROP, YELLOW))
for _, _, _, t0, _, bg, *_ in shot_meta[1:]:
    bg_events.append((t0, bg))
bg_events.append((CUT_END, YELLOW))
bg_json = json.dumps([[round(a, 4), b] for a, b in bg_events])
shots_json = json.dumps([[round(t0, 3), round(dur, 3), n_] for n_, src, ms, t0, dur, bg, *_ in shot_meta])
wallink_json = json.dumps([wall_ink(bg) for n_, src, ms, t0, dur, bg, *_ in shot_meta])
kicks = spaced([round(x, 3) for x in FLASHES + [b for b in BOUND if R0 <= b <= RE]])
heavy = [round(shot_meta[i][3], 3) for i in (3, 7) if i < len(shot_meta)]

js = f"""
const tl = gsap.timeline({{ paused: true }});
tl.set('#cam', {{ x: 0, y: 0 }}, 0);
tl.set('#flash', {{ opacity: 0 }}, 0);
tl.set('#ring', {{ scale: 1 }}, 0);
const BG = {bg_json};
BG.forEach(([t, c]) => tl.set('#bg', {{ backgroundColor: c }}, t));
const ink = (c) => (c === '{CYAN}' ? '{BLACK}' : '{WHITE}');
BG.filter(([t]) => t >= {f(R0)} && t < {f(RE)}).forEach(([t, c]) => tl.set('#rows', {{ color: ink(c) }}, t));

// opening words
const slam = (sel, t, from = 1.45) => tl.fromTo(sel, {{ scale: from, opacity: t === 0 ? 1 : 0 }}, {{ scale: 1, opacity: 1, duration: 0.09, ease: 'power4.out' }}, t);
[['#w0', {f(WORD_T[0])}], ['#w1', {f(WORD_T[1])}], ['#w2', {f(WORD_T[2])}], ['#w3', {f(WORD_T[3])}]].forEach(([s, t]) => slam(s, t));
tl.fromTo('#w0', {{ scale: 1.08 }}, {{ scale: 1, duration: 0.1, ease: 'power3.out' }}, {f(WORD_T[1] / 3)});
tl.fromTo('.hl', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.16, ease: 'power3.out' }}, {f(WORD_T[3] + 0.08)});

// rows: alternate sliding, creeping zoom
document.querySelectorAll('#rows .row').forEach((el) => {{
  const off = Number(el.id.slice(1)) - 8;
  const t0 = parseFloat(el.dataset.start);
  tl.fromTo(el, {{ scale: 1.3, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.08, ease: 'power3.out' }}, t0);
  if (off !== 0) tl.fromTo(el, {{ x: off % 2 ? -60 : 60 }}, {{ x: off % 2 ? 520 : -520, duration: {f(RE)} - t0, ease: 'none' }}, t0);
}});
tl.fromTo('#rows', {{ scale: 1 }}, {{ scale: 1.12, duration: {f(RE - R0)}, ease: 'power2.in' }}, {f(R0)});

// ring pulses, then the zoom into the drop
{json.dumps([round(x, 3) for x in RING_PULSES])}.forEach((t, i) => tl.fromTo('#ring', {{ scale: 1.5 + i * 0.1 }}, {{ scale: 1, duration: 0.11, ease: 'power3.out' }}, t));
tl.fromTo('#ring', {{ scale: 1 }}, {{ scale: 16, duration: 0.26, ease: 'power3.in' }}, 6.24);

// flashes and camera kicks
const flash = (t, a = 0.85, d = 0.08) => tl.fromTo('#flash', {{ opacity: a }}, {{ opacity: 0, duration: d, ease: 'power2.out' }}, t);
{json.dumps([round(x, 3) for x in FLASHES])}.forEach((t) => flash(t, 0.28, 0.07));
flash({DROP}, 0.95, 0.12);
{json.dumps(heavy)}.forEach((t) => flash(t, 0.5, 0.08));
flash({f(CUT_END)}, 0.9, 0.12);
{json.dumps(kicks)}.forEach((t, k) => tl.fromTo('#cam', {{ x: (k % 2 ? 1 : -1) * (6 + (k % 8) * 1.2), y: (k % 3 - 1) * 5 }}, {{ x: 0, y: 0, duration: 0.12, ease: 'power2.out' }}, t));

// wall
document.querySelectorAll('#wall .wr').forEach((el, i) => {{
  tl.fromTo(el, {{ x: i % 2 ? -900 : 0 }}, {{ x: i % 2 ? 0 : -900, duration: {f(N * C)}, ease: 'none' }}, {DROP});
}});

// design cards: punch in on every cut, shake the camera
const SHOTS = {shots_json};
const WALLINK = {wallink_json};
SHOTS.forEach(([t, dur, i]) => {{
  tl.set('#card' + i, {{ scale: 1, rotation: 0, y: 0, opacity: 0 }}, 0);
  tl.set('#card' + i, {{ opacity: 1 }}, t);
  tl.set('#card' + i, {{ opacity: 0 }}, t + dur);
  const rot = (i % 2 ? 1 : -1) * (i % 3 === 0 ? 2.6 : 1.8);
  tl.fromTo('#card' + i, {{ scale: 1.14, rotation: rot, y: 26 }}, {{ scale: 1, rotation: 0, y: 0, duration: 0.14, ease: 'power4.out' }}, t);
  if (dur > {f(1.4 * C)}) tl.fromTo('#card' + i, {{ scale: 1 }}, {{ scale: 1.045, duration: dur - 0.14, ease: 'none' }}, t + 0.14);
  tl.fromTo('#cam', {{ x: (i % 2 ? 1 : -1) * 16, y: (i % 3 - 1) * 12 }}, {{ x: 0, y: 0, duration: 0.16, ease: 'power3.out' }}, t);
}});
SHOTS.forEach(([t, dur, i]) => tl.set('#wall', {{ color: WALLINK[i] }}, t));
tl.fromTo('#barfill', {{ width: 0 }}, {{ width: 1080, duration: {f(N * C)}, ease: 'none' }}, {DROP});

// end card
tl.set('#endt', {{ scale: 1.8, opacity: 1 }}, 0);
tl.fromTo('#endt', {{ scale: 1.8, opacity: 1 }}, {{ scale: 1, opacity: 1, duration: 0.1, ease: 'power4.out' }}, {f(CUT_END)});
tl.fromTo('#endt', {{ scale: 1 }}, {{ scale: 1.07, duration: {f(END_DUR - 0.1)}, ease: 'none' }}, {f(CUT_END + 0.1)});
window.__timelines = window.__timelines || {{}};
window.__timelines['main'] = tl;
tl.seek(0);
"""

cta_css = ""
if CTA_TEXT:
    cta_css = f"      #endc {{ position: absolute; left: 0; width: {W}px; top: 1180px; text-align: center; font: 600 44px 'Inter', sans-serif; color: {ON_ACCENT}; letter-spacing: .04em; }}\n"

html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>Let's make your website stand out</title>
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@600&display=block" rel="stylesheet" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      :root {{ --black: {BLACK}; --cyan: {CYAN}; --yellow: {YELLOW}; --white: {WHITE}; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: var(--black); }}
      #root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; font-family: 'Archivo Black', 'Inter', sans-serif; }}
      #cam, #bg {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; }}
      #bg {{ background: var(--black); }}
      .word, #ringwrap, #end, #wall {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; inset: auto; }}
      .word {{ display: flex; align-items: center; justify-content: center; }}
      .wt {{ position: relative; display: inline-block; line-height: 1; letter-spacing: -0.01em; white-space: nowrap; }}
      .hl {{ position: absolute; left: -24px; right: -24px; bottom: -22px; height: 24%; background: var(--yellow); z-index: 0; transform-origin: 0 50%; }}
      .tx {{ position: relative; z-index: 1; font-weight: inherit; }}
      .yo {{ color: var(--yellow); -webkit-text-stroke: 6px {BLACK}; paint-order: stroke fill; }}
      #rows .row {{ position: absolute; left: 0; width: {W}px; height: {ROW_H}px; inset: auto; display: flex; align-items: center; justify-content: center; font-size: 104px; line-height: 1; white-space: nowrap; color: inherit; }}
      #rows .row.center {{ font-size: 124px; }}
      #rows {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; color: #fff; transform-origin: 50% 50%; }}
      #ringwrap {{ display: flex; align-items: center; justify-content: center; }}
      #ring {{ display: block; width: 260px; height: 260px; border-radius: 50%; border: 62px solid var(--yellow); }}
      #wall {{ color: {BLACK}; opacity: 1; }}
      #wall .wr {{ position: absolute; left: 0; width: 5200px; height: 170px; font-size: 150px; line-height: 170px; white-space: nowrap; opacity: 0.16; }}
      .card {{ position: absolute; overflow: hidden; border-radius: 36px; background: #000; box-shadow: 0 40px 90px rgba(0,0,0,.45); inset: auto; }}
      .card video {{ position: absolute; display: block; max-width: none; }}
      #bar {{ position: absolute; left: 0; top: {H - 40}px; width: {W}px; height: 22px; inset: auto; top: {H - 40}px; background: rgba(128,128,128,.25); }}
      #barfill {{ display: block; height: 22px; width: 0; background: {BLACK}; }}
      #flash {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; background: #fff; opacity: 0; pointer-events: none; z-index: 50; }}
      #end {{ background: var(--yellow); display: flex; align-items: center; justify-content: center; }}
      #endt {{ display: block; font-size: 250px; line-height: 0.9; color: {ON_ACCENT}; letter-spacing: -0.02em; white-space: nowrap; text-align: center; }}
      #endt b {{ display: block; font-weight: inherit; }}
{cta_css}    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{f(END)}" data-width="{W}" data-height="{H}">
      <audio id="music" src="{TRACK['file']}" data-start="0" data-duration="{f(END)}" data-media-start="{f(MS)}" data-volume="1" data-fade-out="1" data-timeline-role="music" data-track-index="9"></audio>
      <div id="bg"></div>
      <div id="cam">
        {chr(10).join(parts)}
      </div>
      <div id="flash"></div>
    </div>
    <script>
{js}
    </script>
  </body>
</html>
"""
(HERE / "index.html").write_text(html)
print(f"wrote index.html | track {TRACK['id']} {TRACK['title']} ({TRACK['bpm']} BPM, cut {C:.3f}s, {N} slots, {len(SHOTS)} shots) | palette {os.environ.get('PALETTE', 'original')} | words to {WORD_T[4]:.2f}s, rows {R0:.2f}-{RE:.2f}s, end card {CUT_END:.2f}s")
