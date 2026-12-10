"""The kit's core: a Video collects scenes, styles, animation code and sound events from components, then writes the project.

A component is a function  fn(v, uid, at, end, **params)  registered with @component("name"). It calls v.scene(...), v.css(...), v.js(...)
and v.ev(...). Ids are prefixed with uid so a component can be used several times. Times are absolute seconds.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HFKIT = Path(__file__).resolve().parent
COMPONENTS: dict[str, dict] = {}

DEFAULT_COLORS = {"dark": "#04141C", "light": "#CFF3FF", "ink": "#04141C", "accent": "#19B6FF", "accent2": "#2DEBD0", "white": "#F2FBFF"}


def component(name: str, formats: tuple[str, ...] = ("9:16",), key=None):
    """Register a component. `key(at, end, params)` may return the moments worth showing in an animatic."""
    def deco(fn):
        COMPONENTS[name] = {"fn": fn, "doc": (fn.__doc__ or "").strip(), "formats": formats, "key": key}
        return fn
    return deco


def tpl(text: str, **kw) -> str:
    """Replace $name$ tokens (keeps JavaScript braces readable)."""
    for k, v in kw.items():
        text = text.replace(f"${k}$", str(v))
    return text


class Grid:
    """The beat grid of the soundtrack: b(k) before the drop, d(k) after it (both are `period` apart)."""

    def __init__(self, period: float = 0.5, offset: float = 0.0, drop: float | None = None):
        self.period, self.offset, self.drop = period, offset, drop

    def b(self, k: float) -> float:
        return round(self.offset + self.period * k, 3)

    def d(self, k: float) -> float:
        return round((self.drop if self.drop is not None else self.offset) + self.period * k, 3)


PRELUDE_JS = """
const tl = gsap.timeline({paused:true});
const q = (s) => document.querySelector(s);
tl.set('#cam',{x:0,y:0},0); tl.set('#flash',{opacity:0},0);
if (document.getElementById('bg')) BG.forEach(([t,c]) => tl.set('#bg',{backgroundColor:c},t));
const slam = (sel,t,from=1.4,dur=0.1) => tl.fromTo(sel,{scale:from,opacity:0},{scale:1,opacity:1,duration:dur,ease:'power4.out'},t);
const kick = (t,a=10,k=0) => tl.fromTo('#cam',{x:(k%2?1:-1)*a,y:((k%3)-1)*a*0.5},{x:0,y:0,duration:0.14,ease:'power3.out'},t);
const flash = (t,a=0.5,d=0.1) => tl.fromTo('#flash',{opacity:a},{opacity:0,duration:d,ease:'power2.out'},t);
// damped spring, closed form: the step response 0 -> 1 after time t (w = speed: 8 slow, 14 normal, 24 snappy; z = damping, 1 = no overshoot). A pure function of t.
const spring = (t, w = 14, z = 0.82) => {
  if (t <= 0) return 0;
  if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t);
  const wd = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z * w / wd) * Math.sin(wd * t));
};
// the same spring as a GSAP ease (progress 0..1 -> value, overshoot included, ending exactly on 1): ease: SPRING(14, 0.8)
const SPRING = (w = 14, z = 0.82) => { const T = 5 / (Math.max(z, 0.2) * w), end = spring(T, w, z); return p => p >= 1 ? 1 : spring(p * T, w, z) / end; };
// a value that changes target many times, with one spring per change: track(v0, [[time, value, w?, z?], ...]) -> f(t). Use it for cursors and cameras.
const track = (v0, keys) => t => { let v = v0, p = v0; for (const [tk, val, w, z] of keys) { v += (val - p) * spring(t - tk, w, z); p = val; } return v; };
const lerp = (a,b,t) => a+(b-a)*t;
const sm = (a,b,x) => { const t=Math.min(1,Math.max(0,(x-a)/(b-a))); return t*t*(3-2*t); };
const hsh = (k,sd) => { const v=Math.sin(k*12.9898+sd*78.233)*43758.5453; return v-Math.floor(v)-0.5; };
const $ = (id) => document.getElementById(id);
"""

BASE_CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:@W@px;height:@H@px;overflow:hidden;background:@DARK@}
#root{position:relative;width:@W@px;height:@H@px;overflow:hidden;background:@DARK@;font-family:'@FONT@',sans-serif;letter-spacing:0;direction:@DIR@}
#bg{position:absolute;left:0;top:0;width:@W@px;height:@H@px;background:@DARK@}
#cam{position:absolute;left:0;top:0;width:@W@px;height:@H@px}
.sc{position:absolute;left:0;top:0;width:@W@px;height:@H@px;overflow:hidden}
.stack{position:absolute;left:0;width:@W@px;display:flex;flex-direction:column;align-items:center;gap:0}
.line{display:flex;flex-direction:row;justify-content:center;align-items:flex-start;gap:44px;width:@W@px}
.wd{position:relative;font-weight:var(--w,800);text-transform:var(--case,none);letter-spacing:var(--tr,0);line-height:1.28;white-space:nowrap;text-align:center}
.wd .m{display:block}
.wd .e{display:block;position:absolute;left:0;right:0;top:calc(100% - .34em);transform:scaleY(-1);opacity:.42;-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,.85),rgba(0,0,0,0) 62%);mask-image:linear-gradient(to bottom,rgba(0,0,0,.85),rgba(0,0,0,0) 62%)}
.ar{font-family:'@FONT@',sans-serif}
.glow{position:absolute;left:-200px;top:300px;width:1480px;height:1300px;border-radius:50%;background:radial-gradient(closest-side,rgba(25,182,255,.28),rgba(25,182,255,0));pointer-events:none}
.glow.big{top:200px;background:radial-gradient(closest-side,rgba(45,235,208,.28),rgba(25,182,255,0))}
#flash{position:absolute;left:0;top:0;width:@W@px;height:@H@px;background:#fff;opacity:0;pointer-events:none;z-index:50}
"""


