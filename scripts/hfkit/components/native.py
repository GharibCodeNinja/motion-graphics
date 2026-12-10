"""Treatment-native components: scenes that take their whole look (type, motion, shape, depth, layout) from the video's treatment.

The same storyboard built with two treatments gives two videos that differ in structure of motion, shape language, surfaces, layout and typography,
not only in colour. Use them for everything that is not one of the older, fixed-look scenes (hook_stack, flip_phrase, ...)."""
from __future__ import annotations

import re

from ..core import component
from ._util import contrast, luminance, readable, rgba

ALL = ("9:16", "1:1", "16:9")
ENTER_SOUND = {"slam": "hit_m", "pop": "pop", "blur": "whoosh_s", "slide": "whoosh_s", "mask": "brush", "scatter": "paper", "stepped": "click", "rise": "card_in"}


def _gap(v, n: int, at: float, end: float, base: float = 0.5) -> float:
    return max(0.16, min(base * (v.t["motion"]["speed"] if v.t else 1.0), (end - at - 0.7) / max(n, 1), 0.9))


def _times(v, n: int, at: float, end: float, given=None, first: float | None = None) -> list[float]:
    if given:
        return [float(x) for x in given]
    first = (0.0 if at < 0.02 else 0.06) if first is None else first      # the opening beat starts on frame 0, so the thumbnail shows something
    g = _gap(v, n, at, end)
    return [round(at + first + i * g, 3) for i in range(n)]


def _scene(v, uid, at, end, bg, body: str) -> None:
    v.css("native", ".in{position:absolute;left:0;top:0;width:@W@px;height:@H@px}.tl{position:absolute}.mt{position:absolute;pointer-events:none}.card{position:absolute;overflow:hidden}")
    v.depth_css()
    v.scene(uid, at, end, bg, f'{v.depth_layers(uid, bg)}<div class="in" id="in_{uid}">{body}</div>{v.hud(uid, bg, at, end)}')


def _finish(v, uid, at, end, idle: bool = True) -> str:
    """The idle camera (drift or push-in, unless the component moves the camera itself) and the treatment's exit."""
    return (v.drift(uid, at, end) if idle else "") + v.leave(f"#in_{uid}", end - v.sp(0.3))


def _fg(v, bg: str) -> str:
    return readable(v, bg, "ink" if luminance(v.color(bg)) > 0.5 else "white", "white", "ink", minimum=4.5)


def _pop(v, bg: str) -> str:
    """The accent colour that reads on this background."""
    t = v.t
    textured = bool(t and (t["texture"]["grain"] > 0.05 or t["depth"] in ("grain", "paper")))      # grain lightens the real background: ask for a bigger margin
    return readable(v, bg, "accent", "accent2", "ink", "white", minimum=3.8 if textured else 3.2)


