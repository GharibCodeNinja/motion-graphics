"""hero_journey: a one-take 'hero through stations' video. One ball falls onto a chain of interface stations laid out on a big canvas and each station reacts as it passes; the
camera never cuts, follows the hero and frames each station, then pulls out to show the whole course. The stations are the steps of a workflow, so the viewer sees the process as
one continuous story. The path (gravity hops that land on the stations, squash and stretch, a spring-smoothed camera) is computed in Python (hfkit/journey_path.py) and baked."""
from __future__ import annotations

import json

from ..core import component
from .. import journey_path as jp
from ._util import readable, rgba
from .native import ALL, _fg, _finish, _pop, _scene


def _stn(v, uid, i, st, ax, ay, sf, fg, pop, pop_fg):
    """HTML of one station and the reactions (JS builder) for its contacts. Returns (html, reactions: {react: callable(t, t_end) -> js})."""
    k = st["kind"]
    ink = sf["ink"]
    ink_css = f"color:{ink};"
    sid = f"{uid}_s{i}"
    html = ""
    react = {}

    def label(text, cx, y, size=46, key="lb"):
        sz = v.fit(text, size, 700)
        w = v.text_w(text, sz) + 6
        return f'<div class="tl" style="left:{int(cx - w / 2)}px;top:{int(y)}px;width:{w}px">{v.wd(f"{sid}_{key}", text, sz, fg, False)}</div>'

    if k == "toggle":
        html += label(st.get("label", "Mode"), ax, ay - 130)
        html += (f'<div id="{sid}_sw" style="position:absolute;left:{ax - 130}px;top:{ay + 60 - 65}px;width:260px;height:130px;border-radius:65px;background:{rgba(v.color(fg), .25)}">'
                 f'<div id="{sid}_kn" style="position:absolute;left:15px;top:15px;width:100px;height:100px;border-radius:50%;background:#fff;box-shadow:0 4px 14px rgba(0,0,0,.35)"></div></div>')
        react["toggle_on"] = lambda t, te: f"tl.to('#{sid}_sw',{{backgroundColor:'{v.color('accent')}',duration:0.25}},{round(t + 0.05, 3)});"
        react["toggle_slide"] = lambda t, te: f"tl.to('#{sid}_kn',{{x:130,duration:{round(te - t, 3)},ease:SMOOTH}},{round(t, 3)});"
    elif k == "slider":
        html += label(st.get("label", "Progress"), ax - 150, ay - 110)
        html += (f'<div style="position:absolute;left:{ax - 300}px;top:{ay + 80 - 7}px;width:600px;height:14px;border-radius:7px;background:{rgba(v.color(fg), .25)}"></div>'
                 f'<div id="{sid}_fl" style="position:absolute;left:{ax - 300}px;top:{ay + 80 - 7}px;width:0;height:14px;border-radius:7px;background:{v.color("accent")}"></div>'
                 f'<div class="tl" style="left:{ax + 120}px;top:{ay - 110}px;width:200px;text-align:right"><span id="{sid}_pc" data-qa-ignore style="font-size:46px;font-weight:var(--w,800);color:{v.color(pop)}">0%</span></div>')
        react["slider_roll"] = lambda t, te: (f"tl.to('#{sid}_fl',{{width:600,duration:{round(te - t, 3)},ease:SMOOTH}},{round(t, 3)});"
                                              f"{{const o={{p:0}};tl.to(o,{{p:1,duration:{round(te - t, 3)},ease:SMOOTH,onUpdate:()=>{{$('{sid}_pc').textContent=Math.round(o.p*100)+'%';}}}},{round(t, 3)});}}")
    elif k == "stack":
        items = st.get("items") or ["Step one", "Step two", "Step three"]
        n = len(items)
        for j, text in enumerate(items):
            cx, cy = ax - 440 + j * 440, ay + j * 150
            tsz = v.fit(text, 40, 340)
            html += (f'<div class="card" id="{sid}_c{j}" style="left:{cx - 210}px;top:{cy - 60}px;width:420px;height:120px;border-radius:{sf["radius"]};background:{sf["bg"]};border:{sf["border"]};box-shadow:{sf["shadow"] if sf["shadow"] != "none" else "0 12px 30px rgba(0,0,0,.3)"};'
                     f'display:flex;align-items:center;gap:16px;padding:0 24px;opacity:0;overflow:hidden"><i style="flex:none;width:44px;height:44px;border-radius:12px;background:{v.color("accent")}"></i>'
                     f'<div style="flex:1;display:flex;justify-content:center">{v.wd(f"{sid}_t{j}", text, tsz, "ink", False, extra=ink_css)}</div></div>')
        for j in range(n):
            react[("card", j)] = (lambda j: (lambda t, te: f"tl.fromTo('#{sid}_c{j}',{{opacity:0,scale:0.8,y:20}},{{opacity:1,scale:1,y:0,duration:0.3,ease:SPRING(16,0.7)}},{round(t - 0.02, 3)});"))(j)
    elif k == "keys":
        word = st.get("word", "go")[:5]
        n = len(word)
        order = [0, 2, 1, 3, 4][:n] if n > 1 else [0]
        decoys = "asdfg"
        cap = {order[j]: word[j] for j in range(n)}
        html += label(st.get("label", "Type"), ax, ay - 190)
        inw = 560
        html += f'<div class="card" style="left:{ax - inw // 2}px;top:{ay - 110}px;width:{inw}px;height:92px;border-radius:{sf["radius"]};background:{sf["bg"]};border:{sf["border"]}"></div>'
        for j in range(n):
            html += (f'<div class="tl" id="{sid}_l{j}" style="left:{ax - inw // 2 + 34 + j * 62}px;top:{ay - 110 + 6}px;width:60px;opacity:0;text-align:center;font-size:60px;font-weight:var(--w,800);color:{ink};line-height:80px" data-qa-ignore>{word[j]}</div>')
        for sl in range(5):
            html += (f'<div class="card" id="{sid}_k{sl}" style="left:{ax - 270 + sl * 135 - 50}px;top:{ay + 110 - 48}px;width:100px;height:96px;border-radius:18px;background:{sf["bg"]};border:{sf["border"]};'
                     f'display:flex;align-items:center;justify-content:center"><span data-qa-ignore style="font-size:54px;font-weight:var(--w,800);color:{ink}">{cap.get(sl, decoys[sl]).upper()}</span></div>')
        for j in range(n):
            react[("key", j, order[j])] = (lambda j, sl: (lambda t, te: f"tl.to('#{sid}_k{sl}',{{y:12,duration:0.07}},{round(t, 3)});tl.to('#{sid}_k{sl}',{{y:0,duration:0.18}},{round(t + 0.09, 3)});tl.set('#{sid}_l{j}',{{opacity:1}},{round(t, 3)});"))(j, order[j])
    elif k == "button":
        bl = st.get("label", "Publish")
        dn = st.get("done", "Done")
        bsz = v.fit(max(bl, dn, key=len), 54, 280)
        html += (f'<div class="card" id="{sid}_bt" style="left:{ax - 210}px;top:{ay + 100 - 60}px;width:420px;height:120px;border-radius:60px;background:{v.color("accent")};display:flex;align-items:center;justify-content:center;overflow:visible">'
                 f'<span id="{sid}_b1">{v.wd(f"{sid}_bl", bl, bsz, pop_fg, False)}</span><span id="{sid}_b2" style="position:absolute;display:flex;gap:12px;align-items:center;opacity:0">{v.icon("check", bsz, pop_fg, 3)}{v.wd(f"{sid}_bd", dn, bsz, pop_fg, False)}</span></div>')
        toast = st.get("toast")
        if toast:
            tsz = v.fit(toast, 44, 520)
            html += (f'<div class="card" id="{sid}_ts" style="left:{ax - 290}px;top:{ay - 120}px;width:580px;height:100px;border-radius:{sf["radius"]};background:{v.color("white")};box-shadow:0 16px 40px rgba(0,0,0,.35);opacity:0;display:flex;align-items:center;justify-content:center;gap:14px">'
                     f'{v.icon("circle-check", 46, "accent2", 2.6)}{v.wd(f"{sid}_tt", toast, tsz, "ink", False)}</div>')
        react["button_press"] = lambda t, te: (f"tl.to('#{sid}_bt',{{scale:0.93,duration:0.07}},{round(t, 3)});tl.to('#{sid}_bt',{{scale:1,duration:0.2,ease:SPRING(18,0.6)}},{round(t + 0.08, 3)});"
                                               f"tl.to('#{sid}_b1',{{opacity:0,duration:0.1}},{round(t + 0.1, 3)});tl.to('#{sid}_b2',{{opacity:1,duration:0.15}},{round(t + 0.15, 3)});"
                                               + (f"tl.fromTo('#{sid}_ts',{{opacity:0,y:30,scale:0.9}},{{opacity:1,y:0,scale:1,duration:0.35,ease:SPRING(14,0.8)}},{round(t + 0.3, 3)});" if toast else ""))
    return html, react


