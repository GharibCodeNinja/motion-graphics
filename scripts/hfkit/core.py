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
BG.forEach(([t,c]) => tl.set('#bg',{backgroundColor:c},t));
const slam = (sel,t,from=1.4,dur=0.1) => tl.fromTo(sel,{scale:from,opacity:0},{scale:1,opacity:1,duration:dur,ease:'power4.out'},t);
const kick = (t,a=10,k=0) => tl.fromTo('#cam',{x:(k%2?1:-1)*a,y:((k%3)-1)*a*0.5},{x:0,y:0,duration:0.14,ease:'power3.out'},t);
const flash = (t,a=0.5,d=0.1) => tl.fromTo('#flash',{opacity:a},{opacity:0,duration:d,ease:'power2.out'},t);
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
.wd{position:relative;font-weight:800;line-height:1.28;white-space:nowrap;text-align:center}
.wd .m{display:block}
.wd .e{display:block;position:absolute;left:0;right:0;top:calc(100% - .34em);transform:scaleY(-1);opacity:.42;-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,.85),rgba(0,0,0,0) 62%);mask-image:linear-gradient(to bottom,rgba(0,0,0,.85),rgba(0,0,0,0) 62%)}
.ar{font-family:'@FONT@',sans-serif}
.glow{position:absolute;left:-200px;top:300px;width:1480px;height:1300px;border-radius:50%;background:radial-gradient(closest-side,rgba(25,182,255,.28),rgba(25,182,255,0));pointer-events:none}
.glow.big{top:200px;background:radial-gradient(closest-side,rgba(45,235,208,.28),rgba(25,182,255,0))}
#flash{position:absolute;left:0;top:0;width:@W@px;height:@H@px;background:#fff;opacity:0;pointer-events:none;z-index:50}
"""


class Video:
    def __init__(self, project: Path | str, duration: float, *, w: int = 1080, h: int = 1920, grid: Grid | None = None, colors: dict | None = None,
                 font: str = "Alexandria", lang: str = "ar", direction: str = "rtl", title: str = "", legacy_layout: bool = False):
        self.project = Path(project)
        self.w, self.h, self.duration = w, h, float(duration)
        self.grid = grid or Grid()
        self.colors = {**DEFAULT_COLORS, **(colors or {})}
        self.font, self.lang, self.dir, self.title = font, lang, direction, title or self.project.name
        self.legacy = legacy_layout                      # reproduce the layout of the first shipped Veyrox video (before the QA fixes)
        self.scenes: list[dict] = []
        self.bg_extra: list[tuple[float, str]] = []
        self._css: dict[str, str] = {}
        self._js: list[str] = []
        self._fonts: dict[str, str | None] = {font: "400;600;700;800;900"}
        self.events: list[dict] = []
        self._wcache_path = HFKIT / "text_widths.json"
        self._wcache = json.loads(self._wcache_path.read_text()) if self._wcache_path.exists() else {}

    # ----------------------------------------------------------------- colours and fonts
    def color(self, c: str) -> str:
        return self.colors.get(c, c)

    def need_font(self, family: str, weights: str | None = None) -> None:
        self._fonts.setdefault(family, weights)

    # ----------------------------------------------------------------- text
    def width100(self, text: str, font: str | None = None, weight: str = "800") -> float:
        font = font or self.font
        key = f"{font}|{weight}|{text}"
        if key not in self._wcache:
            r = subprocess.run(["node", str(HFKIT / "measure_text.mjs"), json.dumps([text], ensure_ascii=False), font, weight], capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError(f"could not measure '{text}' in {font}: {(r.stderr or r.stdout)[-300:]}")
            self._wcache[key] = json.loads(r.stdout.strip().splitlines()[-1])[text]
            self._wcache_path.write_text(json.dumps(self._wcache, ensure_ascii=False, indent=0))
        return self._wcache[key]

    def fit(self, text: str, size: int, maxw: int | None = None, font: str | None = None, weight: str = "800") -> int:
        """The largest font size up to `size` at which the text fits `maxw` pixels (real browser measurement)."""
        maxw = maxw or int(self.w * 0.852)
        return min(size, int(maxw / self.width100(text, font, weight) * 100))

    def wd(self, id_: str, text: str, size: int, color: str, echo: bool = True, extra: str = "", maxw: int | None = None, font: str | None = None, weight: str = "800") -> str:
        """A word or phrase fitted to the frame, with the faded mirrored echo underneath when asked."""
        font = font or self.font
        if font != self.font:
            self.need_font(font, None)
        size = self.fit(text, size, maxw, font, weight)
        if font != self.font:
            extra += f"font-family:'{font}',serif;font-weight:{weight};"
        e = f'<span class="e" aria-hidden="true" data-layout-ignore>{text}</span>' if echo else ""
        return f'<div class="wd" id="{id_}" style="font-size:{size}px;color:{self.color(color)};{extra}"><span class="m">{text}</span>{e}</div>'

    # ----------------------------------------------------------------- registration
    def scene(self, sid: str, start: float, end: float, bg: str, html: str) -> None:
        self.scenes.append({"id": sid, "start": round(start, 3), "end": round(end, 3), "bg": self.color(bg), "html": html})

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
        for k, val in {"W": self.w, "H": self.h, "FONT": self.font, "DIR": self.dir, **{n.upper(): c for n, c in self.colors.items()}}.items():
            css = css.replace(f"@{k}@", str(val))
        scenes_html = "\n".join(
            f'<div class="clip sc" id="sc_{s["id"]}" data-start="{s["start"]}" data-duration="{round(s["end"] - s["start"], 3)}" data-track-index="1">{s["html"]}</div>' for s in self.scenes)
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
<div id="bg"></div>
<div id="cam">
{scenes_html}
</div>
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