def _vy(lay: str, y0: int, y1: int, total: int) -> int:
    """Top of a block of height `total` inside the safe band: 'top' and 'bottom' layouts anchor it (leaving open space for footage or a figure), the others centre it."""
    if lay == "top":
        return y0
    if lay == "bottom":
        return max(y0, y1 - total)
    return y0 + max(0, (y1 - y0 - total) // 2)


def _start_x(v, w: int, x0: int, x1: int) -> int:
    """Left edge of a block of width w sitting at the reading-start side (right for RTL)."""
    return x1 - w if v.dir == "rtl" else x0


def motif(v, uid: str, kind: str, x: int, y: int, w: int, size: int, color: str, t0: float) -> tuple[str, str]:
    """Decoration for a key word at (x, y) with width w and font size `size`: returns (html, js)."""
    c = v.color(color)
    n, e, dur = v.uid("m"), v.ease(), v.sp(0.42)
    rtl = v.dir == "rtl"
    origin = "right" if rtl else "left"
    thick = max(8, int(size * 0.07))
    if kind == "underline":
        html = f'<div class="mt" id="{n}" style="left:{x}px;top:{y + int(size * 1.1)}px;width:{w}px;height:{thick}px;background:{c};transform-origin:{origin} center"></div>'
        return html, f"tl.fromTo('#{n}',{{scaleX:0}},{{scaleX:1,duration:{dur},ease:{e}}},{round(t0, 3)});\n"
    if kind == "bar":
        html = f'<div class="mt" id="{n}" style="left:{x - 14}px;top:{y + int(size * 0.2)}px;width:{w + 28}px;height:{int(size * 0.92)}px;background:{c};transform-origin:{origin} center;z-index:0"></div>'
        return html, f"tl.fromTo('#{n}',{{scaleX:0}},{{scaleX:1,duration:{dur},ease:{e}}},{round(t0 - 0.05, 3)});\n"
    if kind == "bracket":
        s = max(10, int(size * 0.07))
        arm = int(size * 0.34)
        html = (f'<div class="mt" id="{n}" style="left:{x - 20}px;top:{y + int(size * 0.12)}px;width:{w + 40}px;height:{int(size * 1.02)}px">'
                f'<i style="position:absolute;left:0;top:0;width:{arm}px;height:{arm}px;border-left:{s}px solid {c};border-top:{s}px solid {c}"></i>'
                f'<i style="position:absolute;right:0;bottom:0;width:{arm}px;height:{arm}px;border-right:{s}px solid {c};border-bottom:{s}px solid {c}"></i></div>')
        return html, f"tl.fromTo('#{n}',{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:{dur},ease:{e}}},{round(t0, 3)});\n"
    if kind == "circle":
        pad = int(size * 0.28)
        ww, hh = w + 2 * pad, int(size * 1.1) + pad
        html = (f'<svg class="mt" id="{n}" style="left:{x - pad}px;top:{y + int(size * 0.02) - pad // 3}px" width="{ww}" height="{hh}" viewBox="0 0 {ww} {hh}" fill="none">'
                f'<ellipse cx="{ww / 2}" cy="{hh / 2}" rx="{ww / 2 - 8}" ry="{hh / 2 - 8}" stroke="{c}" stroke-width="{max(6, int(size * 0.05))}" stroke-linecap="round" '
                f'stroke-dasharray="3000" stroke-dashoffset="3000" transform="rotate(-4 {ww / 2} {hh / 2})"/></svg>')
        return html, f"tl.to('#{n} ellipse',{{strokeDashoffset:0,duration:{v.sp(0.6)},ease:{e}}},{round(t0, 3)});\n"
    if kind == "dots":
        r = max(7, int(size * 0.045))
        k = 5
        gap = (w - 2 * r) / (k - 1)
        dots = "".join(f'<i style="position:absolute;left:{int(i * gap)}px;top:0;width:{2 * r}px;height:{2 * r}px;border-radius:50%;background:{c}"></i>' for i in range(k))
        html = f'<div class="mt" id="{n}" style="left:{x}px;top:{y + int(size * 1.14)}px;width:{w}px;height:{2 * r}px">{dots}</div>'
        return html, f"tl.fromTo('#{n} i',{{scale:0}},{{scale:1,duration:{v.sp(0.3)},ease:'back.out(3)',stagger:0.06}},{round(t0, 3)});\n"
    if kind == "brush":
        h = int(size * 0.3)
        pts = [(0, h * 0.55), (w * 0.12, h * 0.25), (w * 0.4, h * 0.42), (w * 0.7, h * 0.18), (w, h * 0.4), (w * 0.97, h * 0.82), (w * 0.62, h * 0.7), (w * 0.3, h * 0.92), (w * 0.05, h * 0.8)]
        poly = " ".join(f"{a:.0f},{b:.0f}" for a, b in pts)
        html = (f'<svg class="mt" id="{n}" style="left:{x}px;top:{y + int(size * 0.98)}px" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                f'<polygon points="{poly}" fill="{c}"/></svg>')
        return html, f"tl.fromTo('#{n}',{{clipPath:'inset(0 {'0 0 100%' if rtl else '100% 0 0'})'}},{{clipPath:'inset(0 0 0 0)',duration:{dur},ease:{e}}},{round(t0, 3)});\n"
    return "", ""


def _rings(v, uid: str, at: float, end: float, phrase: str, *, zoom=(0.55, 1.7), count: int = 4, ease: str = "power2.inOut") -> str:
    """The reference's signature (library: neon text-ring loop): concentric rings of the phrase, repeated round circular paths, each ring turning the other way, and the
    whole layer zooming so the camera seems to fly through them. SVG text (seek-safe, ignored by the frame QA: it is decoration behind the words). Returns the HTML for
    the scene and registers the motion. zoom = the layer's scale at `at` and at `end`."""
    import math
    cx, cy = v.w / 2, v.h / 2
    acc, acc2 = v.color("accent"), v.color("accent2")
    ids = []
    body = ""
    for i in range(count):
        r = 330 + i * 230
        fsz = int(r * 0.17)
        circ = 2 * math.pi * r
        unit = phrase.upper() + "  |  "
        k = max(2, round(circ / (v.text_w(unit, fsz) or 1)))
        txt = (unit * k).strip()
        rid = f"{uid}_ring{i}"
        ids.append(rid)
        col = acc if i % 2 == 0 else acc2
        body += (f'<g id="{rid}"><path id="{rid}_p" d="M {cx - r} {cy} a {r} {r} 0 1 1 {2 * r} 0 a {r} {r} 0 1 1 {-2 * r} 0" fill="none"/>'
                 f'<text font-family="{v.font}" font-weight="600" font-size="{fsz}" letter-spacing="{fsz * 0.12:.1f}" fill="none" stroke="{col}" stroke-width="2.4" '
                 f'opacity="{0.55 - i * 0.07:.2f}"><textPath href="#{rid}_p" textLength="{circ - 8:.0f}" lengthAdjust="spacing">{txt}</textPath></text></g>')
    html = (f'<div id="{uid}_rings" class="mt" data-qa-ignore data-layout-ignore style="left:0;top:0;width:{v.w}px;height:{v.h}px;opacity:.9">'
            f'<svg width="{v.w}" height="{v.h}" viewBox="0 0 {v.w} {v.h}" style="overflow:visible">{body}</svg></div>')
    d = round(end - at, 3)
    js = f"tl.set('#{uid}_rings',{{transformOrigin:'50% 50%'}},0);\n"
    js += f"tl.fromTo('#{uid}_rings',{{scale:{zoom[0]}}},{{scale:{zoom[1]},duration:{d},ease:'{ease}'}},{round(at, 3)});\n"
    for i, rid in enumerate(ids):
        sgn = 1 if i % 2 == 0 else -1
        js += f"tl.fromTo('#{rid}',{{rotation:{-sgn * 18},svgOrigin:'{cx} {cy}'}},{{rotation:{sgn * 18},svgOrigin:'{cx} {cy}',duration:{d},ease:'none'}},{round(at, 3)});\n"
    v.js(js)
    return html


@component("statement", formats=ALL, key=lambda at, end, p: [at + 0.35, (at + end) / 2, end - 0.3])
def statement(v, uid, at, end, bg="dark", *, lines, emph=None, sub=None, size=190, times=None, motif_kind=None, sound=None, push=None, rings=None, rings_zoom=(0.55, 1.7)):
    """A claim in big type: 1 to 4 lines, one or more emphasised (accent colour plus the treatment's motif: underline, bar, bracket, circle, dots or brush).
    Layout (centred, reading-start aligned, poster stack or diagonal), entrance, easing, typeface and depth all come from the treatment.
    lines = ["We build", "websites", "that sell"]; emph = line index or list of indices (default: the last line); sub = a small line under the text.
    push = True makes the camera push in on the emphasised line until it spans three quarters of the frame while the other lines fade (default: on when the treatment's
    camera is 'push'); it needs a scene of at least 2.2 s.
    rings = a phrase repeated round concentric circular paths behind the words, turning in alternate directions while the layer zooms from rings_zoom[0] to rings_zoom[1]
    (the camera flies through them); motif_kind='none' turns the drawn motif off for this beat."""
    t = v.t
    lay = t["layout"] if t else "center"
    x0, y0, x1, y1 = v.safe()
    maxw = x1 - x0
    em = {emph} if isinstance(emph, int) else set(emph if emph is not None else [len(lines) - 1])
    fg, pop = _fg(v, bg), _pop(v, bg)
    kind = motif_kind or (t["shape"]["motif"] if t else "none")
    sizes = []
    for i, ln in enumerate(lines):
        base = size * (1.22 if i in em else 1.0) * (t["type"]["scale"] if t else 1.0)
        if lay == "stack":
            sizes.append(v.fit(ln, int(base * 1.9), maxw))
        elif lay == "left":
            sizes.append(v.fit(ln, int(base * (0.82 if i not in em else 1.0)), maxw))
        else:
            sizes.append(v.fit(ln, int(base), maxw))
    for ln, sz_, want_ in zip(lines, sizes, [size * (1.22 if i in em else 1.0) * (t["type"]["scale"] if t else 1.0) for i in range(len(lines))]):
        if lay != "stack" and want_ >= 100 and sz_ < 0.45 * want_:
            v.note(f"text-shrunk: \"{ln}\" was fitted to {sz_}px although {int(want_)}px was asked for ({sz_ / want_:.0%}); a text that long should be split into shorter lines, or the measurement is wrong (beat {uid})")
    gap = 0.12
    heights = [int(s * 1.28) for s in sizes]
    total = sum(heights) + int(gap * size * (len(lines) - 1)) + (130 if sub else 0)
    if total > y1 - y0:                    # too tall for the safe band (short words fitted to the full width): scale every line down together
        k = (y1 - y0) / total
        sizes = [int(s * k) for s in sizes]
        size = int(size * k)
        heights = [int(s * 1.28) for s in sizes]
        total = sum(heights) + int(gap * size * (len(lines) - 1)) + (130 if sub else 0)
    y = _vy(lay, y0, y1, total)
    ts = _times(v, len(lines), at, end, times)
    html, js, boxes = "", f"// statement {uid}\n", []
    if rings:
        html += _rings(v, uid, at, end, rings, zoom=tuple(rings_zoom))
    for i, ln in enumerate(lines):
        w = v.text_w(ln, sizes[i]) + 6
        if lay in ("center", "stack", "top", "bottom"):
            x = (v.w - w) // 2
        elif lay == "left":
            x = _start_x(v, w, x0 + 36, x1)
        else:      # diagonal: each line steps further toward the reading end
            step = int((maxw - w) * (i / max(1, len(lines) - 1))) if len(lines) > 1 else 0
            x = (x1 - w - step) if v.dir == "rtl" else (x0 + step)
        colour = pop if i in em and kind != "bar" else fg          # a highlight bar sweeps in behind the word: the word switches to the bar's text colour as the bar arrives (below)
        wd = v.wd(f"{uid}_l{i}", ln, sizes[i], colour, echo=bool(t and t["type"]["echo"]) and i in em, extra="z-index:1;")
        html += f'<div class="tl" style="left:{x}px;top:{y}px;width:{w}px;height:{heights[i]}px">{wd}</div>'
        boxes.append((x, y, w, sizes[i]))
        y += heights[i] + int(gap * size)
    if lay == "left" and t:       # a short accent rule at the reading-start edge
        rx = x1 + 14 if v.dir == "rtl" else x0 - 4
        html += f'<div class="tl" id="{uid}_rule" style="left:{rx}px;top:{boxes[0][1]}px;width:12px;height:{total - (130 if sub else 0)}px;background:{v.color(pop)}"></div>'
        js += f"tl.fromTo('#{uid}_rule',{{scaleY:0}},{{scaleY:1,duration:{v.sp(0.5)},ease:{v.ease()}}},{ts[0]});\n"
    for i, ln in enumerate(lines):
        js += v.enter(f"#{uid}_l{i}", ts[i], idx=i)
        if i in em and kind != "none":
            m_html, m_js = motif(v, uid, kind, *boxes[i][:3], boxes[i][3], pop, ts[i] + v.sp(0.3))
            html = m_html + html if kind == "bar" else html + m_html      # a highlight bar sits behind the text
            js += m_js
            if kind == "bar":
                js += f"tl.set('#{uid}_l{i}',{{color:'{v.color(readable(v, 'accent', 'ink', 'white', minimum=4.0))}'}},{round(ts[i] + v.sp(0.3) - 0.05 + v.sp(0.42) * 0.5, 3)});\n"
        heavy = i in em
        snd = sound or (("hit_l" if heavy else "hit_s") if (t and t["motion"]["enter"] == "slam") else ENTER_SOUND[t["motion"]["enter"] if t else "rise"])
        v.ev(ts[i], "slam" if (t and t["motion"]["enter"] == "slam") else "pop", 3 if heavy else 2, label=ln, sound=snd)
        if heavy:
            js += v.cam(ts[i], 14, i)
    ek = max(em)
    v.focus = (boxes[ek][0] + boxes[ek][2] // 2, boxes[ek][1] + int(boxes[ek][3] * 0.64))
    do_push = (push if push is not None else bool(t and t["motion"]["camera"] == "push")) and end - ts[-1] >= 1.6 and len(lines) + (1 if sub else 0) > 1
    if sub:
        sy = y + 10
        sw = v.fit(sub, 56, maxw)
        sx = (v.w - v.text_w(sub, sw)) // 2 if lay in ("center", "stack", "top", "bottom") else _start_x(v, v.text_w(sub, sw) + 6, x0 + 36, x1)
        html += f'<div class="tl" style="left:{sx}px;top:{sy}px;width:{v.text_w(sub, sw) + 6}px">{v.wd(f"{uid}_sub", sub, sw, fg, False, extra="opacity:.78;")}</div>'
        js += v.enter(f"#{uid}_sub", ts[-1] + 0.3, "blur")
    if do_push:
        t_fade = round(ts[-1] + 0.85, 3)
        others = [f"#{uid}_l{i}" for i in range(len(lines)) if i != ek] + ([f"#{uid}_sub"] if sub else []) + ([f"#{uid}_rule"] if lay == "left" else [])
        js += f"tl.to('{','.join(others)}',{{opacity:0,duration:{v.sp(0.25)},ease:'power1.out'}},{t_fade});\n"
        s_push = max(1.15, min(2.6, 0.75 * v.w / boxes[ek][2]))
        js += v.camera(uid, at, [{"t": round(t_fade + 0.28, 3), "scale": round(s_push, 3), "focus": v.focus, "dur": 1.0}])
        v.ev(t_fade + 0.28, "transition", 1, label=None, sound="whoosh_s")
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end, idle=not do_push))


@component("list_reveal", formats=ALL, key=lambda at, end, p: [at + 0.5, (at + end) / 2, end - 0.3])
def list_reveal(v, uid, at, end, bg="dark", *, items, title=None, times=None, numbered=True, icons=None):
    """A list of 2 to 5 points revealed one by one, each on a card whose surface (flat, floating, glass, paper, neon), corner shape and marker come from the
    treatment. title = optional heading above the list; icons = one Lucide icon name per item ("clock", "shield-check", ...: see hfkit/icons/fetch_icons.py) shown
    in the marker instead of the number."""
    t = v.t
    lay = t["layout"] if t else "center"
    x0, y0, x1, y1 = v.safe()
    n = len(items)
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    on_card = sf["ink"]
    pad_t = 150 if title else 0
    ch = min(int((y1 - y0 - pad_t) / n) - 28, 230 if v.h > v.w else 170)
    ch = max(ch, 110)
    cw = int((x1 - x0) * (0.84 if lay == "left" else 1.0))
    cw = min(cw, x1 - x0)
    span = n * ch + (n - 1) * 28 + pad_t
    y = y0 + max(0, (y1 - y0 - span) // 2)
    ts = _times(v, n + (1 if title else 0), at, end, times)
    html, js = "", f"// list {uid}\n"
    k = 0
    if title:
        tw = v.fit(title, 90, x1 - x0)
        tx = (v.w - v.text_w(title, tw)) // 2 if lay in ("center", "stack", "top", "bottom") else _start_x(v, v.text_w(title, tw) + 6, x0 + 36, x1)
        html += f'<div class="tl" style="left:{tx}px;top:{y}px;width:{v.text_w(title, tw) + 6}px">{v.wd(f"{uid}_t", title, tw, pop, False)}</div>'
        js += v.enter(f"#{uid}_t", ts[0], "blur")
        y += pad_t
        k = 1
    shape = t["shape"]["language"] if t else "round"
    mk_r = {"sharp": "4px", "round": "50%", "pill": "999px", "organic": "42% 58% 46% 54%"}[shape]
    mk = ch - 56
    mk_fg = readable(v, "accent", "ink", "white", minimum=4.0)
    for i, it in enumerate(items):
        step = int((x1 - x0 - cw) * (i / max(1, n - 1))) if lay == "diagonal" else 0
        cx = (v.w - cw) // 2 if lay in ("center", "stack", "top", "bottom") else _start_x(v, cw, x0, x1)
        if lay == "diagonal":
            cx = (x1 - cw - step) if v.dir == "rtl" else (x0 + step)
        gap_ = 0 if lay == "stack" else 28
        marker = f'<div style="flex:none;width:{mk}px;height:{mk}px;border-radius:{mk_r};background:{v.color("accent")};color:{v.color(mk_fg)};display:flex;align-items:center;justify-content:center;font-size:{int(mk * 0.5)}px;font-weight:{v.weight}">{v.icon(icons[i], int(mk * 0.56), mk_fg, 2.2) if icons else (i + 1 if numbered else "•")}</div>'
        tsz = v.fit(it, 84, cw - mk - 120)
        text = v.wd(f"{uid}_i{i}", it, tsz, "ink" if on_card == v.color("ink") else "white", False, extra=f"color:{on_card};")
        html += (f'<div class="card" id="{uid}_c{i}" style="left:{cx}px;top:{y}px;width:{cw}px;height:{ch}px;border-radius:{sf["radius"] if lay != "stack" else "0px"};background:{sf["bg"]};'
                 f'border:{sf["border"]};box-shadow:{sf["shadow"]};display:flex;align-items:center;gap:28px;padding:0 28px">{marker}<div style="flex:1;display:flex;justify-content:center">{text}</div></div>')
        js += v.enter(f"#{uid}_c{i}", ts[k + i], idx=i)
        v.ev(ts[k + i], "pop", 2, label=it, sound=ENTER_SOUND[t["motion"]["enter"] if t else "rise"], note=i)
        y += ch + gap_
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))