DIM = 0.0          # opacity of a station the hero is not near (0 hides it completely; the pull-out brings every station back)


@component("hero_journey", formats=ALL, key=lambda at, end, p: [at + 1.3, at + (end - at) * 0.45, end - 1.2])
def hero_journey(v, uid, at, end, bg="dark", *, stations, pace=1.0, beat=None):
    """A ball falls onto stations and each reacts: stations = a list of 2 to 6 of
    {"kind": "toggle", "label": "Agent"} (the ball rides the knob), {"kind": "slider", "label": "Building"} (it rolls the thumb from 0 to 100%),
    {"kind": "stack", "items": ["Agent: writing files", "Preview: ready", ...]} (it bounces down a staircase of notification cards, 2 to 4),
    {"kind": "keys", "word": "live", "label": "Name it"} (it hops from key to key typing the word, up to 5 letters),
    {"kind": "button", "label": "Publish", "done": "Published", "toast": "Live at ..."} (it presses it; a toast appears).
    Put the product's real workflow into the labels, in order. The camera follows, frames each station, then pulls out with a slight tilt to show the whole course. A 5-station
    course needs about 12.5 s (the error says how long yours needs); beat = the music's period in seconds snaps every contact to the beat. No text overlays: the stations' own
    labels are the only words."""
    for st in stations:
        if st.get("kind") not in jp.KINDS:
            raise SystemExit(f"hero_journey '{uid}': a station's kind must be one of {', '.join(jp.KINDS)}")
    try:
        pl = jp.plan(stations, v.w, v.h, pace=pace, beat=beat)
    except ValueError as e:
        raise SystemExit(f"hero_journey '{uid}': {e}")
    if end - at < pl["needed"] - 1e-6:
        raise SystemExit(f"hero_journey '{uid}' needs at least {pl['needed']:.1f} s for {len(stations)} stations at pace {pace:g} (the beat is {end - at:.1f} s)")
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    pop_fg = readable(v, "accent", "ink", "white", minimum=4.0)
    hero_col = "#FFFFFF" if fg in ("white", "#FFFFFF") or v.color(fg).upper() in ("#FFFFFF", "#F2FBFF") else v.color("ink")
    hero_col = "#FFFFFF" if sum(int(v.color(bg).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) < 380 else v.color("accent")
    bb = pl["bbox"]
    html = (f'<div id="{uid}_tilt" style="position:absolute;inset:0"><div id="{uid}_world" data-qa-bleed style="position:absolute;left:0;top:0;width:1px;height:1px">'
            f'<svg style="position:absolute;left:{int(bb[0]) - 600}px;top:{int(bb[1]) - 600}px" width="{int(bb[2] - bb[0]) + 1200}" height="{int(bb[3] - bb[1]) + 1200}"><defs><pattern id="{uid}_dots" width="64" height="64" patternUnits="userSpaceOnUse">'
            f'<circle cx="32" cy="32" r="3" fill="{rgba(v.color(fg), .16)}"/></pattern></defs><rect width="100%" height="100%" fill="url(#{uid}_dots)"/></svg>')
    reacts: list[tuple[dict, dict]] = []
    for i, (st, (ax, ay)) in enumerate(zip(stations, pl["anchors"])):
        h, r = _stn(v, uid, i, st, ax, ay, sf, fg, pop, pop_fg)
        html += f'<div id="{uid}_g{i}" style="position:absolute;left:0;top:0;width:1px;height:1px;opacity:{DIM}">{h}</div>'
        reacts.append((st, r))
    html += (f'<div id="{uid}_hero" style="position:absolute;left:{-jp.HERO_R}px;top:{-jp.HERO_R}px;width:{2 * jp.HERO_R}px;height:{2 * jp.HERO_R}px;border-radius:50%;background:{hero_col};'
             f'box-shadow:0 0 36px {rgba(hero_col, .55)};z-index:50"></div></div></div>')
    js = f"// journey {uid}\nconst SMOOTH=p=>p*p*(3-2*p);\n"
    note = 0
    for c in pl["contacts"]:
        t = round(at + c["t"], 3)
        te = round(at + c.get("t_end", c["t"]), 3)
        what = c["what"]
        if what == "land":
            continue
        rfn = reacts[c["station"]][1].get(what)
        if rfn:
            js += rfn(t, te) + "\n"
        k = c["kind"]
        if what == "toggle_on":
            v.ev(t, "click", 2, sound="click")
        elif what == "slider_roll":
            dur = c["t_end"] - c["t"]
            for q in range(10):
                tq = c["t"] + dur * (q / 10) ** 1.35
                v.ev(at + tq, "pop", 1, sound="tick_hit")
            v.ev(at + c["t_end"], "pop", 2, sound="tick_note", note=note)
        elif isinstance(what, tuple) and what[0] in ("card", "key"):
            v.ev(t, "pop", 2, sound="bubble" if what[0] == "card" else "click", note=note % 6)
        elif what == "button_press":
            v.ev(t, "notify", 3, sound="chime_big")
            v.ev(t + 0.3, "pop", 2, sound="ping")
        if what in ("toggle_on", "slider_start") or (isinstance(what, tuple) and what[0] in ("card", "key")) or what == "button_press":
            v.ev(t, "pop", 1, sound="tick_note", note=note)
            note += 1
    v.ev(at + 0.05, "transition", 1, sound="whoosh_s")
    v.ev(at + pl["t_reveal"], "transition", 3, sound="whoosh_l")
    ay_frac = pl["anchor_y"]
    for i, (t_in, t_out) in enumerate(pl["windows"]):          # the station the hero is on, and the one it is flying to, are lit; the others are dimmed until the pull-out
        if i > 0:
            js += f"tl.to('#{uid}_g{i}',{{opacity:1,duration:0.3}},{round(at + t_in - 0.15, 3)});\n"
        else:
            js += f"tl.set('#{uid}_g0',{{opacity:1}},{round(at, 3)});\n"
        if t_out is not None:
            js += f"tl.to('#{uid}_g{i}',{{opacity:{DIM},duration:0.4}},{round(at + t_out + 0.35, 3)});\n"
    all_ids = ",".join(f"#{uid}_g{i}" for i in range(len(stations)))
    js += f"tl.to('{all_ids}',{{opacity:1,duration:0.7}},{round(at + pl['t_reveal'] + 0.05, 3)});\n"
    boost = jp.hero_boost(pl)
    H = [list(h) + [boost[i]] for i, h in enumerate(pl["hero"])]
    N = pl["n"]
    js += (f"tl.set('#{uid}_world',{{transformOrigin:'0 0'}},{round(at, 3)});tl.set('#{uid}_tilt',{{transformPerspective:1700,transformOrigin:'50% 50%'}},{round(at, 3)});\n"
           f"{{const H={json.dumps(H, separators=(',', ':'))},C={json.dumps(pl['cam'], separators=(',', ':'))},FW={v.w},FH={v.h},P={{f:0}};\n"
           f"const A=(f)=>{{const i=Math.max(0,Math.min({N - 1},Math.round(f))),h=H[i],c=C[i];"
           f"gsap.set('#{uid}_hero',{{x:h[0],y:h[1],scaleX:h[2]*h[5],scaleY:h[3]*h[5],rotation:h[4]}});gsap.set('#{uid}_world',{{x:FW/2-c[2]*c[0],y:{ay_frac}*FH-c[2]*c[1],scale:c[2]}});gsap.set('#{uid}_tilt',{{rotationX:c[3]}});}};\n"
           f"A(0);tl.to(P,{{f:{N - 1},duration:{round((N - 1) / jp.FPS, 4)},ease:'none',onUpdate:()=>A(P.f)}},{round(at, 3)});}}\n")
    v.focus = (v.w // 2, v.h // 2)
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end, idle=False))
