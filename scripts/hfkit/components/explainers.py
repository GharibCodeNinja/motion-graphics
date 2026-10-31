"""Explainer components: kinetic_triplet, tilted_card, chart_reveal, logo_cloud, rotating_word.

Like the other treatment-native components they take their look from the treatment (type, motion, shape, depth, palette). Numbers in chart_reveal, names in logo_cloud and
words everywhere are supplied by the caller: nothing here invents a figure, a customer or a claim."""
from __future__ import annotations

import json
import math
import random

from ..core import component
from ._util import image_size, readable, rgba
from .native import ALL, ENTER_SOUND, _finish, _fg, _pop, _scene, _vy

PANEL_COLORS = ["dark", "accent", "light", "accent2"]


# ---------------------------------------------------------------------------------------------------------------------------------- kinetic_triplet
@component("kinetic_triplet", formats=ALL, key=lambda at, end, p: [at + 0.4, (at + end) / 2, end - 0.3])
def kinetic_triplet(v, uid, at, end, bg="dark", *, words, styles=None, times=None, label=True):
    """3 or 4 short words, each on its own background and in its own treatment, swapped hard on the beat (a kinetic 'value proposition'). styles per word: plain, pattern (the
    word repeated as an outline filling the frame behind it), bracket (viewfinder corner brackets and a counter) or script (a handwritten word that draws itself on); the default
    cycles through them. Panels take their colours from the palette (dark, accent, light, accent2). times = the moment of each swap (default: equal slots); every word needs
    at least 0.9 s so it can be read."""
    if not 2 <= len(words) <= 4:
        raise SystemExit(f"kinetic_triplet '{uid}': give 2 to 4 words, not {len(words)}")
    n = len(words)
    ts = [float(x) for x in times] if times else [round(at + i * (end - at) / n, 3) for i in range(n)]
    ends = ts[1:] + [end]
    if min(b - a_ for a_, b in zip(ts, ends)) < 0.9:
        raise SystemExit(f"kinetic_triplet '{uid}': each word needs at least 0.9 s on screen; give the beat more time or use fewer words")
    cyc = ["plain", "pattern", "bracket", "script"]
    styles = list(styles or cyc)
    x0, y0, x1, y1 = v.safe()
    maxw = x1 - x0
    html, js = "", f"// triplet {uid}\n"
    from ..treatment import FONTS
    script_font = FONTS["script"]["arabic" if v.lang in ("ar", "fa", "ur") else "latin"]
    for i, w in enumerate(words):
        panel = PANEL_COLORS[i % 4]
        st = styles[i % len(styles)]
        fg = readable(v, panel, "ink" if st != "script" else "ink", "white", "ink", minimum=4.5)
        sz = v.fit(w, 300, maxw)
        tw = v.text_w(w, sz) + 6
        ty = (v.h - int(sz * 1.28)) // 2
        pid = f"{uid}_p{i}"
        inner = ""
        if st == "pattern":
            rows = max(3, int(v.h / (sz * 0.55)))
            for r in range(rows):
                off = (-int(tw * 0.35) if r % 2 else 0)
                inner += (f'<div class="tl" aria-hidden="true" data-qa-ignore data-layout-ignore style="left:{(v.w - tw) // 2 + off}px;top:{int(r * sz * 0.55) - int(sz * 0.2)}px;width:{tw}px;opacity:.55;'
                          f'font-size:{sz}px;line-height:1.28;white-space:nowrap;-webkit-text-stroke:3px {v.color(fg)};color:transparent;font-weight:var(--w,800);text-transform:var(--case,none)">{w}</div>')
        if st == "bracket":
            arm = int(v.w * 0.09)
            for css in (f"left:{x0}px;top:{y0}px;border-left:6px solid {v.color(fg)};border-top:6px solid {v.color(fg)}", f"right:{v.w - x1}px;top:{y0}px;border-right:6px solid {v.color(fg)};border-top:6px solid {v.color(fg)}",
                        f"left:{x0}px;bottom:{v.h - y1}px;border-left:6px solid {v.color(fg)};border-bottom:6px solid {v.color(fg)}", f"right:{v.w - x1}px;bottom:{v.h - y1}px;border-right:6px solid {v.color(fg)};border-bottom:6px solid {v.color(fg)}"):
                inner += f'<i style="position:absolute;width:{arm}px;height:{arm}px;{css}"></i>'
            if label:
                inner += (f'<span data-qa-ignore data-layout-ignore style="position:absolute;left:{x0 + arm // 2}px;top:{y0 + 12}px;font:600 30px/1 monospace;letter-spacing:.14em;color:{v.color(fg)};opacity:.7">'
                          f'{i + 1:02d} / {n:02d}</span>')
        if st == "script":
            fam, wt, spec = script_font
            v.need_font(fam, spec)
            ssz = v.fit(w, 340, maxw, font=fam, weight=wt)
            inner += f'<div class="tl" id="{pid}_w" style="left:0;top:{(v.h - int(ssz * 1.5)) // 2}px;width:{v.w}px;text-align:center">{v.wd(f"{pid}_t", w, ssz, fg, False, font=fam, weight=wt)}</div>'
        else:
            inner += f'<div class="tl" id="{pid}_w" style="left:{(v.w - tw) // 2}px;top:{ty}px;width:{tw}px;z-index:2">{v.wd(f"{pid}_t", w, sz, fg, False)}</div>'
        html += f'<div id="{pid}" style="position:absolute;inset:0;background:{v.color(panel)};opacity:{1 if i == 0 else 0}">{inner}</div>'
        t = ts[i]
        if i > 0:
            js += f"tl.set('#{uid}_p{i - 1}',{{opacity:0}},{t});tl.set('#{pid}',{{opacity:1}},{t});\n"
        if st == "script":
            rtl_inset = "0 0 0 100%" if v.dir == "rtl" else "0 100% 0 0"
            js += f"tl.fromTo('#{pid}_w',{{clipPath:'inset({rtl_inset})'}},{{clipPath:'inset(0 0 0 0)',duration:{v.sp(0.55)},ease:'power2.out'}},{t});\n"
            v.ev(t, "pop", 2, label=w, sound="scribble")
        else:
            js += f"tl.fromTo('#{pid}_w',{{scale:1.4,opacity:0}},{{scale:1,opacity:1,duration:{v.sp(0.1)},ease:'power4.out'}},{t});\n" if i else f"tl.fromTo('#{pid}_w',{{scale:1.4}},{{scale:1,duration:{v.sp(0.1)},ease:'power4.out'}},{t});\n"
            js += v.cam(t, 14, i)
            v.ev(t, "slam", 2, label=w, sound=("hit_s", "hit_m", "hit_m", "hit_l")[min(i, 3)])
    v.focus = (v.w // 2, v.h // 2)
    _scene(v, uid, at, end, PANEL_COLORS[0], html)
    v.js(js + _finish(v, uid, at, end))


# ---------------------------------------------------------------------------------------------------------------------------------- tilted_card
@component("tilted_card", formats=ALL, key=lambda at, end, p: [at + 0.8, at + (end - at) * 0.55, end - 0.4])
def tilted_card(v, uid, at, end, bg="dark", *, title, toggle="Auto mode", button="Run", done="Done", progress="Working", toast="Finished", cursor=True, pace=1.0, footer=None):
    """A product micro-moment: a UI card tilted in 3D with two ghost cards behind it. A cursor flicks the toggle, presses the button, a progress bar fills with a percentage,
    the button turns to its done label and a toast slides in. All labels are yours (use the product's real wording). Needs about 5.5 s. The tilt slowly turns during the scene.
    pace = how fast the sequence runs (0.8 = a fifth faster, needs 0.8 x 5.4 s); footer = 1 to 3 short lines in big type under the card that arrive with the toast (the address or
    the call to action, large enough to read on a phone, while the toast itself is small)."""
    if end - at < 5.4 * pace:
        raise SystemExit(f"tilted_card '{uid}' needs at least {5.4 * pace:.1f} s at pace {pace} (the beat is {end - at:.1f} s)")
    x0, y0, x1, y1 = v.safe()
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    pop_fg = readable(v, "accent", "ink", "white", minimum=4.0)
    cw = int((x1 - x0) * 0.86) if v.h > v.w else int((x1 - x0) * 0.5)
    ch = int(cw * 0.78)
    cx, cy = (v.w - cw) // 2, (v.h - ch) // 2 - 40
    ink_css = f"color:{sf['ink']};"
    rad = sf["radius"]
    ghost = "".join(f'<div class="card" style="left:{cx + dx}px;top:{cy + dy}px;width:{cw}px;height:{ch}px;border-radius:{rad};background:{sf["bg"]};border:{sf["border"]};opacity:{op};filter:blur({bl}px)"></div>'
                    for dx, dy, op, bl in ((-60, -70, 0.28, 3), (-30, -34, 0.5, 1.5)))
    tsz = v.fit(title, 64, cw - 220)
    lsz = v.fit(toggle, 50, cw - 330)
    psz = v.fit(progress, 44, cw - 330)
    bsz = v.fit(button if len(button) >= len(done) else done, 52, cw // 2 - 120)
    row_h = int(ch * 0.17)
    ty = int(ch * 0.30)
    html = (f'<div id="{uid}_wrap" style="position:absolute;inset:0">{ghost}'
            f'<div class="card" id="{uid}_card" style="left:{cx}px;top:{cy}px;width:{cw}px;height:{ch}px;border-radius:{rad};background:{sf["bg"]};border:{sf["border"]};box-shadow:{sf["shadow"]};overflow:visible">'
            f'<div style="position:absolute;left:30px;top:26px;display:flex;gap:10px"><i style="width:18px;height:18px;border-radius:50%;background:{v.color("accent")}"></i><i style="width:18px;height:18px;border-radius:50%;background:{v.color("accent2")}"></i><i style="width:18px;height:18px;border-radius:50%;background:{rgba(sf["ink"], .3)}"></i></div>'
            f'<div class="tl" style="left:40px;top:{int(ch * 0.07)}px;width:{cw - 80}px;text-align:center">{v.wd(f"{uid}_ti", title, tsz, "ink", False, extra=ink_css)}</div>'
            f'<div style="position:absolute;left:40px;right:40px;top:{ty}px;height:{row_h}px;display:flex;align-items:center;justify-content:space-between"><div>{v.wd(f"{uid}_tg", toggle, lsz, "ink", False, extra=ink_css)}</div>'
            f'<div id="{uid}_sw" style="position:relative;width:110px;height:60px;border-radius:30px;background:{rgba(sf["ink"], .22)}"><i id="{uid}_kn" style="position:absolute;left:6px;top:6px;width:48px;height:48px;border-radius:50%;background:#fff;box-shadow:0 2px 6px rgba(0,0,0,.3)"></i></div></div>'
            f'<div style="position:absolute;left:40px;right:40px;top:{ty + row_h + 24}px"><div style="display:flex;justify-content:space-between;align-items:center;height:60px">{v.wd(f"{uid}_pg", progress, psz, "ink", False, extra=ink_css + "opacity:.8;")}'
            f'<span id="{uid}_pc" data-qa-ignore style="font-size:{psz}px;font-weight:700;line-height:1;color:{sf["ink"]}">0%</span></div>'
            f'<div style="height:16px;border-radius:8px;background:{rgba(sf["ink"], .18)};overflow:hidden;margin-top:6px"><div id="{uid}_pb" style="height:100%;width:0;border-radius:8px;background:{v.color("accent")}"></div></div></div>'
            f'<div class="card" id="{uid}_bt" style="left:{(cw - cw // 2) // 2}px;bottom:34px;width:{cw // 2}px;height:{int(ch * 0.16)}px;border-radius:{rad};background:{v.color("accent")};display:flex;align-items:center;justify-content:center;gap:14px">'
            f'<span id="{uid}_b1">{v.wd(f"{uid}_bl", button, bsz, pop_fg, False)}</span><span id="{uid}_b2" style="position:absolute;display:flex;align-items:center;gap:12px;opacity:0">{v.icon("check", int(bsz * 1.0), pop_fg, 3)}{v.wd(f"{uid}_bd", done, bsz, pop_fg, False)}</span></div>'
            f'<div class="card" id="{uid}_ts" style="right:-{int(cw * 0.06)}px;top:-{int(ch * 0.14)}px;width:{int(cw * 0.62)}px;height:{int(ch * 0.15)}px;border-radius:{rad};background:{v.color("white")};box-shadow:0 14px 40px rgba(0,0,0,.35);opacity:0;display:flex;align-items:center;justify-content:center;gap:12px;overflow:hidden">'
            f'{v.icon("circle-check", 44, "accent2", 2.6)}{v.wd(f"{uid}_tt", toast, v.fit(toast, 44, int(cw * 0.62) - 120), "ink", False)}</div></div></div>')
    if cursor:
        html += f'<div class="tl" id="{uid}_cu" style="left:0;top:0;width:70px;height:70px;opacity:0;z-index:20">{v.icon("mouse-pointer-2", 70, "ink", 2.2, fill="white")}</div>'
    t0 = round(at + 0.2, 3)
    t_tog = round(at + 1.5 * pace, 3)
    t_btn = round(t_tog + 1.25 * pace, 3)
    t_end = round(t_btn + 1.7 * pace, 3)
    t_done, t_toast = round(t_btn + 1.5 * pace, 3), round(t_btn + 1.75 * pace, 3)
    js = f"// tilted {uid}\ntl.set('#{uid}_wrap',{{transformPerspective:1500,rotationX:12,rotationY:-18,transformOrigin:'50% 50%'}},{at});\n"
    js += f"tl.to('#{uid}_wrap',{{rotationY:-6,rotationX:7,duration:{round(end - at, 3)},ease:'sine.inOut'}},{at});\n"
    js += v.enter(f"#{uid}_wrap", t0, "blur")
    # toggle flips on, button pressed, progress fills 0 -> 100 with a percentage, the button turns to its done label, a toast arrives
    kn_x = 56
    js += (f"tl.to('#{uid}_kn',{{x:{kn_x},duration:{v.sp(0.3)},ease:SPRING(18,0.7)}},{round(t_tog + 0.35, 3)});tl.to('#{uid}_sw',{{backgroundColor:'{v.color('accent')}',duration:0.25}},{round(t_tog + 0.35, 3)});\n"
           f"tl.to('#{uid}_bt',{{scale:0.94,duration:0.07}},{round(t_btn - 0.05, 3)});tl.to('#{uid}_bt',{{scale:1,duration:0.2,ease:SPRING(18,0.6)}},{round(t_btn + 0.03, 3)});\n"
           f"{{const o={{p:0}};tl.to(o,{{p:1,duration:{round(1.4 * pace, 3)},ease:'power1.inOut',onUpdate:()=>{{const q=Math.round(o.p*100);$('{uid}_pc').textContent=q+'%';$('{uid}_pb').style.width=q+'%';}}}},{round(t_btn + 0.15, 3)});}}\n"
           f"tl.to('#{uid}_b1',{{opacity:0,duration:0.12}},{t_done});tl.to('#{uid}_b2',{{opacity:1,duration:0.18}},{round(t_done + 0.05, 3)});\n"
           f"tl.fromTo('#{uid}_ts',{{opacity:0,x:60,y:-10}},{{opacity:1,x:0,y:0,duration:{v.sp(0.4)},ease:SPRING(14,0.8)}},{t_toast});\n")
    v.ev(t_tog + 0.35, "click", 2, sound="click")
    v.ev(t_btn, "click", 2, sound="click")
    for k, frac in enumerate((0.25, 0.5, 0.75, 1.0)):
        v.ev(t_btn + 0.15 + 1.4 * pace * frac, "pop", 1, sound="tick_note", note=k)
    v.ev(t_done + 0.05, "notify", 2, sound="chime")
    v.ev(t_toast, "pop", 2, sound="ping")
    if cursor:
        sxy = (cx + cw + 120, cy + ch + 160)
        tog = (cx + cw - 40 - 55, cy + ty + row_h // 2 + 10)
        btn = (cx + cw // 2 + 40, cy + ch - 34 - int(ch * 0.08))
        js += (f"tl.set('#{uid}_cu',{{opacity:1,x:{sxy[0]},y:{sxy[1]}}},{round(t_tog - 0.9, 3)});\n"
               f"{{const P=[[{sxy[0]},{sxy[1]}],[{tog[0]},{tog[1]}],[{btn[0]},{btn[1]}],[{cx + cw + 60},{cy + ch + 120}]],T=[{round(t_tog - 0.9, 3)},{round(t_tog + 0.3, 3)},{round(t_btn - 0.05, 3)},{round(t_end + 0.4, 3)}];"
               f"const o={{t:T[0]}};tl.to(o,{{t:T[3],duration:T[3]-T[0],ease:'none',onUpdate:()=>{{let i=0;while(i<2&&o.t>=T[i+1])i++;const u=Math.max(0,Math.min(1,(o.t-T[i])/(T[i+1]-T[i]))),e=u*u*(3-2*u),a=P[i],b=P[i+1],L=Math.hypot(b[0]-a[0],b[1]-a[1])||1,"
               f"s=Math.sin(Math.PI*e)*0.08*L;gsap.set('#{uid}_cu',{{x:a[0]+(b[0]-a[0])*e-(b[1]-a[1])/L*s,y:a[1]+(b[1]-a[1])*e+(b[0]-a[0])/L*s}});}}}},T[0]);}}\n"
               f"tl.to('#{uid}_cu',{{scale:0.86,duration:0.07}},{round(t_tog + 0.3, 3)});tl.to('#{uid}_cu',{{scale:1,duration:0.2}},{round(t_tog + 0.4, 3)});tl.to('#{uid}_cu',{{scale:0.86,duration:0.07}},{round(t_btn - 0.07, 3)});tl.to('#{uid}_cu',{{scale:1,duration:0.2}},{round(t_btn + 0.03, 3)});\n"
               f"tl.to('#{uid}_cu',{{opacity:0,duration:0.3}},{round(t_end + 0.2, 3)});\n")
    if footer:
        x0_, y0_, x1_, y1_ = v.safe()
        fy = cy + ch + 90
        for i, ln in enumerate(footer[:3]):
            fsz = v.fit(ln, 74, int((x1_ - x0_) * 0.8))
            fw = v.text_w(ln, fsz) + 6
            html += (f'<div class="tl" style="left:{(v.w - fw) // 2}px;top:{fy}px;width:{fw}px">{v.wd(f"{uid}_f{i}", ln, fsz, pop, False)}</div>')
            js += v.enter(f"#{uid}_f{i}", round(t_toast + 0.08 * i, 3), "blur")
            fy += int(fsz * 1.3)
    v.focus = (cx + cw // 2, cy + ch // 2)
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))


# ---------------------------------------------------------------------------------------------------------------------------------- chart_reveal
def _fmt(n: float) -> str:
    return f"{n:,.0f}" if abs(n - round(n)) < 1e-9 else f"{n:,.1f}"


@component("chart_reveal", formats=ALL, key=lambda at, end, p: [at + 0.9, (at + end) / 2, end - 0.3])
def chart_reveal(v, uid, at, end, bg="dark", *, data, kind="bars", title=None, unit="", highlight=None, note=None):
    """A chart of figures YOU supply (never invented): kind = bars (rising bars, values counting up), line (a line that draws itself, a dot and a tooltip on the highlight) or donut
    (segments that draw in, the highlighted share in the middle). data = [{"label": "Q1", "value": 120}, ...], 2 to 7 entries with positive values; unit is appended to values
    ("%", " orders"); highlight = the index to emphasise (default: the last); note = a small line under the chart, e.g. the source of the figures. Needs about 3 s."""
    if not 2 <= len(data) <= 7:
        raise SystemExit(f"chart_reveal '{uid}': give 2 to 7 data points, not {len(data)}")
    if any(not isinstance(d.get("value"), (int, float)) or d["value"] <= 0 or not d.get("label") for d in data):
        raise SystemExit(f"chart_reveal '{uid}': every point needs a label and a positive number (these are the client's figures; none are made up)")
    if kind not in ("bars", "line", "donut"):
        raise SystemExit(f"chart_reveal '{uid}': kind must be bars, line or donut")
    n = len(data)
    hi = n - 1 if highlight is None else int(highlight)
    x0, y0, x1, y1 = v.safe()
    fg, pop = _fg(v, bg), _pop(v, bg)
    muted = rgba(v.color(fg), 0.32)
    t0 = round(at + 0.25, 3)
    html, js = "", f"// chart {uid} ({kind})\n"
    top = y0
    if title:
        tsz = v.fit(title, 80, x1 - x0)
        tw = v.text_w(title, tsz) + 6
        html += f'<div class="tl" style="left:{(v.w - tw) // 2}px;top:{top}px;width:{tw}px">{v.wd(f"{uid}_title", title, tsz, fg, False)}</div>'
        js += v.enter(f"#{uid}_title", t0, "blur")
        top += int(tsz * 1.28) + 40
    note_h = 90 if note else 0
    area_h = y1 - top - note_h - 90
    gap = round(0.22 * (1 if v.t is None else v.t["motion"]["speed"]), 3)
    vals = [d["value"] for d in data]
    vmax = max(vals)
    if kind == "bars":
        bw = int(min(150, (x1 - x0) / n * 0.62))
        step = (x1 - x0) / n
        base = top + area_h
        for i, d in enumerate(data):
            bx = int(x0 + step * i + (step - bw) / 2)
            if v.dir == "rtl":
                bx = int(x1 - step * i - (step + bw) / 2)
            hh = max(20, int(area_h * 0.86 * d["value"] / vmax))
            col = v.color(pop) if i == hi else muted
            lsz = v.fit(d["label"], 40, int(step) - 10)
            lw = v.text_w(d["label"], lsz) + 6
            vsz = v.fit(_fmt(d["value"]) + unit, 46, int(step) + 30)
            html += (f'<div id="{uid}_b{i}" style="position:absolute;left:{bx}px;top:{base - hh}px;width:{bw}px;height:{hh}px;border-radius:{min(16, bw // 4)}px {min(16, bw // 4)}px 4px 4px;background:{col};transform-origin:50% 100%"></div>'
                     f'<div class="tl" style="left:{bx + bw // 2 - lw // 2}px;top:{base + 14}px;width:{lw}px">{v.wd(f"{uid}_l{i}", d["label"], lsz, fg, False)}</div>'
                     f'<div class="tl" id="{uid}_vw{i}" style="left:{bx + bw // 2 - int(step) // 2 - 15}px;top:{base - hh - int(vsz * 1.4)}px;width:{int(step) + 30}px;text-align:center;opacity:0">'
                     f'<span id="{uid}_v{i}" data-qa-ignore style="font-size:{vsz}px;font-weight:var(--w,800);line-height:1.2;color:{v.color(pop if i == hi else fg)}">0{unit}</span></div>')
            ti = round(t0 + 0.3 + i * gap, 3)
            js += f"tl.fromTo('#{uid}_b{i}',{{scaleY:0}},{{scaleY:1,duration:{v.sp(0.6)},ease:SPRING(11,0.8)}},{ti});\n"
            js += (f"{{const o={{n:0}};tl.to(o,{{n:{d['value']},duration:{v.sp(0.7)},ease:'power2.out',onUpdate:()=>{{$('{uid}_v{i}').textContent=Math.round(o.n).toLocaleString('en-US')+{json.dumps(unit)};}}}},{ti});}}"
                   f"tl.to('#{uid}_vw{i}',{{opacity:1,duration:0.2}},{ti});\n")
            v.ev(ti, "pop", 1 if i != hi else 2, sound="tick_note", note=i)
        html += f'<div style="position:absolute;left:{x0}px;top:{base}px;width:{x1 - x0}px;height:4px;background:{muted};border-radius:2px"></div>'
        v.focus = (v.w // 2, base - area_h // 3)
    elif kind == "line":
        W, Hh = x1 - x0, area_h
        px = [x0 + (W * (i + 0.5) / n) for i in range(n)]
        if v.dir == "rtl":
            px = [x1 - (W * (i + 0.5) / n) for i in range(n)]
        py = [top + Hh * (1 - 0.86 * d["value"] / vmax) for d in data]
        pts = " ".join(f"{int(x)},{int(y)}" for x, y in zip(px, py))
        html += (f'<svg style="position:absolute;left:0;top:0" width="{v.w}" height="{v.h}" viewBox="0 0 {v.w} {v.h}" fill="none"><line x1="{x0}" y1="{top + Hh}" x2="{x1}" y2="{top + Hh}" stroke="{muted}" stroke-width="4"/>'
                 f'<polyline id="{uid}_ln" points="{pts}" stroke="{v.color(pop)}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>')
        for i, (x, y) in enumerate(zip(px, py)):
            html += f'<circle id="{uid}_d{i}" cx="{int(x)}" cy="{int(y)}" r="{16 if i == hi else 10}" fill="{v.color(pop) if i == hi else v.color(fg)}" opacity="0"/>'
        html += "</svg>"
        step = W / n
        for i, d in enumerate(data):
            lsz = v.fit(d["label"], 38, int(step) - 8)
            lw = v.text_w(d["label"], lsz) + 6
            html += f'<div class="tl" style="left:{int(px[i] - lw // 2)}px;top:{top + Hh + 16}px;width:{lw}px">{v.wd(f"{uid}_l{i}", d["label"], lsz, fg, False)}</div>'
        vsz = v.fit(_fmt(vals[hi]) + unit, 60, 420)
        tipw, tiph = v.text_w(_fmt(vals[hi]) + unit, vsz) + 70, int(vsz * 1.7)
        tx = int(min(max(px[hi] - tipw / 2, x0), x1 - tipw))
        ty = int(py[hi] - tiph - 34)
        html += (f'<div class="card" id="{uid}_tip" style="left:{tx}px;top:{ty}px;width:{tipw}px;height:{tiph}px;border-radius:{min(30, tiph // 2)}px;background:{v.color(pop)};opacity:0;display:flex;align-items:center;justify-content:center;overflow:visible">'
                 f'<span id="{uid}_tv" data-qa-ignore style="font-size:{vsz}px;font-weight:var(--w,800);line-height:1;color:{readable(v, "accent", "ink", "white", minimum=4.0)}">0</span></div>')
        js += f"tl.to('#{uid}_ln',{{strokeDashoffset:0,duration:{v.sp(1.3)},ease:'power2.inOut'}},{round(t0 + 0.3, 3)});\n"
        for i in range(n):
            ti = round(t0 + 0.3 + 1.3 * v.sp(1) * (i + 0.5) / n, 3)
            js += f"tl.fromTo('#{uid}_d{i}',{{opacity:0,scale:0.2,transformOrigin:'center'}},{{opacity:1,scale:1,duration:0.25,ease:SPRING(18,0.6)}},{ti});\n"
            v.ev(ti, "pop", 1, sound="tick_note", note=i)
        te = round(t0 + 0.3 + v.sp(1.3) + 0.1, 3)
        js += (f"tl.to('#{uid}_tip',{{opacity:1,y:0,duration:0.3}},{te});{{const o={{n:0}};tl.to(o,{{n:{vals[hi]},duration:{v.sp(0.7)},ease:'power2.out',onUpdate:()=>{{$('{uid}_tv').textContent=Math.round(o.n).toLocaleString('en-US')+{json.dumps(unit)};}}}},{te});}}\n")
        v.ev(te, "notify", 2, sound="chime")
        v.focus = (int(px[hi]), int(py[hi]))
    else:
        total = float(sum(vals))
        R = int(min(x1 - x0, area_h) * 0.30)
        cxm, cym = v.w // 2, top + int(area_h * 0.38)
        circ = 2 * math.pi * R
        sw = int(R * 0.42)
        cols = [v.color(pop)] + [rgba(v.color(fg), a_) for a_ in (0.55, 0.38, 0.26, 0.18, 0.12, 0.08)]
        order = [hi] + [i for i in range(n) if i != hi]
        html += f'<svg style="position:absolute;left:0;top:0" width="{v.w}" height="{v.h}" viewBox="0 0 {v.w} {v.h}" fill="none"><g transform="rotate(-90 {cxm} {cym})">'
        acc = 0.0
        segs = []
        for k, i in enumerate(order):
            frac = vals[i] / total
            html += (f'<circle id="{uid}_s{i}" cx="{cxm}" cy="{cym}" r="{R}" stroke="{cols[k]}" stroke-width="{sw}" pathLength="1" stroke-dasharray="0 1" '
                     f'stroke-dashoffset="{-(acc + 0.003):.5f}"/>')           # a hairline gap between segments: a dash ending exactly where the circle closes is joined to its start (a chevron)
            segs.append((i, frac, acc))
            acc += frac
        html += "</g></svg>"
        hsz = v.fit(f"{vals[hi] / total * 100:.0f}%", 120, int(R * 1.3))
        html += f'<div class="tl" style="left:{cxm - R}px;top:{cym - int(hsz * 0.64)}px;width:{2 * R}px;text-align:center"><span id="{uid}_c" data-qa-ignore style="font-size:{hsz}px;font-weight:var(--w,800);line-height:1.28;color:{v.color(fg)}">0%</span></div>'
        ly = cym + R + int(sw / 2) + 50
        lsz = v.fit(max((d["label"] for d in data), key=len) + "  " + _fmt(max(vals)) + unit, 46, x1 - x0 - 120)
        for k, i in enumerate(order):
            html += (f'<div class="tl" style="left:{x0 + 20}px;top:{ly + k * int(lsz * 1.55)}px;width:{x1 - x0 - 40}px;display:flex;align-items:center;gap:18px"><i style="flex:none;width:{int(lsz * 0.7)}px;height:{int(lsz * 0.7)}px;border-radius:50%;background:{cols[k]}"></i>'
                     f'{v.wd(f"{uid}_l{i}", data[i]["label"] + "  " + _fmt(vals[i]) + unit, lsz, fg, False)}</div>')
        for k, (i, frac, a0) in enumerate(segs):
            ti = round(t0 + 0.3 + k * gap * 1.6, 3)
            js += f"tl.to('#{uid}_s{i}',{{strokeDasharray:'{max(frac - 0.006, 0.0005):.5f} {1 - max(frac - 0.006, 0.0005):.5f}',duration:{v.sp(0.6)},ease:'power2.out'}},{ti});\n"
            v.ev(ti, "pop", 1, sound="tick_note", note=k)
        js += f"{{const o={{n:0}};tl.to(o,{{n:{vals[hi] / total * 100:.2f},duration:{v.sp(0.7)},ease:'power2.out',onUpdate:()=>{{$('{uid}_c').textContent=Math.round(o.n)+'%';}}}},{round(t0 + 0.3, 3)});}}\n"
        v.ev(t0 + 0.3 + v.sp(0.8), "notify", 2, sound="chime")
        v.focus = (cxm, cym)
    if note:
        nsz = v.fit(note, 40, x1 - x0)
        nw = v.text_w(note, nsz) + 6
        html += f'<div class="tl" style="left:{(v.w - nw) // 2}px;top:{y1 - int(nsz * 1.4)}px;width:{nw}px">{v.wd(f"{uid}_note", note, nsz, fg, False, extra="opacity:.7;")}</div>'
        js += v.enter(f"#{uid}_note", round(t0 + 0.6, 3), "blur")
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))


# ---------------------------------------------------------------------------------------------------------------------------------- logo_cloud
@component("logo_cloud", formats=ALL, key=lambda at, end, p: [at + 0.8, (at + end) / 2, end - 0.3])
def logo_cloud(v, uid, at, end, bg="light", *, items, text, seed=5):
    """A line of text with 6 to 14 tiles floating around it at different depths: near ones larger and slightly blurred, far ones small and sharp, all drifting with parallax.
    items = [{"name": "Shopify"}, {"name": "Slack", "image": "assets/images/slack.png"}, ...]: use a real logo only when the client supplied the file, otherwise the tile shows
    the name on a neutral rounded square. text = the centre line (what the integrations are for)."""
    n = len(items)
    if not 6 <= n <= 14:
        raise SystemExit(f"logo_cloud '{uid}': give 6 to 14 items (repeat a few for a small list), not {n}")
    for it in items:
        if it.get("image"):
            from .media import _need_image
            _need_image(v, it["image"])
    x0, y0, x1, y1 = v.safe()
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    tsz = v.fit(text, 90, x1 - x0)
    tw = v.text_w(text, tsz) + 6
    th = int(tsz * 1.28)
    band = (v.w // 2 - tw // 2 - 95, v.h // 2 - th // 2 - 110, v.w // 2 + tw // 2 + 95, v.h // 2 + th // 2 + 110)     # the text plus room for the tiles' drift
    rng = random.Random(seed)
    base = 196 if v.h > v.w else 150
    depths = [(1.25, 4), (1.0, 0), (0.8, 0)]
    # two zones, above and below the text band, each filled on a grid with a little seeded jitter, so the tiles surround the text and never touch it
    gap_y = 40
    top_zone = (x0, y0, x1, band[1] - gap_y)
    bot_zone = (x0, band[3] + gap_y, x1, y1)
    zones = [top_zone, bot_zone]
    share = [(n + 1) // 2, n // 2]
    slots: list[tuple[float, float, int]] = []
    for z, m in zip(zones, share):
        zw, zh = z[2] - z[0], z[3] - z[1]
        if m == 0:
            continue
        if zh < 140:
            raise SystemExit(f"logo_cloud '{uid}': the text takes too much of the frame to fit {n} tiles around it: use a shorter text or fewer items")
        cols = max(1, min(m, round(math.sqrt(m * zw / zh))))
        rows = math.ceil(m / cols)
        cw_, ch_ = zw / cols, zh / rows
        cell = min(cw_, ch_)
        for k in range(m):
            r, c = divmod(k, cols)
            in_row = cols if (r < rows - 1 or m % cols == 0) else m % cols            # centre a short last row
            x_off = (zw - in_row * cw_) / 2 if in_row < cols else 0
            cx_ = z[0] + x_off + (c + 0.5) * cw_ + rng.uniform(-0.1, 0.1) * cw_
            cy_ = z[1] + (r + 0.5) * ch_ + rng.uniform(-0.1, 0.1) * ch_
            slots.append((cx_, cy_, int(cell)))
    if any(sz_ < 120 for _, _, sz_ in slots):
        raise SystemExit(f"logo_cloud '{uid}': {n} tiles do not fit around that text with readable names: use fewer items or a shorter text")
    html, js = "", f"// cloud {uid}\n"
    for k, (x, y, cell) in enumerate(slots):
        d, bl = depths[k % 3]
        sz = int(min(base * d, cell * 0.92))
        it = items[k]
        i = k
        if it.get("image"):
            inner = f'<img src="{it["image"]}" style="width:78%;height:78%;object-fit:contain"/>'
        else:
            nsz = max(28, v.fit(it["name"], int(sz * 0.26), int(sz * 0.84)))
            inner = v.wd(f"{uid}_n{i}", it["name"], nsz, "ink", False, extra=f"color:{sf['ink']};")
        html += (f'<div class="card" id="{uid}_t{i}" style="left:{int(x - sz / 2)}px;top:{int(y - sz / 2)}px;width:{sz}px;height:{sz}px;border-radius:{int(sz * 0.26)}px;background:{sf["bg"]};border:{sf["border"]};'
                 f'box-shadow:{sf["shadow"] if sf["shadow"] != "none" else "0 10px 30px rgba(0,0,0,.18)"};display:flex;align-items:center;justify-content:center;overflow:hidden;filter:blur({bl}px)">{inner}</div>')
        ti = round(at + 0.2 + k * 0.16, 3)
        # a tile arrives from the nearest edge but never leaves the frame while it is visible (the QA would count it as cut off)
        ax = min(150 * d, (x - x0 - sz / 2 + 40) if x < v.w / 2 else (x1 - x - sz / 2 + 40))
        ay = min(120 * d, (y - y0 - sz / 2 + 40) if y < v.h / 2 else (y1 - y - sz / 2 + 40))
        away = (-1 if x < v.w / 2 else 1) * max(0, ax)
        js += f"tl.fromTo('#{uid}_t{i}',{{x:{int(away)},y:{int((-1 if y < v.h / 2 else 1) * max(0, ay))},opacity:0,scale:0.7}},{{x:0,y:0,opacity:1,scale:1,duration:{v.sp(0.8)},ease:SPRING(8,0.9)}},{ti});\n"
        if end - at > 1.8:
            js += f"tl.to('#{uid}_t{i}',{{x:{int(-(8 + 10 * d) * (1 if k % 2 else -1))},y:{int((6 + 10 * d) * (1 if k % 3 else -1))},duration:{round(end - at - 0.6, 3)},ease:'none'}},{round(ti + 0.8, 3)});\n"
        v.ev(ti, "pop", 1, sound="bubble", note=k % 5)
    html += f'<div class="tl" id="{uid}_tx" style="left:{(v.w - tw) // 2}px;top:{(v.h - th) // 2}px;width:{tw}px;z-index:5">{v.wd(f"{uid}_tt", text, tsz, fg, False)}</div>'
    js += v.enter(f"#{uid}_tx", round(at + 0.1, 3), "blur")
    v.ev(at + 0.1, "pop", 2, label=text, sound="whoosh_s")
    v.focus = (v.w // 2, v.h // 2)
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))


# ---------------------------------------------------------------------------------------------------------------------------------- rotating_word
@component("rotating_word", formats=ALL, key=lambda at, end, p: [at + 0.8, (at + end) / 2, end - 0.3])
def rotating_word(v, uid, at, end, bg="dark", *, words, before="", after="", size=120, hold=None):
    """A sentence with one highlighted word that cycles through alternatives: 'Do all your [prospecting / research / outreach] in Product'. words = 2 to 5 alternatives;
    before and after = the text on either side (either can be empty); the highlight box resizes to each word and the whole line re-centres. Each word is held about
    (beat - 0.8) / number of words seconds (at least 0.9 s)."""
    n = len(words)
    if not 2 <= n <= 5:
        raise SystemExit(f"rotating_word '{uid}': give 2 to 5 words, not {n}")
    slot = hold or (end - at - 0.8) / n
    if slot < 0.9:
        raise SystemExit(f"rotating_word '{uid}': each word needs 0.9 s (the beat gives {slot:.2f} s): use fewer words or a longer beat")
    x0, y0, x1, y1 = v.safe()
    fg, pop = _fg(v, bg), _pop(v, bg)
    box_fg = readable(v, "accent", "ink", "white", minimum=4.0)
    box_bg = v.color("accent") if box_fg != fg or True else v.color(pop)
    sp_ = 22
    pad = lambda s_: int(s_ * 0.28)

    def widths(sz: int) -> tuple[int, list[int], int]:
        return (v.text_w(before, sz) if before else 0), [v.text_w(w, sz) + 2 * pad(sz) for w in words], (v.text_w(after, sz) if after else 0)

    sz = size
    while sz > 40:
        wb, wws, wa = widths(sz)
        if wb + max(wws) + wa + sp_ * ((1 if before else 0) + (1 if after else 0)) <= (x1 - x0):
            break
        sz -= 4
    wb, wws, wa = widths(sz)
    h = int(sz * 1.28)
    top = (v.h - h) // 2
    rtl = v.dir == "rtl"
    logical = []                                                   # x offsets (logical, left to right) of before, box, after for each state
    for ww in wws:
        total = wb + (sp_ if before else 0) + ww + (sp_ if after else 0) + wa
        s0 = (v.w - total) / 2
        xb = s0
        xbox = s0 + wb + (sp_ if before else 0)
        xa = xbox + ww + (sp_ if after else 0)
        logical.append((xb, xbox, xa, ww))

    def px(xl: float, wid: int) -> int:
        return int(v.w - xl - wid) if rtl else int(xl)

    html = ""
    js = f"// rotating {uid}\n"
    xb0, xbox0, xa0, w0 = logical[0]
    if before:
        html += f'<div class="tl" id="{uid}_bf" style="left:0;top:{top}px;width:{wb + 6}px;opacity:0">{v.wd(f"{uid}_bft", before, sz, fg, False)}</div>'
    html += f'<div id="{uid}_bx" style="position:absolute;left:0;top:{top + int(sz * 0.12)}px;height:{int(sz * 1.05)}px;width:{w0}px;border-radius:{int(sz * 0.2)}px;background:{box_bg};opacity:0"></div>'
    if after:
        html += f'<div class="tl" id="{uid}_af" style="left:0;top:{top}px;width:{wa + 6}px;opacity:0">{v.wd(f"{uid}_aft", after, sz, fg, False)}</div>'
    for i, w in enumerate(words):
        html += f'<div class="tl" id="{uid}_w{i}" style="left:0;top:{top}px;width:{wws[i]}px;text-align:center;opacity:0;z-index:3">{v.wd(f"{uid}_wt{i}", w, sz, box_fg, False)}</div>'
    ts = [round(at + 0.35 + i * slot, 3) for i in range(n)]
    for i in range(n):
        xb, xbox, xa, ww = logical[i]
        t = ts[i]
        d = v.sp(0.45)
        js += f"tl.to('#{uid}_bx',{{x:{px(xbox, ww)},width:{ww},duration:{d if i else 0.01},ease:SPRING(11,0.85)}},{t if i else at});\n"
        if before:
            js += f"tl.to('#{uid}_bf',{{x:{px(xb, wb + 6)},duration:{d if i else 0.01},ease:SPRING(11,0.85)}},{t if i else at});\n"
        if after:
            js += f"tl.to('#{uid}_af',{{x:{px(xa, wa + 6)},duration:{d if i else 0.01},ease:SPRING(11,0.85)}},{t if i else at});\n"
        wx = px(xbox, ww)
        js += f"tl.set('#{uid}_w{i}',{{x:{wx}}},{at});\n"
        if i == 0:
            js += f"tl.to('#{uid}_bx',{{opacity:1,duration:0.2}},{ts[0]});" + (f"tl.to('#{uid}_bf',{{opacity:1,duration:0.2}},{ts[0]});" if before else "") + (f"tl.to('#{uid}_af',{{opacity:1,duration:0.2}},{ts[0]});" if after else "") + "\n"
        js += f"tl.fromTo('#{uid}_w{i}',{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.2,ease:'power2.out'}},{round(t + 0.05, 3)});\n"
        if i < n - 1:
            js += f"tl.to('#{uid}_w{i}',{{opacity:0,y:-30,duration:0.12}},{round(ts[i + 1] - 0.2, 3)});\n"
        v.ev(t + 0.05, "pop", 1, label=words[i], sound=ENTER_SOUND["pop"], note=i)
    v.focus = (v.w // 2, v.h // 2)
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))
