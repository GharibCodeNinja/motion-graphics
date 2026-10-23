"""Generates studio/index.html: the "Let's make your website stand out" vertical short.

Beat grid: 120 BPM, one beat = 0.5 s. The track has two pulse grids (measured): the build-up pulses at
file time 0.455 + 0.5k, the drop's pulses at 0.215 + 0.5k. The clip is started 0.215 s in (data-media-start)
so the post-drop grid sits on t = 0.5k (first drop hit at 6.5 s) and the build-up pulses fall at t = 0.24 + 0.5k.
Phase A (words, rows, ring) is authored on 0.24 + 0.5k; phase B (design cuts) on 0.5k.

Run:  python3 gen_website_standout.py   (then: npm run check, npx hyperframes snapshot, npm run render)
"""
from pathlib import Path

BEAT = 0.5
DROP = 13 * BEAT            # 6.5 s
END = 29 * BEAT             # 14.5 s
W, H = 1080, 1920

import os

# Palette roles: dark (dark background + ink on light), light (second background), accent (highlight,
# ring, end card), onaccent (ink on the accent). Pick with PALETTE=<name>.
PALETTES = {
    "original": dict(dark="#0E0E0E", light="#CBEEF6", accent="#FFD21F", onaccent="#0E0E0E"),
    "electric": dict(dark="#0A0B14", light="#EEF1FF", accent="#2F4BFF", onaccent="#FFFFFF"),
    "orange":   dict(dark="#121212", light="#FFF1E0", accent="#FF5A1F", onaccent="#121212"),
    "lime":     dict(dark="#0A0A0A", light="#F4F4EE", accent="#C8FF00", onaccent="#0A0A0A"),
    "pink":     dict(dark="#14052E", light="#F3E8FF", accent="#FF3D9A", onaccent="#14052E"),
    "red":      dict(dark="#0A0A0A", light="#FFFFFF", accent="#FF2A2A", onaccent="#FFFFFF"),
    "mint":     dict(dark="#07130F", light="#E9FFF7", accent="#1FE3AC", onaccent="#07130F"),
}
_P = PALETTES[os.environ.get("PALETTE", "original")]
BLACK, CYAN, YELLOW, WHITE = _P["dark"], _P["light"], _P["accent"], "#FFFFFF"
ON_ACCENT = _P["onaccent"]


