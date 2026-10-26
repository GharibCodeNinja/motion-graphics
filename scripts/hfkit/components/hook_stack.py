from __future__ import annotations

from ..core import component


def _key(at, end, p):
    ts = p.get("times") or [at]
    return [ts[0] + 0.15, ts[-1] + 0.25]


@component("hook_stack", key=_key)
def hook_stack(v, uid, at, end, bg="dark", *, lines, times, accent_last=True, top=470):
    """Kinetic hook: a stack of giant words, one slam per word, each hit heavier than the last (light, light, medium, heavy), a flash on the last.
    lines = [["كل","يوم"],["نفس"],["الشغل؟"]]; times = one moment per word, in reading order."""
    u = uid + "_"
    words = [w for ln in lines for w in ln]
    n = len(words)
    maxw = int(v.w * 0.852)
    html, idx = "", 0
    for ln in lines:
        size = int(min(250, (maxw - 44 * (len(ln) - 1)) / (sum(v.width100(w) for w in ln) / 100))) if len(ln) > 1 else 250
        cells = ""
        for w in ln:
            last = idx == n - 1
            cells += v.wd(f"{u}w{idx}", w, size, "accent2" if (accent_last and last) else "accent", echo=bool(accent_last and last))
            idx += 1
        html += f'<div class="line">{cells}</div>'
    v.scene(uid, at, end, bg, f'<div class="stack" style="top:{top}px">{html}</div>')
    js = f"// hook {uid}\ntl.fromTo('#{u}w0',{{scale:1.5,opacity:1}},{{scale:1,opacity:1,duration:0.1,ease:'power4.out'}},{times[0]});\n"
    for i in range(1, n):
        js += f"slam('#{u}w{i}',{times[i]},1.5,0.1);\n"
    for i, t in enumerate(times):
        js += f"kick({t},12,{i});\n"
    js += f"flash({times[-1]},0.35,0.1);\n"
    js += f"tl.fromTo('#{u}w{n - 1}',{{scale:1}},{{scale:1.06,duration:{round(end - times[-1] - 0.02, 3)},ease:'none'}},{times[-1] + 0.1});\n"
    v.js(js)
    light = ["hit_s"] * (n - 2) + ["hit_m", "hit_l"] if n >= 2 else ["hit_l"]
    inten = [1] * (n - 2) + [2, 3] if n >= 2 else [3]
    for i, t in enumerate(times):
        v.ev(t, "slam", inten[i], label=words[i], sound=light[i])