class Video:
    def __init__(self, project: Path | str, duration: float, *, w: int = 1080, h: int = 1920, grid: Grid | None = None, colors: dict | None = None,
                 font: str = "Alexandria", lang: str = "ar", direction: str = "rtl", title: str = "", legacy_layout: bool = False, treatment: dict | None = None,
                 transparent: bool = False, region: tuple[int, int, int, int] | None = None):
        from . import treatment as tr
        self.project = Path(project)
        self.w, self.h, self.duration = w, h, float(duration)
        self.grid = grid or Grid()
        self.treatment = tr.fill(treatment) if treatment else None
        self.t = self.treatment                          # shorthand used by the treatment-native components
        base_colors = dict(DEFAULT_COLORS)
        self.weight, self.case, self.tracking = "800", "none", 0.0
        fonts_spec = "400;600;700;800;900"
        if self.t:
            pal = self.t["palette"]
            base_colors = {"dark": pal["bg_dark"], "light": pal["bg_light"], "ink": pal["ink"], "accent": pal["accent"], "accent2": pal["accent2"], "white": pal["white"]}
            fam, wt, spec = tr.font_for(self.t, lang)
            font, self.weight, fonts_spec = fam, wt, spec
            self.case, self.tracking = self.t["type"]["case"], float(self.t["type"]["tracking"])
        self.color_override = dict(colors or {})         # brand colours chosen for the video win over every treatment's palette, also for a beat from another style
        self.colors = {**base_colors, **self.color_override}
        self.font, self.lang, self.dir, self.title = font, lang, direction, title or self.project.name
        self.transparent = transparent                   # footage mode: the page has no background, so the render (a MOV with alpha) can be laid over the client's footage
        self.region = tuple(region) if region else None  # footage mode: the only part of the frame the beat may use (clear of the speaker); safe() returns it
        self.legacy = legacy_layout                      # reproduce the layout of the first shipped Veyrox video (before the QA fixes)
        self.scenes: list[dict] = []
        self.bg_extra: list[tuple[float, str]] = []
        self.overlays: list[str] = []
        self.notes: list[str] = []                       # build-time observations the director must read (printed by kit_build, saved in kit_manifest.json)
        self._camera: dict | None = None                   # a free camera path for the next scene (set by kit_build from the beat's "camera")
        self._zoom_in: tuple[float, float] | None = None   # a zoom-through arriving: (time, duration), consumed by the next scene()
        self.focus = (w // 2, h // 2)                 # where the last scene's key element was: a carried-shape transition starts there
        self.scene_no, self.scene_total, self.scene_label = 0, 0, ""     # set by kit_build for the HUD
        self._icons: dict | None = None
        self._uid_n = 0
        self._css: dict[str, str] = {}
        self._js: list[str] = []
        self._fonts: dict[str, str | None] = {font: fonts_spec}
        self.events: list[dict] = []
        self._wcache_path = HFKIT / "text_widths.json"
        self._wcache = json.loads(self._wcache_path.read_text()) if self._wcache_path.exists() else {}

    # ----------------------------------------------------------------- colours and fonts
    def color(self, c: str) -> str:
        return self.colors.get(c, c)

    def need_font(self, family: str, weights: str | None = None) -> None:
        self._fonts.setdefault(family, weights)

    # ----------------------------------------------------------------- text
    def width100(self, text: str, font: str | None = None, weight: str | None = None) -> float:
        font = font or self.font
        weight = weight or self.weight
        key = f"{font}|{weight}|{text}"
        if key not in self._wcache:
            import sys as _s; _s.path.insert(0, str(HFKIT.parent)); import local_fonts; local_fonts.css_file(font)   # offline font CSS
            for attempt in range(3):          # a font download can fail once; the second try nearly always works
                r = subprocess.run(["node", str(HFKIT / "measure_text.mjs"), json.dumps([text], ensure_ascii=False), font, weight], capture_output=True, text=True)
                if r.returncode == 0:
                    break
            if r.returncode != 0:
                raise RuntimeError(f"could not measure '{text}' in {font}: {(r.stderr or r.stdout)[-300:]}")
            self._wcache[key] = json.loads(r.stdout.strip().splitlines()[-1])[text]
            self._wcache_path.write_text(json.dumps(self._wcache, ensure_ascii=False, indent=0))
        return self._wcache[key]

    def fit(self, text: str, size: int, maxw: int | None = None, font: str | None = None, weight: str | None = None) -> int:
        """The largest font size up to `size` at which the text fits `maxw` pixels (real browser measurement; case and tracking of the treatment count)."""
        maxw = maxw or int(self.w * 0.852)
        shown = text.upper() if self.case == "upper" else text.lower() if self.case == "lower" else text
        width = self.width100(shown, font, weight) + self.tracking * 100 * len(shown)
        return min(size, int(maxw / width * 100))

    def wd(self, id_: str, text: str, size: int, color: str, echo: bool = True, extra: str = "", maxw: int | None = None, font: str | None = None, weight: str | None = None, attrs: str = "") -> str:
        """A word or phrase fitted to the frame, with the faded mirrored echo underneath when asked. `attrs` is added to the text elements (for example data-layout-allow-occlusion)."""
        font = font or self.font
        weight = weight or self.weight
        if font != self.font:
            self.need_font(font, None)
        size = self.fit(text, size, maxw, font, weight)
        if font != self.font:
            extra += f"font-family:'{font}',serif;font-weight:{weight};"
        e = f'<span class="e" aria-hidden="true" data-layout-ignore>{text}</span>' if echo else ""
        return f'<div class="wd" id="{id_}" {attrs} style="font-size:{size}px;color:{self.color(color)};{extra}"><span class="m" {attrs}>{text}</span>{e}</div>'

    # ----------------------------------------------------------------- registration
    def scene(self, sid: str, start: float, end: float, bg: str, html: str) -> None:
        style = ""
        if self.t:       # per-scene typography so a beat can come from another style than the rest of the video
            case = "uppercase" if self.case == "upper" else "lowercase" if self.case == "lower" else "none"
            style = f"font-family:'{self.font}',sans-serif;--w:{self.weight};--case:{case};--tr:{self.tracking}em;--radius:{self.t['shape']['radius']}px;--stroke:{self.t['shape']['stroke']}px;"
        if self.transparent:       # a plate of the beat's own ground colour behind the content: whatever the footage does, the words sit on a known colour
            x0, y0, x1, y1 = self.region or (0, 0, self.w, self.h)
            pad = 28
            html = (f'<div id="plate_{sid}" style="position:absolute;left:{x0 - pad}px;top:{y0 - pad}px;width:{x1 - x0 + 2 * pad}px;height:{y1 - y0 + 2 * pad}px;border-radius:{40 if self.region else 0}px;'
                    f'background:{self.color(bg)};opacity:0.9;box-shadow:0 20px 60px rgba(0,0,0,.35)"></div>') + html
            self.js(f"tl.fromTo('#plate_{sid}',{{opacity:0,y:24}},{{opacity:0.9,y:0,duration:0.3,ease:'power2.out'}},{round(start, 3)});"
                    f"tl.to('#plate_{sid}',{{opacity:0,duration:0.25}},{round(end - 0.3, 3)});")
        if self._camera:                                                # a free camera over the whole scene: pans, tilts, rolls and zooms along the beat's keyframes
            html = f'<div id="cm_{sid}" style="position:absolute;left:0;top:0;width:{self.w}px;height:{self.h}px">{html}</div>'
            self.js(self.camera_path(f"#cm_{sid}", start, end, self._camera["keys"], bleed=self._camera.get("bleed", False)))
            self._camera = None
        if self._zoom_in and abs(self._zoom_in[0] - start) < 0.01:      # the camera arrives: this scene flies in from small, with a little overshoot, like the next ring coming up
            t0, d = self._zoom_in
            html = self._zoom_wrap(sid, html)
            self.js(f"tl.set('#zm_{sid}',{{transformOrigin:'50% 50%'}},0);\n"
                    f"tl.fromTo('#zm_{sid}',{{scale:0.42}},{{scale:1,duration:{d},ease:'back.out(1.5)'}},{round(t0, 3)});\n"
                    f"tl.fromTo('#zm_{sid}',{{opacity:0}},{{opacity:1,duration:{round(d * 0.3, 3)},ease:'power1.out'}},{round(t0, 3)});\n")
        self._zoom_in = None
        self.scenes.append({"id": sid, "start": round(start, 3), "end": round(end, 3), "bg": self.color(bg), "html": html, "style": style})

    def note(self, msg: str) -> None:
        if msg not in self.notes:
            self.notes.append(msg)

    def _zoom_wrap(self, sid: str, html: str) -> str:
        """The scene's content in one full-frame wrapper that a zoom-through can scale (the component's own camera works on #in_<id>, inside it)."""
        if html.startswith(f'<div id="zm_{sid}"'):          # a middle scene arrives and dives: one wrapper, or the two scales would multiply
            return html
        return f'<div id="zm_{sid}" style="position:absolute;left:0;top:0;width:{self.w}px;height:{self.h}px">{html}</div>'

    def bg_at(self, t: float, color: str) -> None:
        self.bg_extra.append((round(t, 3), self.color(color)))

    def css(self, key: str, text: str) -> None:
        self._css.setdefault(key, text)

    def js(self, text: str) -> None:
        self._js.append(text)

    def ev(self, t: float, kind: str, intensity: int = 2, label: str | None = None, t_end: float | None = None, sound: str | None = None, note: int | None = None) -> None:
        e: dict = {"t": round(t, 3), "kind": kind, "intensity": intensity}
        if sound:
            e["sound"] = sound
        if note is not None:
            e["note"] = note
        if label:
            e["label"] = label
        if t_end is not None:
            e["t_end"] = round(t_end, 3)
        self.events.append(e)

    # ----------------------------------------------------------------- treatment helpers (used by the treatment-native components)
    def use(self, treatment: dict | None) -> dict | None:
        """Switch the video's current treatment (colours, font, case, tracking, motion...) and return the previous one, so a beat can come from another
        style than the rest. Call use(previous) to switch back. Components read v.t at build time, so a switch affects only the beats built while it is set."""
        from . import treatment as tr
        prev = self.t
        self.treatment = self.t = tr.fill(treatment) if treatment else None
        if self.t:
            pal = self.t["palette"]
            self.colors = {**self.colors, "dark": pal["bg_dark"], "light": pal["bg_light"], "ink": pal["ink"], "accent": pal["accent"], "accent2": pal["accent2"], "white": pal["white"], **self.color_override}
            self.font, self.weight, spec = tr.font_for(self.t, self.lang)
            self.case, self.tracking = self.t["type"]["case"], float(self.t["type"]["tracking"])
            self.need_font(self.font, spec)
        return prev

    def safe(self) -> tuple[int, int, int, int]:
        """The rectangle (x0, y0, x1, y1) where text should stay: clear of the Reels/Shorts interface on 9:16, margins elsewhere."""
        if self.region:
            return self.region
        if self.h > self.w:
            return int(self.w * 0.06), int(self.h * 0.135), int(self.w * 0.88), int(self.h * 0.76)
        return int(self.w * 0.06), int(self.h * 0.09), int(self.w * 0.94), int(self.h * 0.91)

    def digits(self) -> tuple[str, str] | None:
        """(font, weight) to use for numbers when the treatment's typeface has old-style figures, else None. Registers the font."""
        from .treatment import DIGIT_FONTS
        if not self.t or self.lang in ("ar", "fa", "ur"):
            return None
        d = DIGIT_FONTS.get(self.t["type"]["family"])
        if not d:
            return None
        self.need_font(d[0], d[2])
        return d[0], d[1]

    def text_w(self, text: str, size: int) -> int:
        """Rendered width in px of `text` at font size `size` (case and tracking of the current treatment included)."""
        shown = text.upper() if self.case == "upper" else text.lower() if self.case == "lower" else text
        return int(self.width100(shown) * size / 100 + self.tracking * size * len(shown))

    def uid(self, prefix: str = "x") -> str:
        self._uid_n += 1
        return f"{prefix}{self._uid_n}"

    def sp(self, base: float) -> float:
        """A duration scaled by the treatment's speed."""
        return round(base * (self.t["motion"]["speed"] if self.t else 1.0), 3)

    def ease(self, name: str | None = None) -> str:
        """The treatment's easing as a JavaScript expression for a GSAP `ease:` value: a quoted name ('power2.out') or a spring function (SPRING(14,0.8))."""
        from .treatment import EASES
        e = EASES[name or (self.t["motion"]["ease"] if self.t else "smooth")]
        return e if e.startswith("SPRING(") else f"'{e}'"

    def enter(self, sel: str, t: float, kind: str | None = None, idx: int = 0, dx: float | None = None) -> str:
        """GSAP code that brings `sel` on at time t in the treatment's entrance style (or `kind`). An entrance at t = 0 starts visible (it moves but does not
        fade in from nothing), so the first frame, which becomes the thumbnail, is never empty."""
        if t < 0.02:                         # on frame 0 a long slide or scatter would start off-screen: use a short one
            kind = kind or (self.t["motion"]["enter"] if self.t else "rise")
            if kind == "slide":
                dx = 50 * (-1 if self.dir == "rtl" else 1) * -1
            elif kind == "scatter":
                kind = "rise"
        code = self._enter(sel, t, kind, idx, dx)
        if t < 0.02:
            code = code.replace("opacity:0", "opacity:1").replace("inset(-30% -10% 130% -10%)", "inset(-30% -10% 30% -10%)")
        return code

    def _enter(self, sel: str, t: float, kind: str | None = None, idx: int = 0, dx: float | None = None) -> str:
        m = self.t["motion"] if self.t else {"enter": "rise", "speed": 1.0, "hit": 1.4}
        kind = kind or m["enter"]
        e = self.ease()
        t = round(t, 3)
        sgn = -1 if self.dir == "rtl" else 1
        if kind == "slam":
            return f"tl.fromTo('{sel}',{{scale:{m['hit']},opacity:0}},{{scale:1,opacity:1,duration:{self.sp(0.12)},ease:'power4.out'}},{t});\n"
        if kind == "pop":
            pe = e if e.startswith("SPRING(") else "'back.out(2.4)'"
            return f"tl.fromTo('{sel}',{{scale:0.55,opacity:0}},{{scale:1,opacity:1,duration:{self.sp(0.34)},ease:{pe}}},{t});\n"
        if kind == "blur":
            return f"tl.fromTo('{sel}',{{opacity:0,filter:'blur(18px)',y:10}},{{opacity:1,filter:'blur(0px)',y:0,duration:{self.sp(0.55)},ease:{e}}},{t});\n"
        if kind == "slide":
            x = dx if dx is not None else -260 * sgn
            return f"tl.fromTo('{sel}',{{x:{x},opacity:0}},{{x:0,opacity:1,duration:{self.sp(0.48)},ease:{e}}},{t});\n"
        if kind == "mask":
            return f"tl.fromTo('{sel}',{{clipPath:'inset(-30% -10% 130% -10%)',y:24}},{{clipPath:'inset(-30% -10% -30% -10%)',y:0,duration:{self.sp(0.5)},ease:{e}}},{t});\n"   # generous margins so descenders are never clipped
        if kind == "scatter":
            h = lambda k: ((idx * 7919 + k * 104729) % 1000) / 1000 - 0.5
            return (f"tl.fromTo('{sel}',{{x:{int(h(1) * 700)},y:{int(h(2) * 600)},rotation:{int(h(3) * 60)},opacity:0}},"
                    f"{{x:0,y:0,rotation:0,opacity:1,duration:{self.sp(0.62)},ease:{e}}},{t});\n")
        if kind == "stepped":
            return f"tl.fromTo('{sel}',{{y:34,rotation:{2 if idx % 2 else -2},opacity:0}},{{y:0,rotation:0,opacity:1,duration:{self.sp(0.34)},ease:'steps(3)'}},{t});\n"
        return f"tl.fromTo('{sel}',{{y:60,opacity:0}},{{y:0,opacity:1,duration:{self.sp(0.5)},ease:{e}}},{t});\n"          # rise

    def leave(self, sel: str, t: float, kind: str | None = None) -> str:
        kind = kind or (self.t["motion"]["exit"] if self.t else "cut")
        t = round(t, 3)
        if kind == "fade":
            return f"tl.to('{sel}',{{opacity:0,duration:{self.sp(0.25)}}},{t});\n"
        if kind == "slide":
            return f"tl.to('{sel}',{{x:{300 if self.dir == 'rtl' else -300},opacity:0,duration:{self.sp(0.3)},ease:'power2.in'}},{t});\n"
        return ""

    def cam(self, t: float, amp: int = 10, k: int = 0) -> str:
        """A camera reaction on a strong moment: only treatments with a 'kick' camera get one."""
        return f"kick({round(t, 3)},{amp},{k});\n" if self.t and self.t["motion"]["camera"] == "kick" else ""

    def drift(self, uid: str, start: float, end: float) -> str:
        """The treatment's idle camera for a scene: a slow drift across it ('drift') or a slow push-in ('push'). Static and kick treatments get nothing here."""
        cam = self.t["motion"]["camera"] if self.t else "static"
        d = round(end - start, 3)
        if cam == "push":
            return f"tl.fromTo('#in_{uid}',{{transformOrigin:'50% 50%',scale:1}},{{scale:1.07,duration:{d},ease:'none'}},{round(start, 3)});\n"
        if cam != "drift":
            return ""
        return f"tl.fromTo('#in_{uid}',{{x:-14,y:8,scale:1.015}},{{x:14,y:-8,scale:1.03,duration:{d},ease:'none'}},{round(start, 3)});\n"

    def icon(self, name: str, size: int, color: str, stroke: float = 2.0, fill: str = "none") -> str:
        """A Lucide icon (ISC licence, vendored in hfkit/icons/lucide.json) as inline SVG. `color` is a palette name, a hex or 'currentColor'."""
        if self._icons is None:
            self._icons = json.loads((HFKIT / "icons" / "lucide.json").read_text())["icons"]
        if name not in self._icons:
            raise SystemExit(f"icon '{name}' is not vendored. Available: {', '.join(sorted(self._icons))}. Add it to hfkit/icons/fetch_icons.py and run it.")
        return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="{self.color(fill) if fill != "none" else "none"}" stroke="{self.color(color)}" stroke-width="{stroke}" stroke-linecap="round" '
                f'stroke-linejoin="round" style="display:block;flex:none">{self._icons[name]}</svg>')

    def camera_path(self, sel: str, at: float, end: float, keys: list[dict], bleed: bool = False) -> str:
        """A free camera over a whole scene (the element `sel` is the camera): it travels through keyframes, panning right and left, tilting up and down, rolling a little and
        zooming in and out, with soft eases between them so it never stops dead. keys = [{"t": seconds from the scene start, "scale": 1.2, "focus": (x, y), "rot": -2, "ease": "sine.inOut"}, ...];
        the focus point is brought to the centre of the frame at that scale (scale 1 and the frame centre is the resting view). bleed = the text may leave the frame while it moves
        (the frame QA then does not report it); leave it off to have the QA check that every word stays in view."""
        W, H = self.w, self.h
        ks = sorted(keys, key=lambda k: k["t"])
        def state(k: dict) -> str:
            sc = k.get("scale", 1.0)
            fx, fy = k.get("focus", (W / 2, H / 2))
            return f"scale:{sc},x:{sc * (W / 2 - fx):.1f},y:{sc * (H / 2 - fy):.1f},rotation:{k.get('rot', 0)}"
        js = f"tl.set('{sel}',{{transformOrigin:'50% 50%',{state(ks[0])}}},0);\n"
        js += f"tl.set('{sel}',{{{state(ks[0])}}},{round(at, 3)});\n"
        if bleed:
            js += f"tl.set('{sel}',{{attr:{{'data-qa-bleed':'1'}}}},{round(at, 3)});\n"
        for a, b in zip(ks, ks[1:]):
            js += f"tl.to('{sel}',{{{state(b)},duration:{round(b['t'] - a['t'], 3)},ease:'{a.get('ease', 'sine.inOut')}'}},{round(at + a['t'], 3)});\n"
        return js

    def camera(self, uid: str, at: float, moves: list[dict]) -> str:
        """Camera moves inside a scene (the scene's #in_<uid> wrapper is the camera). Each move: {"t": seconds, "scale": 1.6, "focus": (x, y), "dur": 0.9}; the focus point
        is brought to the centre of the frame at that scale; scale 1 with the frame centre is the resting view. Eases are critically damped springs (no bounce).
        Keep text that is readable during a move inside the frame at that scale: the frame QA reports text that gets cut off."""
        W, H = self.w, self.h
        js = f"tl.set('#in_{uid}',{{transformOrigin:'0 0',scale:1,x:0,y:0}},{round(at, 3)});\n"
        for m in moves:
            sc = m["scale"]
            fx, fy = m.get("focus", (W / 2, H / 2))
            e = m.get("ease") or "SPRING(8,1)"
            e = e if e.startswith("SPRING(") else f"'{e}'"
            js += f"tl.to('#in_{uid}',{{scale:{sc},x:{W / 2 - sc * fx:.1f},y:{H / 2 - sc * fy:.1f},duration:{self.sp(m.get('dur', 0.9))},ease:{e}}},{round(m['t'], 3)});\n"
        return js

    def hud(self, uid: str, bg: str, at: float, end: float, label: str = "") -> str:
        """The viewfinder frame some treatments ask for (texture.hud = 'viewfinder'): corner brackets, SCENE nn / total, a label and a running timecode.
        Decoration only: the text is marked so the frame QA and the layout check ignore it. Returns HTML for the scene; registers the timecode animation."""
        if not (self.t and self.t["texture"].get("hud") == "viewfinder") or self.transparent:
            return ""
        from .components._util import luminance
        col = "#FFFFFF" if luminance(self.color(bg)) < 0.5 else "#111111"
        m, arm, st = int(self.w * 0.045), int(self.w * 0.075), 4
        x0, y0, x1, y1 = self.safe()
        ig = "data-qa-ignore data-layout-ignore"
        corner = lambda css: f'<i style="position:absolute;width:{arm}px;height:{arm}px;{css}"></i>'
        html = (f'<div style="position:absolute;inset:0;opacity:.55;pointer-events:none;color:{col}">'
                + corner(f"left:{m}px;top:{m}px;border-left:{st}px solid {col};border-top:{st}px solid {col}")
                + corner(f"right:{m}px;top:{m}px;border-right:{st}px solid {col};border-top:{st}px solid {col}")
                + corner(f"left:{m}px;bottom:{m}px;border-left:{st}px solid {col};border-bottom:{st}px solid {col}")
                + corner(f"right:{m}px;bottom:{m}px;border-right:{st}px solid {col};border-bottom:{st}px solid {col}"))
        tx = lambda css, id_, text: f'<span {ig} id="{id_}" style="position:absolute;{css};font:600 26px/1 monospace;letter-spacing:.14em;white-space:nowrap">{text}</span>'
        no = f"SCENE {self.scene_no:02d} / {self.scene_total:02d}" if self.scene_total else ""
        html += tx(f"left:{x0}px;top:{y0 - 44}px", f"{uid}_h1", (label or self.scene_label).upper()[:24])
        html += tx(f"right:{self.w - x1}px;top:{y0 - 44}px", f"{uid}_h2", no)
        html += tx(f"left:{x0}px;top:{y1 + 8}px", f"{uid}_h3", "&#9679; REC")
        html += tx(f"right:{self.w - x1}px;top:{y1 + 8}px", f"{uid}_tc", "00:00:00")
        html += "</div>"
        d = round(end - at, 3)
        self.js(f"{{const o={{p:0}};tl.to(o,{{p:1,duration:{d},ease:'none',onUpdate:()=>{{const t={round(at, 3)}+o.p*{d},f=Math.floor(t*30)%30,s=Math.floor(t)%60,m=Math.floor(t/60);"
                f"$('{uid}_tc').textContent=String(m).padStart(2,'0')+':'+String(s).padStart(2,'0')+':'+String(f).padStart(2,'0');}}}},{round(at, 3)});}}\n")
        return html

    def surface(self, bg: str) -> dict:
        """CSS values for a card/chip surface on a scene of colour `bg`, by the treatment's depth, shape and palette."""
        from .components._util import luminance, rgba
        c = self.color(bg)
        light = luminance(c) > 0.5
        sh, depth = (self.t["shape"], self.t["depth"]) if self.t else ({"radius": 24, "stroke": 3}, "flat")
        ink, acc, white = self.color("ink"), self.color("accent"), self.color("white")
        s = {"radius": f"{min(sh['radius'], 56)}px", "stroke": f"{sh['stroke']}px", "ink": ink if light else white, "bg": "#fff" if light else rgba(white, 0.07),
             "border": f"{sh['stroke']}px solid {ink if light else rgba(white, 0.5)}", "shadow": "none"}
        if depth == "float":
            s.update(bg="#fff" if light else "#1c2027", border="0 solid transparent", shadow="0 18px 50px rgba(0,0,0,.20)", ink=ink if light else white)
        elif depth == "glass" and light:        # frosted white glass with dark text: white text on pale glass over a light scene is unreadable
            s.update(bg=f"linear-gradient(160deg,rgba(255,255,255,.82),{rgba(acc, .14)})", border=f"{max(sh['stroke'], 2)}px solid {rgba(acc, .65)}",
                     shadow=f"0 14px 44px {rgba(acc, .25)}", ink=ink)
        elif depth == "glass":
            s.update(bg=f"linear-gradient(160deg,{rgba(acc, .20)},{rgba(self.color('dark'), .85)})", border=f"{max(sh['stroke'], 2)}px solid {rgba(acc, .7)}",
                     shadow=f"0 0 60px {rgba(acc, .30)}", ink=white)
        elif depth == "neon" and light:         # a dark chip with a neon edge
            s.update(bg=rgba(self.color("dark"), .94), border=f"{max(sh['stroke'], 2)}px solid {acc}", shadow=f"0 0 28px {rgba(acc, .55)}", ink=white)
        elif depth == "neon":
            s.update(bg="rgba(0,0,0,.35)", border=f"{max(sh['stroke'], 2)}px solid {acc}", shadow=f"0 0 28px {rgba(acc, .7)}, inset 0 0 18px {rgba(acc, .25)}", ink=white)
        elif depth == "paper":
            s.update(bg="#fffdf4" if light else "#2b2622", border=f"{max(sh['stroke'], 3)}px solid {ink if light else white}", shadow=f"7px 7px 0 {ink if light else rgba(white, .5)}")
        return s

    def depth_layers(self, uid: str, bg: str) -> str:
        """Background decoration for a scene by the treatment's depth and texture: grain, paper dust, vignette, glow."""
        if not self.t or self.transparent:
            return ""
        from .components._util import luminance, rgba
        depth, tx = self.t["depth"], self.t["texture"]
        light = luminance(self.color(bg)) > 0.5
        html = ""
        grain = tx["grain"] if depth not in ("paper",) else max(tx["grain"], 0.18)
        if depth in ("paper", "grain") or tx["grain"] > 0:
            html += (f'<svg class="dl" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" style="mix-blend-mode:{"multiply" if light else "screen"}"><filter id="{uid}_nz">'
                     f'<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 {0.2 if light else 0.9}  0 0 0 0 {0.15 if light else 0.9}  0 0 0 0 {0.1 if light else 0.9}  0 0 0 0.9 0"/></filter>'
                     f'<rect width="{self.w}" height="{self.h}" filter="url(#{uid}_nz)" opacity="{min(0.5, max(grain, 0.05)) * (1.6 if light else 1.0):.2f}"/></svg>')
        if depth == "paper":
            html += "".join(f'<i class="dust" style="left:{(i * 197) % 1040}px;top:{(i * 331) % 1880}px;width:{2 + i % 4}px;height:{2 + i % 3}px;opacity:{0.25 + (i % 5) / 12:.2f}"></i>' for i in range(40))
        if depth in ("glass", "neon"):
            acc = self.color("accent")
            html += f'<div class="dl" style="left:-200px;top:{int(self.h * 0.16)}px;width:{self.w + 400}px;height:{int(self.h * 0.68)}px;border-radius:50%;background:radial-gradient(closest-side,{rgba(acc, .26)},{rgba(acc, 0)})"></div>'
        if tx["vignette"] > 0:
            a = min(0.7, tx["vignette"])
            html += f'<div class="dl" style="left:0;top:0;width:{self.w}px;height:{self.h}px;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 55%,rgba(0,0,0,{a:.2f}) 100%)"></div>'
        return html

    def depth_css(self) -> str:
        self.css("depth", ".dl{position:absolute;pointer-events:none}.dust{position:absolute;border-radius:50%;background:#2a2118}")
        return ""

    def transition(self, kind: str, t: float, color: str | None = None, dur: float = 0.32) -> None:
        """A scene change at time t (the background switches at t, the overlay hides the switch). kinds: flash, wipe, slide, iris, tear."""
        from .treatment import TRANSITION_FALLBACK
        if kind in TRANSITION_FALLBACK:
            self.note(f"transition-fallback: '{kind}' is not implemented, so the scene change became '{TRANSITION_FALLBACK[kind]}' at {t:g}s")
        kind = TRANSITION_FALLBACK.get(kind, kind)
        if kind == "cut":
            return
        n = self.uid("tr")
        col = self.color(color or "accent")
        t = round(t, 3)
        dur = self.sp(dur)
        if kind == "zoom":
            # the camera dives into the key element of the scene that is ending (it swells until it swallows the frame), then the next scene flies in from small
            prev = self.scenes[-1] if self.scenes else None
            if not prev:
                return
            fx, fy = self.focus
            d_out, d_in = self.sp(0.42), self.sp(0.55)
            sel = f"#zm_{prev['id']}"
            prev["html"] = self._zoom_wrap(prev["id"], prev["html"])
            self.js(f"tl.set('{sel}',{{transformOrigin:'{int(fx)}px {int(fy)}px'}},0);\n"
                    f"tl.set('{sel}',{{attr:{{'data-qa-bleed':'1'}}}},{round(t - d_out, 3)});\n"      # text is meant to leave the frame during the dive
                    f"tl.fromTo('{sel}',{{scale:1}},{{scale:5,duration:{d_out},ease:'power3.in'}},{round(t - d_out, 3)});\n"
                    f"tl.to('{sel}',{{opacity:0,duration:{round(d_out * 0.35, 3)},ease:'power1.in'}},{round(t - d_out * 0.35, 3)});\n"
                    f"flash({t},0.22,{self.sp(0.14)});\n")
            self._zoom_in = (t, d_in)
            self.ev(t - d_out * 0.7, "transition", 2, label="zoom", sound="whoosh_m")
            return
        if kind == "flash":
            self.js(f"flash({t},0.85,{self.sp(0.16)});\n")
            self.ev(t, "transition", 1, label="flash", sound="whoosh_s")
            return
        prev = self.scenes[-1] if self.scenes else None       # content under a covering shape fades out first: it cannot be read there, and the contrast check would measure the shape
        if prev and f'id="in_{prev["id"]}"' in prev["html"]:
            self.js(f"tl.to('#in_{prev['id']}',{{opacity:0,duration:{round(dur * 0.4, 3)},ease:'power1.in'}},{round(t - dur * 1.05, 3)});\n")      # done before the shape reaches the text
        poly = ""
        if kind == "tear":
            left = ",".join(f"{(i * 5 + 3) % 8}% {int(100 * i / 10)}%" for i in range(11))
            right = ",".join(f"{100 - (i * 7 + 2) % 9}% {int(100 - 100 * i / 10)}%" for i in range(11))
            poly = f"clip-path:polygon({left},{right});"
        if kind == "carry":
            import math
            fx, fy = self.focus
            r0 = 38
            far = max(math.hypot(a, b) for a in (fx, self.w - fx) for b in (fy, self.h - fy))
            full = round(far / r0 * 1.15, 2)
            self.overlays.append(f'<div id="{n}" style="position:absolute;left:{int(fx) - r0}px;top:{int(fy) - r0}px;width:{2 * r0}px;height:{2 * r0}px;border-radius:50%;background:{col};opacity:0;pointer-events:none"></div>')
            t_dot = round(t - dur - 0.22, 3)
            self.js(f"tl.set('#{n}',{{opacity:0,scale:0}},0);\n"
                    f"tl.fromTo('#{n}',{{opacity:1,scale:0}},{{opacity:1,scale:1,duration:0.2,ease:'back.out(3)'}},{t_dot});\n"
                    f"tl.to('#{n}',{{scale:{full},duration:{dur},ease:'power3.in'}},{round(t - dur, 3)});\n"
                    f"tl.set('#{n}',{{opacity:0}},{round(t + 0.02, 3)});\n")
            self.ev(t_dot, "pop", 1, sound="pop")
            self.ev(t - dur * 0.6, "transition", 2, label="carry", sound="whoosh_m")
            return
        if kind == "iris":
            self.overlays.append(f'<div id="{n}" style="position:absolute;left:0;top:0;width:{self.w}px;height:{self.h}px;background:{col};clip-path:circle(0% at 50% 50%);pointer-events:none"></div>')
            self.js(f"tl.set('#{n}',{{opacity:1}},0);\ntl.fromTo('#{n}',{{clipPath:'circle(0% at 50% 50%)'}},{{clipPath:'circle(75% at 50% 50%)',duration:{dur},ease:'power2.in'}},{round(t - dur, 3)});\ntl.set('#{n}',{{opacity:0}},{round(t + 0.02, 3)});\n")
            self.ev(t - 0.05, "transition", 2, label="iris", sound="suck")
            return
        vertical = kind == "slide"
        move = "yPercent" if vertical else "xPercent"
        sgn = -1 if (self.dir == "rtl" and not vertical) else 1
        # the starting position is set by GSAP, never by a CSS transform (HyperFrames rejects a CSS transform that GSAP also animates)
        self.overlays.append(f'<div id="{n}" style="position:absolute;left:0;top:0;width:{self.w}px;height:{self.h}px;background:{col};{poly}pointer-events:none"></div>')
        self.js(f"tl.set('#{n}',{{{move}:{-105 * sgn}}},0);\ntl.fromTo('#{n}',{{{move}:{-105 * sgn}}},{{{move}:{105 * sgn},duration:{dur},ease:'power2.inOut'}},{round(t - dur / 2, 3)});\n")
        self.ev(t, "transition", 2, label=kind, sound="whoosh_m" if kind != "tear" else "brush")

    # ----------------------------------------------------------------- output
    def _fonts_link(self) -> str:
        parts = []
        for fam, wts in self._fonts.items():
            parts.append(f"family={fam.replace(' ', '+')}" + (f":wght@{wts}" if wts else ""))
        return "https://fonts.googleapis.com/css2?" + "&".join(parts) + "&display=block"

    def build(self, vendor: bool = True) -> dict:
        first_bg = self.scenes[0]["bg"] if self.scenes else self.colors["dark"]
        bg = [[0.0, first_bg]] + [[s["start"], s["bg"]] for s in self.scenes[1:]]
        bg += [[t, c] for t, c in self.bg_extra]
        bg.sort(key=lambda x: x[0])
        css = BASE_CSS + "\n".join(self._css.values())
        if self.transparent:
            css += "\nhtml,body,#root,#bg{background:transparent !important}"
        if self.t:
            sh = self.t["shape"]
            css += f"\n#root{{--w:{self.weight};--case:{'uppercase' if self.case == 'upper' else 'lowercase' if self.case == 'lower' else 'none'};--tr:{self.tracking}em;--radius:{sh['radius']}px;--stroke:{sh['stroke']}px}}"
        for k, val in {"W": self.w, "H": self.h, "FONT": self.font, "DIR": self.dir, **{n.upper(): c for n, c in self.colors.items()}}.items():
            css = css.replace(f"@{k}@", str(val))
        scenes_html = "\n".join(
            f'<div class="clip sc" id="sc_{s["id"]}" data-start="{s["start"]}" data-duration="{round(s["end"] - s["start"], 3)}" data-track-index="1"' + (f' style="{s["style"]}"' if s.get("style") else "") + f'>{s["html"]}</div>' for s in self.scenes)
        js = f"const BG = {json.dumps(bg)};\n" + PRELUDE_JS + "\n".join(self._js) + "\nwindow.__timelines = window.__timelines || {};\nwindow.__timelines['main'] = tl;\ntl.seek(0);\n"
        audio = (self.project / "mix_audio.html").read_text() if (self.project / "mix_audio.html").exists() else ""
        html = f"""<!doctype html>
<html lang="{self.lang}" dir="{self.dir}">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width={self.w}, height={self.h}"/>
<title>{self.title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="{self._fonts_link()}" rel="stylesheet"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{css}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{self.duration:g}" data-width="{self.w}" data-height="{self.h}">
{audio}
{'' if self.transparent else '<div id="bg"></div>'}
<div id="cam">
{scenes_html}
</div>
{chr(10).join(self.overlays)}
<div id="flash"></div>
</div>
<script>
{js}
</script>
</body>
</html>
"""
        self.project.mkdir(parents=True, exist_ok=True)
        (self.project / "index.html").write_text(html)
        events = sorted(self.events, key=lambda e: (e["t"], e["kind"]))
        (self.project / "timeline.json").write_text(json.dumps({"duration_s": self.duration, "vo_segments": [], "events": events}, ensure_ascii=False, indent=1))
        aj = self.project / "audio.json"
        if aj.exists():
            a = json.loads(aj.read_text())
            a["duration_s"] = self.duration
            aj.write_text(json.dumps(a))
        if vendor:
            import sys
            sys.path.insert(0, str(ROOT / "scripts"))
            from vendor_assets import vendor as do_vendor
            do_vendor(self.project)
        return {"scenes": len(self.scenes), "events": len(events), "duration": self.duration}