def _lum(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# ink for the faint background wall: light on dark or dark-ish accents, dark on light ones
def wall_ink(bg):
    return WHITE if (bg == BLACK or (bg == YELLOW and _lum(YELLOW) < 0.45)) else BLACK

# Optional end-card line under "STAND OUT." (kept empty until the studio name / URL is provided)
CTA_TEXT = ""

# (source file, crop x, y, w, h inside the source, media start s, duration in beats)
SRC = {
    "a": ("design-a.mp4", 0, 395, 720, 490),     # nut-milk site, 720x1280 canvas
    "b": ("design-b.mp4", 0, 405, 720, 460),     # frappuccino site, 720x1280 canvas
    "c": ("design-c.mp4", 0, 0, 1280, 960),      # kitchen app, full frame
    "d": ("design-d.mp4", 24, 172, 672, 378),    # watch site, 720x720 canvas
}
SHOTS = [  # (source, media start, beats, background)
    ("d", 9.70, 2, YELLOW),
    ("c", 4.00, 1, BLACK),
    ("a", 2.50, 1, CYAN),
    ("b", 58.20, 1, YELLOW),
    ("d", 1.40, 1, BLACK),
    ("c", 6.90, 1, CYAN),
    ("a", 4.30, 1, YELLOW),
    ("b", 60.00, 1, BLACK),
    ("d", 6.00, 1, CYAN),
    ("c", 2.00, 1, YELLOW),
    ("a", 0.20, 1, BLACK),
]
assert sum(s[2] for s in SHOTS) == 12
CARD_W = 1000


def f(x):
    return f"{x:.3f}".rstrip("0").rstrip(".")


# ---------- build the markup ----------
parts = []

# opening words (hard flips black / cyan)
WORDS = [
    # text, start, dur, bg, ink, size
    ("LET’S", 0.0, 0.74, BLACK, WHITE, 270),
    ("MAKE", 0.74, 0.5, CYAN, BLACK, 285),
    ("YOUR", 1.24, 0.5, BLACK, WHITE, 285),
    ("WEBSITE", 1.74, 0.5, CYAN, BLACK, 215),
]
for i, (t, s, d, bg, ink, size) in enumerate(WORDS):
    inner = t
    if t == "STAND OUT":
        inner = 'STAND <span class="yo">O</span>UT'
    bar = '<i class="hl"></i>' if t == "WEBSITE" else ""
    parts.append(
        f'<div class="clip word" id="w{i}" data-start="{f(s)}" data-duration="{f(d)}" '
        f'data-track-index="1"><span class="wt" style="font-size:{size}px;color:{ink}">{bar}<b class="tx">{inner}</b></span></div>'
    )

# stacked rows (2.0 -> 5.5)
ROW_H = 112
NROWS = 17
CENTER = 8
rows_html = []
order = [0]
for k in range(1, 9):
    order += [-k, k]
for j, off in enumerate(order):
    i = CENTER + off
    top = 960 - ROW_H // 2 + off * ROW_H
    start = 2.24 + 0.125 * (abs(off) if off else 0)
    cls = "row center" if off == 0 else "row"
    txt = 'STAND <span class="yo">O</span>UT' if off == 0 else "STAND OUT&nbsp;&nbsp;&nbsp;STAND OUT&nbsp;&nbsp;&nbsp;STAND OUT"
    rows_html.append(
        f'<div class="clip {cls}" id="r{i}" data-start="{f(start)}" data-duration="{f(5.24 - start)}" '
        f'data-track-index="2" style="top:{top}px"><span class="rt">{txt}</span></div>'
    )
parts.append('<div id="rows">' + "".join(rows_html) + "</div>")

# ring zoom (5.5 -> 6.5)
parts.append(
    f'<div class="clip" id="ringwrap" data-start="5.24" data-duration="1.26" data-track-index="3"><i id="ring"></i></div>'
)

# wall (6.5 -> 14.0)
wall_rows = []
WALL_ROWS = 12
for i in range(WALL_ROWS):
    wall_rows.append(
        f'<div class="wr" id="wr{i}" style="top:{i * 170 - 60}px"><span>STAND OUT&nbsp;&nbsp;STAND OUT&nbsp;&nbsp;STAND OUT&nbsp;&nbsp;STAND OUT&nbsp;&nbsp;STAND OUT</span></div>'
    )
parts.append(
    f'<div class="clip" id="wall" data-start="{f(DROP)}" data-duration="{f(6.0)}" data-track-index="2" aria-hidden="true">'
    + "".join(wall_rows)
    + "</div>"
)

# shots
t = DROP
shot_meta = []
for n, (src, ms, beats, bg) in enumerate(SHOTS):
    fn, cx, cy, cw, ch = SRC[src]
    dur = beats * BEAT
    scale = CARD_W / cw
    card_h = round(ch * scale)
    # the full source video is positioned so only the crop shows
    src_w = None  # filled by CSS via natural size: set explicit px sizes from probe below
    shot_meta.append((n, src, ms, t, dur, bg, card_h, scale, cx, cy))
    t += dur

PROBE = {"a": (720, 1280), "b": (720, 1280), "c": (1280, 960), "d": (720, 720)}
for n, src, ms, t0, dur, bg, card_h, scale, cx, cy in shot_meta:
    fn = SRC[src][0]
    sw, sh = PROBE[src]
    vw, vh = round(sw * scale), round(sh * scale)
    parts.append(
        f'<div class="card" id="card{n}" '
        f'style="width:{CARD_W}px;height:{card_h}px;left:{(W - CARD_W) // 2}px;top:{900 - card_h // 2}px;opacity:0">'
        f'<video id="v{n}" src="assets/footage/{fn}" data-start="{f(t0)}" data-duration="{f(dur)}" data-media-start="{f(ms)}" '
        f'muted playsinline style="width:{vw}px;height:{vh}px;left:{-round(cx * scale)}px;top:{-round(cy * scale)}px"></video></div>'
    )

# progress bar under the card (beat ticker)
parts.append(
    f'<div class="clip" id="bar" data-start="{f(DROP)}" data-duration="{f(6.0)}" data-track-index="5"><i id="barfill"></i></div>'
)

# end slam
parts.append(
    f'<div class="clip" id="end" data-start="12.5" data-duration="2" data-track-index="6">'
    f'<span id="endt"><b>STAND</b><b>OUT.</b></span>' + (f'<span id="endc">{CTA_TEXT}</span>' if CTA_TEXT else "") + "</div>"
)

# ---------- timeline script ----------
js = []
js.append("const tl = gsap.timeline({ paused: true });")
js.append("const $ = (s) => document.querySelector(s);")
js.append("tl.set('#cam', { x: 0, y: 0 }, 0);")
js.append("tl.set('#flash', { opacity: 0 }, 0);")
js.append("tl.set('#ring', { scale: 1 }, 0);")
# background flips
bg_events = [(0.0, BLACK), (0.74, CYAN), (1.24, BLACK), (1.74, CYAN), (2.24, BLACK)]
# beat flips 2.0 -> 5.5 : every beat, accelerate (half-beat) from 4.5, eighth from 5.0
t = 2.24
cur = 0
cols = [BLACK, CYAN]
while t < 5.24 - 1e-6:
    bg_events.append((t, cols[cur % 2]))
    cur += 1
    t += 0.5 if t < 4.24 else 0.25
bg_events.append((5.24, BLACK))
bg_events.append((DROP, YELLOW))
for _, _, _, t0, _, bg, *_ in shot_meta[1:]:
    bg_events.append((t0, bg))
bg_events.append((12.5, YELLOW))
js.append("const BG = " + str([(round(a, 4), b) for a, b in bg_events]).replace("(", "[").replace(")", "]").replace("'", '"') + ";")
js.append("BG.forEach(([t, c]) => tl.set('#bg', { backgroundColor: c }, t));")

# row ink follows the background (black bg -> white ink, cyan bg -> black ink)
js.append("""
const ink = (c) => (c === '%s' ? '%s' : '%s');
BG.filter(([t]) => t >= 2.24 && t < 5.24).forEach(([t, c]) => tl.set('#rows', { color: ink(c) }, t));
""" % (CYAN, BLACK, WHITE))

# words: slam in
js.append(
    """
const slam = (sel, t, from = 1.45) => tl.fromTo(sel, { scale: from, opacity: t === 0 ? 1 : 0 }, { scale: 1, opacity: 1, duration: 0.09, ease: 'power4.out' }, t);
[[ '#w0', 0.0 ], [ '#w1', 0.74 ], [ '#w2', 1.24 ], [ '#w3', 1.74 ]].forEach(([s, t]) => slam(s, t));
tl.fromTo('#w0', { scale: 1.08 }, { scale: 1, duration: 0.1, ease: 'power3.out' }, 0.24);
tl.fromTo('.hl', { scaleX: 0 }, { scaleX: 1, duration: 0.16, ease: 'power3.out' }, 1.82);
"""
)

# rows: alternate sliding, rows slam in
js.append(
    """
document.querySelectorAll('#rows .row').forEach((el) => {
  const id = Number(el.id.slice(1));
  const off = id - 8;
  const t0 = parseFloat(el.dataset.start);
  tl.fromTo(el, { scale: 1.3, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.08, ease: 'power3.out' }, t0);
  if (off !== 0) tl.fromTo(el, { x: off % 2 ? -60 : 60 }, { x: off % 2 ? 520 : -520, duration: 5.24 - t0, ease: 'none' }, t0);
});
// whole stack creeps in and shakes harder as the drop approaches
tl.fromTo('#rows', { scale: 1 }, { scale: 1.12, duration: 3.0, ease: 'power2.in' }, 2.24);
"""
)

# ring pulse and zoom
js.append(
    """
tl.set('#ring', { scale: 1 }, 5.24);
[5.24, 5.74, 5.99, 6.12].forEach((t, i) => {
  tl.fromTo('#ring', { scale: 1.5 + i * 0.1 }, { scale: 1, duration: 0.11, ease: 'power3.out' }, t);
});
tl.fromTo('#ring', { scale: 1 }, { scale: 16, duration: 0.26, ease: 'power3.in' }, 6.24);
"""
)

# flashes
js.append(
    """
const flash = (t, a = 0.85, d = 0.08) => tl.fromTo('#flash', { opacity: a }, { opacity: 0, duration: d, ease: 'power2.out' }, t);
[2.24, 3.24, 4.24, 4.74, 5.24, 5.74, 6.12].forEach((t) => flash(t, 0.28, 0.07));
flash(6.5, 0.95, 0.12);
[8.5, 10.5].forEach((t) => flash(t, 0.55, 0.08));
flash(12.5, 0.9, 0.12);
"""
)

# wall scroll
js.append(
    """
document.querySelectorAll('#wall .wr').forEach((el, i) => {
  tl.fromTo(el, { x: i % 2 ? -900 : 0 }, { x: i % 2 ? 0 : -900, duration: 6.0, ease: 'none' }, 6.5);
});
"""
)

# cards: punch in on every cut and shake the camera
js.append(
    """
const SHOTS = %s;
const WALLINK = %s;
SHOTS.forEach(([t, dur, i]) => {
  tl.set('#card' + i, { scale: 1, rotation: 0, y: 0, opacity: 0 }, 0);
  tl.set('#card' + i, { opacity: 1 }, t);
  tl.set('#card' + i, { opacity: 0 }, t + dur);
  const rot = (i %% 2 ? 1 : -1) * (i %% 3 === 0 ? 2.6 : 1.8);
  tl.fromTo('#card' + i, { scale: 1.14, rotation: rot, y: 26 }, { scale: 1, rotation: 0, y: 0, duration: 0.14, ease: 'power4.out' }, t);
  // slow push on hold for 1-second shots
  if (dur > 0.75) tl.fromTo('#card' + i, { scale: 1 }, { scale: 1.045, duration: dur - 0.14, ease: 'none' }, t + 0.14);
  const sx = (i %% 2 ? 1 : -1) * 16, sy = (i %% 3 - 1) * 12;
  tl.fromTo('#cam', { x: sx, y: sy }, { x: 0, y: 0, duration: 0.16, ease: 'power3.out' }, t);
});
SHOTS.forEach(([t, dur, i]) => tl.set('#wall', { color: WALLINK[i] }, t));
tl.fromTo('#barfill', { width: 0 }, { width: 1080, duration: 6.0, ease: 'none' }, 6.5);
tl.set('#endt', { scale: 1.8, opacity: 1 }, 0);
tl.fromTo('#endt', { scale: 1.8, opacity: 1 }, { scale: 1, opacity: 1, duration: 0.1, ease: 'power4.out' }, 12.5);
tl.fromTo('#endt', { scale: 1 }, { scale: 1.07, duration: 1.9, ease: 'none' }, 12.6);
// camera kick on the build-up beats
[2.24, 3.24, 4.24, 4.74, 5.24, 5.49, 5.74, 5.99, 6.12].forEach((t, k) => tl.fromTo('#cam', { x: (k %% 2 ? 1 : -1) * (6 + k * 1.2), y: (k %% 3 - 1) * 5 }, { x: 0, y: 0, duration: 0.12, ease: 'power2.out' }, t));
window.__timelines = window.__timelines || {};
window.__timelines['main'] = tl;
tl.seek(0);
""" % (str([[round(t0, 3), round(dur, 3), n] for n, src, ms, t0, dur, bg, *_ in shot_meta]),
   str([wall_ink(bg) for n, src, ms, t0, dur, bg, *_ in shot_meta]).replace("'", '"'))
)

cta_css = ""
if CTA_TEXT:
    cta_css = """
      #endc { position: absolute; left: 0; width: 1080px; top: 1180px; text-align: center; font: 600 44px 'Inter', sans-serif; color: %s; letter-spacing: .04em; }
    """ % BLACK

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
      #endt b {{ display: block; font-weight: inherit; }}{cta_css}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{f(END)}" data-width="{W}" data-height="{H}">
      <audio id="music" src="assets/audio/track.mp3" data-start="0" data-duration="{f(END)}" data-media-start="0.215" data-volume="1" data-timeline-role="music" data-track-index="9"></audio>
      <div id="bg"></div>
      <div id="cam">
        {chr(10).join(parts)}
      </div>
      <div id="flash"></div>
    </div>
    <script>
{chr(10).join(js)}
    </script>
  </body>
</html>
"""
Path(__file__).with_name("index.html").write_text(html)
print("wrote index.html;", len(shot_meta), "shots, drop at", DROP, "s, end", END, "s")