@component("stat_reveal", formats=ALL, key=lambda at, end, p: [at + 0.3, at + (end - at) * 0.55, end - 0.3])
def stat_reveal(v, uid, at, end, bg="dark", *, value, label, sub=None, count=True, at_count=None):
    """One big number that counts up (when it has ASCII digits), a label under it and an optional note. value = "240%", "3x", "12K+", "+40".
    The rule under the number is drawn in the treatment's motif."""
    t = v.t
    x0, y0, x1, y1 = v.safe()
    fg, pop = _fg(v, bg), _pop(v, bg)
    m = re.match(r"^(\D*?)(\d[\d,.]*)(\D*)$", value)
    dg0 = v.digits() if m else None
    big = v.fit(value, 360, x1 - x0, font=dg0[0] if dg0 else None, weight=dg0[1] if dg0 else None)
    lsz = v.fit(label, 84, x1 - x0)
    total = int(big * 1.28) + int(lsz * 1.28) + (110 if sub else 0) + 60
    lay = t["layout"] if t else "center"
    y = _vy(lay, y0, y1, total)
    vw = (int(v.width100(value, dg0[0], dg0[1]) * big / 100) if dg0 else v.text_w(value, big)) + 6
    lw = v.text_w(label, lsz) + 6
    vx = (v.w - vw) // 2 if lay in ("center", "stack", "diagonal", "top", "bottom") else _start_x(v, vw, x0 + 36, x1)
    lx = (v.w - lw) // 2 if lay in ("center", "stack", "diagonal", "top", "bottom") else _start_x(v, lw, x0 + 36, x1)
    start_text = (m.group(1) + "0" + m.group(3)) if (m and count) else value
    dg = v.digits() if m else None
    html = (f'<div class="tl" style="left:{vx}px;top:{y}px;width:{vw}px;height:{int(big * 1.28)}px">'
            f'{v.wd(f"{uid}_v", start_text, big, pop, bool(t and t["type"]["echo"]), extra="font-variant-numeric:lining-nums;", font=dg[0] if dg else None, weight=dg[1] if dg else None)}</div>')
    ly = y + int(big * 1.28) + 40
    html += f'<div class="tl" style="left:{lx}px;top:{ly}px;width:{lw}px">{v.wd(f"{uid}_lb", label, lsz, fg, False)}</div>'
    kind = (t["shape"]["motif"] if t else "underline")
    mh, mjs = motif(v, uid, kind if kind != "none" else "underline", vx, y, vw, big, pop, at + v.sp(0.7))
    html += mh
    js = f"// stat {uid}\n" + v.enter(f"#{uid}_v", at + 0.06, idx=0) + v.enter(f"#{uid}_lb", at + 0.06 + v.sp(0.45), "blur")
    if m and count:
        num = float(m.group(2).replace(",", ""))
        dec = len(m.group(2).split(".")[1]) if "." in m.group(2) else 0
        t0 = at + 0.1 if at_count is None else at_count
        dur = v.sp(1.0)
        js += (f"{{const o={{n:0}};tl.to(o,{{n:{num},duration:{dur},ease:'power3.out',onUpdate:()=>{{$('{uid}_v').firstChild.textContent={json_str(m.group(1))}+"
               f"(o.n).toFixed({dec}).replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,',')+{json_str(m.group(3))};}}}},{round(t0, 3)});}}\n")
        for i in range(5):
            v.ev(t0 + i * dur / 5, "click", 1, sound="click")
        html = html.replace(f'id="{uid}_v"', f'id="{uid}_v" data-qa-ignore', 1)       # the digits change every frame: the frame QA reads the final value from the fitted size
    v.focus = (vx + vw // 2, y + int(big * 0.64))
    v.ev(at + 0.06, "slam", 3, sound="hit_l" if (t and t["motion"]["enter"] == "slam") else "chime_big")
    if sub:
        sw = v.fit(sub, 52, x1 - x0)
        sx = (v.w - v.text_w(sub, sw)) // 2 if lay in ("center", "stack", "diagonal", "top", "bottom") else _start_x(v, v.text_w(sub, sw) + 6, x0 + 36, x1)
        html += f'<div class="tl" style="left:{sx}px;top:{ly + int(lsz * 1.28) + 24}px;width:{v.text_w(sub, sw) + 6}px">{v.wd(f"{uid}_sub", sub, sw, fg, False, extra="opacity:.75;")}</div>'
        js += v.enter(f"#{uid}_sub", at + 0.06 + v.sp(1.0), "blur")
    _scene(v, uid, at, end, bg, html)
    v.js(js + mjs + v.cam(at + 0.06, 16, 0) + _finish(v, uid, at, end))


def json_str(s: str) -> str:
    import json
    return json.dumps(s, ensure_ascii=False)


@component("ui_card", formats=ALL, key=lambda at, end, p: [at + 0.5, (at + end) / 2, end - 0.3])
def ui_card(v, uid, at, end, bg="dark", *, title, rows, active=1, caption=None, active_at=None):
    """A mock app window: a title bar, rows (text) with one that gets highlighted and ticked, and an optional caption under it. The window's chrome (traffic dots,
    glass, paper outline, neon edge...) comes from the treatment's depth and shape. A row is a text or {"text": "...", "icon": "clock"} (a Lucide icon name,
    shown in place of the tick circle)."""
    t = v.t
    x0, y0, x1, y1 = v.safe()
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    pop_fg = readable(v, "accent", "ink", "white", minimum=4.0)
    cw = int((x1 - x0) * 0.96) if v.h > v.w else int((x1 - x0) * 0.6)
    rh = 120
    ch = 130 + len(rows) * (rh + 16) + 20
    cx, cy = (v.w - cw) // 2, y0 + max(0, (y1 - y0 - ch - (150 if caption else 0)) // 2)
    shape = t["shape"]["language"] if t else "round"
    ink_css = f"color:{sf['ink']};"
    dots = "".join(f'<i style="width:22px;height:22px;border-radius:{"3px" if shape == "sharp" else "50%"};background:{c}"></i>' for c in (v.color("accent"), v.color("accent2"), rgba(sf["ink"], .35)))
    rowhtml = ""
    items = [(r["text"], r.get("icon")) if isinstance(r, dict) else (r, None) for r in rows]
    for i, (r, ic) in enumerate(items):
        rsz = v.fit(r, 58, cw - 220)
        lead = (f'<div id="{uid}_ic{i}" style="position:relative;flex:none;width:48px;height:48px;color:{sf["ink"]}">{v.icon(ic, 48, "currentColor", 2.2)}</div>' if ic else
                f'<div style="position:relative;flex:none;width:44px;height:44px;border-radius:{"6px" if shape == "sharp" else "50%"};border:4px solid {rgba(sf["ink"], .45)}"><b id="{uid}_k{i}" style="position:absolute;inset:0;border-radius:inherit;background:{v.color("accent2")};opacity:0"></b></div>')
        rowhtml += (f'<div id="{uid}_r{i}" style="position:relative;height:{rh}px;margin-bottom:16px;border-radius:calc({sf["radius"]} * .55);border:{max(2, int(t["shape"]["stroke"]) if t else 3)}px solid {rgba(sf["ink"], .22)};'
                    f'display:flex;align-items:center;gap:22px;padding:0 24px;overflow:hidden">'
                    f'<div id="{uid}_h{i}" style="position:absolute;inset:0;background:{v.color("accent")};transform-origin:{"right" if v.dir == "rtl" else "left"} center"></div>'
                    f'{lead}<div style="position:relative;flex:1;display:flex;justify-content:center">{v.wd(f"{uid}_rt{i}", r, rsz, "ink", False, extra=ink_css)}</div></div>')
    tsz = v.fit(title, 54, cw - 240)
    html = (f'<div class="card" id="{uid}_card" style="left:{cx}px;top:{cy}px;width:{cw}px;height:{ch}px;border-radius:{sf["radius"]};background:{sf["bg"]};border:{sf["border"]};box-shadow:{sf["shadow"]};padding:26px 28px">'
            f'<div style="display:flex;align-items:center;gap:14px;height:78px;margin-bottom:26px">{dots}<div style="flex:1;display:flex;justify-content:center">{v.wd(f"{uid}_ti", title, tsz, "ink", False, extra=ink_css + "opacity:.8;")}</div></div>{rowhtml}</div>')
    ts = active_at if active_at is not None else round(at + 0.4 + len(rows) * 0.18 + 0.3, 3)
    js = f"// ui {uid}\n" + v.enter(f"#{uid}_card", at + 0.05, idx=0)
    for i in range(len(rows)):
        t_row = at + 0.25 + i * 0.16 * (v.t["motion"]["speed"] if v.t else 1)
        js += v.enter(f"#{uid}_r{i}", t_row, "rise", idx=i)
        v.ev(t_row, "pop", 1, label=items[i][0], sound="click")      # the cue follows the row's own (speed-scaled) entrance
    a = max(0, min(active, len(rows) - 1))
    js += "".join(f"tl.set('#{uid}_h{i}',{{scaleX:0}},0);\n" for i in range(len(rows)))        # the start state is set by GSAP, not by a CSS transform (HyperFrames rejects that)
    js += (f"tl.to('#{uid}_h{a}',{{scaleX:1,duration:{v.sp(0.35)},ease:{v.ease()}}},{ts});\n"
           f"tl.set('#{uid}_rt{a} .m',{{color:'{v.color(pop_fg)}'}},{ts + 0.1});\n")
    if items[a][1]:
        js += f"tl.set('#{uid}_ic{a}',{{color:'{v.color(pop_fg)}'}},{ts + 0.1});\n"
    else:
        js += f"tl.fromTo('#{uid}_k{a}',{{scale:0,opacity:1}},{{scale:1,opacity:1,duration:{v.sp(0.3)},ease:'back.out(3)'}},{round(ts + 0.3, 3)});\n"
    v.ev(ts, "pop", 2, label="row selected", sound="ping")
    v.ev(ts + 0.3, "notify", 2, label="done", sound="chime")
    if caption:
        csz = v.fit(caption, 66, x1 - x0)
        cwid = v.text_w(caption, csz) + 6
        html += f'<div class="tl" style="left:{(v.w - cwid) // 2}px;top:{cy + ch + 56}px;width:{cwid}px">{v.wd(f"{uid}_cap", caption, csz, fg, False)}</div>'
        js += v.enter(f"#{uid}_cap", ts + 0.3, "blur")
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))


