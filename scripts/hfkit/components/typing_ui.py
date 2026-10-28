"""typing_ui: a prompt typed into an input with a caret, a cursor that clicks the button, steps that tick off one by one, and a result, filmed by a camera that pushes in on
the typing and pulls back for the result. The product-demo pattern: it shows that something happens, in order, in a form anyone can follow."""
from __future__ import annotations

import json

from ..core import component
from ._util import readable, rgba
from .native import ALL, _fg, _finish, _pop, _scene

CPS = 22.0       # characters per second: real typing speed, so the viewer can read along


def _need(prompt: str, steps: list[str], cps: float) -> float:
    return 0.7 + max(0.9, len(prompt) / cps) + 1.1 + 0.3 + 0.75 * len(steps) + 1.3


@component("typing_ui", formats=ALL, key=lambda at, end, p: [at + 0.9, at + (end - at) * 0.55, end - 0.4])
def typing_ui(v, uid, at, end, bg="light", *, prompt, button="Go", steps=(), result=None, camera=True, cps=CPS):
    """Typed prompt -> cursor clicks the button -> steps tick off (spinner, then a check) -> result card. prompt = the text typed; button = its label; steps = 2 to 4 short
    phrases; result = one line for the result card. camera = True pushes in on the input while typing, moves to the button, then pulls back. A scene of about 8 s for
    3 steps (`typing_ui needs at least ...` tells you when it is too short). The typed text changes every frame, so the frame QA does not read it: the final text is
    fitted to fit at the largest zoom."""
    t = v.t
    steps = list(steps)
    need = _need(prompt, steps, cps)
    if end - at < need:
        raise SystemExit(f"typing_ui '{uid}' needs at least {need:.1f}s for a {len(prompt)}-character prompt and {len(steps)} step(s); the beat is {end - at:.1f}s")
    x0, y0, x1, y1 = v.safe()
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    pop_fg = readable(v, "accent", "ink", "white", minimum=4.0)
    cw = int((x1 - x0) * 0.96) if v.h > v.w else int((x1 - x0) * 0.6)
    cx = (v.w - cw) // 2
    rtl = v.dir == "rtl"
    # --- geometry (all absolute inside the scene)
    ih, pad = 170, 38
    iy = y0 + 30
    sz = v.fit(prompt, 72, cw - 2 * pad - 24)
    tw = v.text_w(prompt, sz) + 14
    by_, bh, bw = iy + ih + 54, 124, min(cw, 400)
    bx = (v.w - bw) // 2
    sy0, sh_, sg = by_ + bh + 70, 104, 16
    ry = sy0 + len(steps) * (sh_ + sg) + 24
    rh = 150
    # --- html
    shape_r = sf["radius"]
    ink_css = f"color:{sf['ink']};"
    html = (f'<div class="card" id="{uid}_in" style="left:{cx}px;top:{iy}px;width:{cw}px;height:{ih}px;border-radius:{shape_r};background:{sf["bg"]};border:{sf["border"]};box-shadow:{sf["shadow"]}">'
            f'<div style="position:absolute;top:{(ih - int(sz * 1.28)) // 2}px;{"right" if rtl else "left"}:{pad}px;width:{cw - 2 * pad}px;font-size:{sz}px;line-height:1.28;font-weight:var(--w,800);'
            f'text-transform:var(--case,none);letter-spacing:var(--tr,0);white-space:nowrap;color:{sf["ink"]};text-align:start">'
            f'<span id="{uid}_tyt" data-qa-ignore></span><i id="{uid}_cr" style="display:inline-block;width:6px;height:{int(sz * 0.95)}px;background:{v.color(pop)};margin-inline-start:6px;vertical-align:-0.14em"></i></div></div>')
    bl = v.fit(button, 56, bw - 150)
    html += (f'<div class="card" id="{uid}_bt" style="left:{bx}px;top:{by_}px;width:{bw}px;height:{bh}px;border-radius:{shape_r};background:{v.color("accent")};display:flex;align-items:center;justify-content:center;gap:16px">'
             f'{v.wd(f"{uid}_btl", button, bl, pop_fg, False)}{v.icon("arrow-right", 44, pop_fg, 2.6)}</div>')
    html += f'<div class="tl" id="{uid}_rip" style="left:{bx + bw // 2 - 70}px;top:{by_ + bh // 2 - 70}px;width:140px;height:140px;border-radius:50%;background:{rgba(v.color("accent"), .45)};opacity:0"></div>'
    for i, st in enumerate(steps):
        ssz = v.fit(st, 52, cw - 190)
        html += (f'<div class="card" id="{uid}_s{i}" style="left:{cx}px;top:{sy0 + i * (sh_ + sg)}px;width:{cw}px;height:{sh_}px;border-radius:calc({shape_r} * .6);background:{sf["bg"]};'
                 f'border:{sf["border"]};box-shadow:{sf["shadow"]};display:flex;align-items:center;gap:24px;padding:0 28px">'
                 f'<div style="position:relative;width:52px;height:52px;flex:none"><div id="{uid}_sp{i}" style="position:absolute;inset:0">{v.icon("loader-circle", 52, pop, 2.4)}</div>'
                 f'<div id="{uid}_ck{i}" style="position:absolute;inset:0;opacity:0">{v.icon("circle-check", 52, "accent2", 2.4)}</div></div>'
                 f'<div style="flex:1;display:flex;justify-content:center">{v.wd(f"{uid}_st{i}", st, ssz, "ink", False, extra=ink_css)}</div></div>')
    if result:
        rsz = v.fit(result, 62, cw - 210)
        html += (f'<div class="card" id="{uid}_rs" style="left:{cx}px;top:{ry}px;width:{cw}px;height:{rh}px;border-radius:{shape_r};background:{v.color("accent")};display:flex;align-items:center;gap:26px;padding:0 34px">'
                 f'{v.icon("sparkles", 64, pop_fg, 2.2)}<div style="flex:1;display:flex;justify-content:center">{v.wd(f"{uid}_rst", result, rsz, pop_fg, False)}</div></div>')
    cur = v.icon("mouse-pointer-2", 70, "ink", 2.2, fill="white")
    cstart = (bx + bw + 160, by_ + bh + 260)
    html += f'<div class="tl" id="{uid}_cu" style="left:{bx + bw // 2 - 8}px;top:{by_ + bh // 2 - 4}px;width:70px;height:70px;opacity:0;z-index:9">{cur}</div>'
    # --- timeline
    t0 = round(at + 0.35, 3)                                  # card appears
    ty0 = round(t0 + 0.55, 3)                                 # typing starts
    dty = max(0.9, len(prompt) / cps)
    ty1 = round(ty0 + dty, 3)
    c_in = round(ty1 + 0.15, 3)                               # cursor flies to the button
    clk = round(c_in + 0.7, 3)
    s_t = [round(clk + 0.35 + i * 0.75, 3) for i in range(len(steps))]
    r_t = round((s_t[-1] + 0.62 if steps else clk + 0.35), 3)
    n = len(list(prompt))
    js = f"// typing {uid}\n" + v.enter(f"#{uid}_in", t0, idx=0)
    js += f"tl.fromTo('#{uid}_bt',{{opacity:0,y:30}},{{opacity:1,y:0,duration:{v.sp(0.45)},ease:{v.ease()}}},{round(t0 + 0.2, 3)});\n"
    js += (f"{{const o={{n:0}},F=Array.from({json.dumps(prompt, ensure_ascii=False)});tl.to(o,{{n:{n},duration:{round(dty, 3)},ease:'none',onUpdate:()=>{{$('{uid}_tyt').textContent=F.slice(0,Math.round(o.n)).join('');}}}},{ty0});}}\n")
    js += f"tl.fromTo('#{uid}_cr',{{opacity:1}},{{opacity:0,duration:0.5,ease:'steps(1)',repeat:{max(1, int((clk - t0) / 0.5))},yoyo:true}},{t0});\n"
    js += f"tl.set('#{uid}_cr',{{opacity:0}},{clk});\n"
    js += f"tl.set('#{uid}_cu',{{opacity:1,x:{cstart[0] - (bx + bw // 2 - 8)},y:{cstart[1] - (by_ + bh // 2 - 4)}}},{round(c_in - 0.01, 3)});\n"
    # the cursor travels on a gentle arc (a hand does not move in a straight line): position = the straight line plus a sideways bulge that peaks mid-way
    sx, sy = cstart[0] - (bx + bw // 2 - 8), cstart[1] - (by_ + bh // 2 - 4)
    js += (f"{{const o={{u:0}},L=Math.hypot({sx},{sy})||1,nx=-{sy}/L,ny={sx}/L;tl.to(o,{{u:1,duration:0.62,ease:SPRING(9,1),onUpdate:()=>{{const u=o.u,b=Math.sin(Math.PI*Math.max(0,Math.min(1,u)))*0.09*L;"
           f"gsap.set('#{uid}_cu',{{x:{sx}*(1-u)+nx*b,y:{sy}*(1-u)+ny*b}});}}}},{c_in});}}\n")
    js += (f"tl.to('#{uid}_bt',{{scale:0.93,duration:0.08,ease:'power2.out'}},{clk});tl.to('#{uid}_bt',{{scale:1,duration:{v.sp(0.3)},ease:SPRING(18,0.6)}},{round(clk + 0.08, 3)});\n"
           f"tl.fromTo('#{uid}_rip',{{opacity:0.9,scale:0.2}},{{opacity:0,scale:1.6,duration:0.45,ease:'power2.out'}},{clk});\n"
           f"tl.to('#{uid}_cu',{{scale:0.86,duration:0.07,ease:'power2.out'}},{round(clk - 0.06, 3)});tl.to('#{uid}_cu',{{scale:1,duration:0.18,ease:SPRING(18,0.6)}},{round(clk + 0.04, 3)});\n"
           f"tl.to('#{uid}_cu',{{opacity:0,duration:0.25}},{round(clk + 0.5, 3)});\n")
    for i, st in enumerate(steps):
        js += v.enter(f"#{uid}_s{i}", s_t[i], "rise", idx=i)
        js += (f"tl.fromTo('#{uid}_sp{i}',{{rotation:0}},{{rotation:720,duration:0.58,ease:'none'}},{s_t[i]});\n"
               f"tl.set('#{uid}_sp{i}',{{opacity:0}},{round(s_t[i] + 0.58, 3)});\n"
               f"tl.fromTo('#{uid}_ck{i}',{{opacity:1,scale:0.2}},{{opacity:1,scale:1,duration:{v.sp(0.3)},ease:SPRING(20,0.62)}},{round(s_t[i] + 0.58, 3)});\n")
        v.ev(s_t[i], "pop", 1, sound="click")
        v.ev(s_t[i] + 0.58, "pop", 1, sound="tick_note", note=i)
    if result:
        js += f"tl.fromTo('#{uid}_rs',{{opacity:0,scale:0.8,y:30}},{{opacity:1,scale:1,y:0,duration:{v.sp(0.5)},ease:SPRING(14,0.72)}},{r_t});\n"
        v.ev(r_t, "notify", 3, sound="chime_big")
    v.ev(ty0, "type", 1, t_end=ty1, sound="type")
    v.ev(clk, "click", 2, sound="click")
    # --- camera: push in on the input, move to the button, pull back for the steps and the result
    if camera:
        s1 = max(1.0, min(1.55, 0.9 * v.w / (tw + 2 * pad)))
        moves = [{"t": round(t0 + 0.1, 3), "scale": round(s1, 3), "focus": (v.w / 2, iy + ih / 2), "dur": 0.8},
                 {"t": round(c_in - 0.05, 3), "scale": round(min(s1, 1.3), 3), "focus": (v.w / 2, by_ + bh / 2 + 60), "dur": 0.8},
                 {"t": round(clk + 0.2, 3), "scale": 1.0, "focus": (v.w / 2, v.h / 2), "dur": 1.0}]
        js += v.camera(uid, at, moves)
    v.focus = (v.w // 2, ry + rh // 2 if result else by_ + bh // 2)
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end, idle=not camera))