@component("compare_split", formats=ALL, key=lambda at, end, p: [at + 0.4, at + (end - at) * 0.6, end - 0.3])
def compare_split(v, uid, at, end, bg="dark", *, before, after, before_label="Before", after_label="After"):
    """Two panels, a struck-through 'before' and a lit 'after'. In 9:16 they are stacked, in 16:9 side by side. before / after are short phrases."""
    t = v.t
    x0, y0, x1, y1 = v.safe()
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    pop_fg = readable(v, "accent", "ink", "white", minimum=4.0)
    vertical = v.h > v.w
    pw = (x1 - x0) if vertical else (x1 - x0 - 40) // 2
    ph = ((y1 - y0 - 56) // 2) if vertical else (y1 - y0)
    ph = min(ph, 520)
    pos = [(x0, y0 + (y1 - y0 - 2 * ph - 56) // 2), (x0, y0 + (y1 - y0 - 2 * ph - 56) // 2 + ph + 56)] if vertical else [(x0, y0), (x0 + pw + 40, y0)]
    if v.dir == "rtl" and not vertical:
        pos.reverse()
    html, js = "", f"// compare {uid}\n"
    for i, (txt, lab) in enumerate(((before, before_label), (after, after_label))):
        px, py = pos[i]
        on = i == 1
        sz = v.fit(txt, 120, pw - 80)
        tw = v.text_w(txt, sz) + 6
        bgc = v.color("accent") if on else sf["bg"]
        ink = v.color(pop_fg) if on else sf["ink"]
        chip_w = v.text_w(lab, 44) + 56
        html += (f'<div class="card" id="{uid}_p{i}" style="left:{px}px;top:{py}px;width:{pw}px;height:{ph}px;border-radius:{sf["radius"]};background:{bgc};border:{sf["border"] if not on else "0 solid transparent"};'
                 f'box-shadow:{sf["shadow"] if on else "none"};{"opacity:.9;" if not on else ""}">'
                 f'<div style="position:absolute;top:26px;{"right" if v.dir == "rtl" else "left"}:30px;width:{chip_w}px;height:62px;border-radius:{"6px" if (t and t["shape"]["language"] == "sharp") else "999px"};background:{rgba(ink, .16)};display:flex;align-items:center;justify-content:center">'
                 f'{v.wd(f"{uid}_lab{i}", lab, 40, "ink", False, extra=f"color:{ink};")}</div>'
                 f'<div style="position:absolute;left:{(pw - tw) // 2}px;top:{(ph - int(sz * 1.28)) // 2 + 30}px;width:{tw}px">{v.wd(f"{uid}_tx{i}", txt, sz, "ink", False, extra=f"color:{ink};")}')
        if not on:
            html += f'<div id="{uid}_strike" style="position:absolute;left:0;right:0;top:{int(sz * 0.62)}px;height:{max(8, int(sz * 0.07))}px;background:{v.color("accent2")};transform-origin:{"right" if v.dir == "rtl" else "left"} center"></div>'
        html += '</div></div>'
    ta, tb = round(at + 0.1, 3), round(at + 0.1 + max(0.9, (end - at) * 0.35), 3)
    js += f"tl.set('#{uid}_strike',{{scaleX:0}},0);\n" + v.enter(f"#{uid}_p0", ta, idx=0)
    js += f"tl.to('#{uid}_strike',{{scaleX:1,duration:{v.sp(0.32)},ease:'power3.out'}},{round(tb - 0.4, 3)});\n"
    js += v.enter(f"#{uid}_p1", tb, "slam" if (t and t["motion"]["enter"] == "slam") else None, idx=1) + v.cam(tb, 14, 1)
    v.ev(ta, "pop", 2, label=before, sound=ENTER_SOUND[t["motion"]["enter"] if t else "rise"])
    v.ev(tb - 0.4, "click", 2, label="strike", sound="scribble")
    v.ev(tb, "slam", 3, label=after, sound="chime_big" if not (t and t["motion"]["enter"] == "slam") else "hit_l")
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))


@component("quote_card", formats=ALL, key=lambda at, end, p: [at + 0.4, (at + end) / 2, end - 0.3])
def quote_card(v, uid, at, end, bg="dark", *, lines, who, role=None):
    """A quote (1 to 4 short lines) with a large quotation mark and the speaker underneath. Use it for testimonials, a founder's line or a proverb."""
    t = v.t
    x0, y0, x1, y1 = v.safe()
    fg, pop = _fg(v, bg), _pop(v, bg)
    lay = t["layout"] if t else "center"
    sizes = [v.fit(ln, 120, x1 - x0) for ln in lines]
    qsz, qh = 260, 130
    total = qh + 10 + sum(int(s * 1.28) for s in sizes) + 160
    y = _vy(lay, y0, y1, total)
    centred = lay in ("center", "stack", "diagonal", "top", "bottom")
    html, js = "", f"// quote {uid}\n"
    qx = (v.w - 160) // 2 if centred else _start_x(v, 160, x0 + 36, x1)
    html += f'<div class="tl" id="{uid}_q" style="left:{qx}px;top:{y}px;width:160px;height:{qh}px;overflow:hidden"><svg width="160" height="{qh}" viewBox="0 0 160 {qh}"><text x="0" y="{int(qsz * 0.78)}" font-size="{qsz}" fill="{v.color(pop)}" font-family="Georgia,serif" font-weight="700">&#8220;</text></svg></div>'
    js += v.enter(f"#{uid}_q", at + 0.05, "pop")
    y += qh + 10
    ts = _times(v, len(lines) + 1, at + 0.2, end)
    for i, ln in enumerate(lines):
        w = v.text_w(ln, sizes[i]) + 6
        x = (v.w - w) // 2 if centred else _start_x(v, w, x0 + 36, x1)
        html += f'<div class="tl" style="left:{x}px;top:{y}px;width:{w}px">{v.wd(f"{uid}_l{i}", ln, sizes[i], fg, False)}</div>'
        js += v.enter(f"#{uid}_l{i}", ts[i], idx=i)
        v.ev(ts[i], "pop", 1, label=ln, sound=ENTER_SOUND[t["motion"]["enter"] if t else "rise"], note=i)
        y += int(sizes[i] * 1.28)
    y += 50
    wsz = v.fit(who, 64, x1 - x0)
    ww = v.text_w(who, wsz) + 6
    wx = (v.w - ww) // 2 if centred else _start_x(v, ww, x0 + 36, x1)
    html += f'<div class="tl" style="left:{wx}px;top:{y}px;width:{ww}px">{v.wd(f"{uid}_who", who, wsz, pop, False)}</div>'
    js += v.enter(f"#{uid}_who", ts[-1], "blur")
    if role:
        rsz = v.fit(role, 44, x1 - x0)
        rw = v.text_w(role, rsz) + 6
        rx = (v.w - rw) // 2 if centred else _start_x(v, rw, x0 + 36, x1)
        html += f'<div class="tl" style="left:{rx}px;top:{y + int(wsz * 1.28)}px;width:{rw}px">{v.wd(f"{uid}_role", role, rsz, fg, False, extra="opacity:.7;")}</div>'
        js += v.enter(f"#{uid}_role", ts[-1] + 0.15, "blur")
    v.ev(ts[-1], "notify", 1, label=who, sound="chime")
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))
