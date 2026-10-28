"""Media components: scenes built around the client's own pictures (a photo, a product cut-out). The picture is a file under the project's assets/images/;
everything around it (frame shape, reveal, motion, depth, type, layout) comes from the treatment, so the same photo looks different in different styles."""
from __future__ import annotations

from pathlib import Path

from ..core import component
from ._util import image_size, readable, rgba
from .native import ALL, ENTER_SOUND, _finish, _fg, _pop, _scene, _vy


def _need_image(v, rel: str) -> Path:
    p = v.project / rel
    if not p.exists():
        have = sorted(x.name for x in (v.project / "assets" / "images").glob("*")) if (v.project / "assets" / "images").exists() else []
        raise SystemExit(f"image '{rel}' not found in {v.project}. Put the client's file there (assets/images/ has: {', '.join(have) or 'nothing yet'}).")
    return p


def _frame_default(t: dict | None) -> str:
    if not t:
        return "card"
    return {"pill": "circle", "organic": "arch"}.get(t["shape"]["language"], "card")


@component("media_window", formats=ALL, key=lambda at, end, p: [at + 0.5, (at + end) / 2, end - 0.3])
def media_window(v, uid, at, end, bg="dark", *, image, caption=None, label=None, frame=None, focus=(50, 50), zoom=1.14):
    """A photo (or any picture) shown in a frame, with a slow push-in so it never sits dead, and an optional caption and small label chip.
    frame = full (edge to edge with a scrim for the caption), card, circle or arch; the default follows the treatment's shape language.
    The reveal follows the treatment's entrance: pop opens like an iris, mask and scatter wipe, slam hits, blur resolves, slide wipes across.
    image = a path inside the project, e.g. "assets/images/kiln.png"; focus = where to keep in view, as percentages (x, y)."""
    t = v.t
    _need_image(v, image)
    frame = frame or _frame_default(t)
    x0, y0, x1, y1 = v.safe()
    sf = v.surface(bg)
    fg, pop = _fg(v, bg), _pop(v, bg)
    kind = t["motion"]["enter"] if t else "rise"
    cap_h = 150 if caption else 0
    lay = t["layout"] if t else "center"
    fx, fy = focus
    if frame == "full":
        bx, by, bw, bh = 0, 0, v.w, v.h
    else:
        band_h = y1 - y0 - cap_h
        if frame == "circle":
            bw = bh = min(x1 - x0, band_h)
        else:
            bw = x1 - x0 if v.h > v.w else min(x1 - x0, int(band_h * 1.5))
            bh = min(int(bw * 1.25), band_h) if v.h > v.w else band_h
        bx = (v.w - bw) // 2
        by = _vy(lay, y0, y1 - cap_h, bh)
    radius = {"card": sf["radius"], "circle": "50%", "arch": f"{bw // 2}px {bw // 2}px {sf['radius']} {sf['radius']}", "full": "0"}[frame]
    deco = ""
    if frame != "full":
        deco = f"border:{sf['border'] if t and t['depth'] != 'flat' or (t and t['shape']['stroke'] > 0) else '0 solid transparent'};box-shadow:{sf['shadow']};"
    w_id = f"{uid}_w"
    html = (f'<div class="card" id="{w_id}" style="left:{bx}px;top:{by}px;width:{bw}px;height:{bh}px;border-radius:{radius};{deco}">'
            f'<img id="{uid}_img" src="{image}" style="width:100%;height:100%;object-fit:cover;object-position:{fx}% {fy}%;transform-origin:{fx}% {fy}%;display:block"/>')
    if frame == "full":
        html += f'<div style="position:absolute;left:0;right:0;bottom:0;height:{int(v.h * 0.42)}px;background:linear-gradient(to top,rgba(0,0,0,.72),rgba(0,0,0,0))"></div>'
    if label:
        lw = v.text_w(label, 40) + 56
        side = "right" if v.dir == "rtl" else "left"
        html += (f'<div style="position:absolute;top:28px;{side}:28px;width:{lw}px;height:62px;border-radius:{"6px" if t and t["shape"]["language"] == "sharp" else "999px"};background:{rgba(v.color("dark"), .66)};'
                 f'display:flex;align-items:center;justify-content:center">{v.wd(f"{uid}_lab", label, 40, "white", False)}</div>')
    html += "</div>"
    js = f"// media {uid}\n"
    ta = round(at + 0.05, 3)
    d = v.sp(0.55)
    if kind == "pop":
        js += f"tl.fromTo('#{w_id}',{{clipPath:'circle(0% at 50% 50%)'}},{{clipPath:'circle(75% at 50% 50%)',duration:{d},ease:{v.ease()}}},{ta});\n"
    elif kind in ("mask", "scatter"):
        js += f"tl.fromTo('#{w_id}',{{clipPath:'inset(100% 0 0 0)'}},{{clipPath:'inset(0 0 0 0)',duration:{d},ease:{v.ease()}}},{ta});\n"
    elif kind == "slide":
        side = "0 0 0 100%" if v.dir == "rtl" else "0 100% 0 0"
        js += f"tl.fromTo('#{w_id}',{{clipPath:'inset({side})'}},{{clipPath:'inset(0 0 0 0)',duration:{d},ease:{v.ease()}}},{ta});\n"
    else:
        js += v.enter(f"#{w_id}", ta, kind)
    js += f"tl.fromTo('#{uid}_img',{{scale:1.0}},{{scale:{zoom},duration:{round(end - at, 3)},ease:'none'}},{round(at, 3)});\n"
    if kind == "slam":
        js += v.cam(ta, 14, 0)
    v.focus = (bx + bw // 2, by + bh // 2)
    snd = {"slam": "hit_m", "pop": "whoosh_s", "mask": "whoosh_s", "scatter": "whoosh_s", "slide": "whoosh_m", "blur": "whoosh_s", "stepped": "click"}.get(kind, "whoosh_s")
    v.ev(ta, "slam" if kind == "slam" else "transition", 2, label=None, sound=snd)
    if caption:
        csz = v.fit(caption, 76, x1 - x0)
        cw = v.text_w(caption, csz) + 6
        cy = y1 - 120 if frame == "full" else min(by + bh + 44, y1 - int(csz * 1.28))
        ccol = "white" if frame == "full" else fg
        cx = (v.w - cw) // 2 if lay in ("center", "stack", "top", "bottom", "diagonal") else (x1 - cw if v.dir == "rtl" else x0)
        html += f'<div class="tl" style="left:{cx}px;top:{cy}px;width:{cw}px">{v.wd(f"{uid}_cap", caption, csz, ccol, False)}</div>'
        js += v.enter(f"#{uid}_cap", ta + v.sp(0.22), "blur")
        v.ev(ta + v.sp(0.22), "pop", 1, label=caption, sound="click")
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))


@component("cutout_parallax", formats=ALL, key=lambda at, end, p: [at + 0.5, (at + end) / 2, end - 0.3])
def cutout_parallax(v, uid, at, end, bg="light", *, cutout, words, backdrop=None, caption=None, overlap=0.25):
    """A subject cut out of its photo (a PNG with transparency) standing in front of giant words, over an optional backdrop. The words sit BEHIND the subject
    and the layers drift at different speeds, which gives depth. words = 1 to 3 short words; cutout and backdrop are paths inside the project.
    The layout is worked out from the safe area: words on top, the subject below overlapping the last word by `overlap` of its height (so every word stays
    readable), the caption under the subject. Make a cut-out from a plain-background photo with scripts/cutout.py."""
    t = v.t
    cp = _need_image(v, cutout)
    if backdrop:
        _need_image(v, backdrop)
    cw0, ch0 = image_size(cp)
    x0, y0, x1, y1 = v.safe()
    fg, pop = _fg(v, bg), _pop(v, bg)
    sgn = -1 if v.dir == "rtl" else 1
    maxw = x1 - x0
    # words first (they are laid out from the top of the safe area), then the subject takes the room that is left, then the caption
    sizes = [v.fit(w, 250, maxw) for w in words]
    words_h = int(sum(sizes) * 1.12)
    ov = int(overlap * sizes[-1] * 1.12)
    cap_room = 130 if caption else 20
    sh = int(min(max((y1 - y0) - words_h + ov - cap_room, 0.25 * v.h), 0.5 * v.h))
    sw = int(sh * cw0 / ch0)
    if sw > int(v.w * 0.92):
        sw = int(v.w * 0.92)
        sh = int(sw * ch0 / cw0)
    sx, sy = (v.w - sw) // 2, y0 + words_h - ov
    wy = y0
    html = ""
    if backdrop:
        html += f'<img id="{uid}_bd" src="{backdrop}" class="tl" style="left:-40px;top:-40px;width:{v.w + 80}px;height:{v.h + 80}px;object-fit:cover"/>'
    for i, w in enumerate(words):
        ww = v.text_w(w, sizes[i]) + 6
        html += f'<div class="tl" id="{uid}_wr{i}" style="left:{(v.w - ww) // 2}px;top:{wy}px;width:{ww}px;z-index:1">{v.wd(f"{uid}_w{i}", w, sizes[i], pop if i == len(words) - 1 else fg, False, attrs="data-layout-allow-occlusion")}</div>'
        wy += int(sizes[i] * 1.12)
    html += f'<div class="tl" id="{uid}_sh" style="left:{sx + sw // 5}px;top:{sy + sh - int(sh * 0.07)}px;width:{int(sw * 0.6)}px;height:{int(sh * 0.08)}px;border-radius:50%;background:rgba(0,0,0,.28);filter:blur(18px);z-index:2"></div>'
    html += f'<img id="{uid}_sub" src="{cutout}" class="tl" style="left:{sx}px;top:{sy}px;width:{sw}px;height:{sh}px;z-index:3"/>'
    js = f"// cutout {uid}\n"
    dur = round(end - at, 3)
    ta = round(at + 0.05, 3)
    for i in range(len(words)):
        js += v.enter(f"#{uid}_w{i}", round(ta + i * 0.18 * (t["motion"]["speed"] if t else 1), 3), idx=i)
        v.ev(ta + i * 0.18, "slam" if (t and t["motion"]["enter"] == "slam") else "pop", 2, label=words[i], sound="hit_m" if (t and t["motion"]["enter"] == "slam") else ENTER_SOUND[t["motion"]["enter"] if t else "rise"])
    v.focus = (sx + sw // 2, sy + sh // 2)
    ts = round(ta + 0.3 + 0.18 * len(words), 3)
    js += f"tl.fromTo('#{uid}_sub',{{y:90,scale:0.86,opacity:0}},{{y:0,scale:1,opacity:1,duration:{v.sp(0.6)},ease:'back.out(1.6)'}},{ts});\n"
    js += f"tl.fromTo('#{uid}_sh',{{opacity:0,scaleX:0.6}},{{opacity:1,scaleX:1,duration:{v.sp(0.5)},ease:'power2.out'}},{ts});\n"
    v.ev(ts, "transition", 2, label=None, sound="whoosh_m")
    v.ev(ts + v.sp(0.55), "notify", 2, label=None, sound="chime")
    # parallax: three layers at three speeds
    for i in range(len(words)):
        js += f"tl.fromTo('#{uid}_wr{i}',{{x:{40 * sgn}}},{{x:{-40 * sgn},duration:{dur},ease:'none'}},{round(at, 3)});\n"
    js += f"tl.fromTo('#{uid}_sub',{{rotation:-1.2}},{{rotation:1.2,duration:{dur},ease:'sine.inOut'}},{round(at, 3)});\n"
    if backdrop:
        js += f"tl.fromTo('#{uid}_bd',{{x:{-22 * sgn},scale:1.0}},{{x:{22 * sgn},scale:1.05,duration:{dur},ease:'none'}},{round(at, 3)});\n"
    if caption:
        csz = v.fit(caption, 76, maxw)
        cw = v.text_w(caption, csz) + 6
        cy = min(y1 - int(csz * 1.28), sy + sh + 24)
        ccol = fg
        html += f'<div class="tl" style="left:{(v.w - cw) // 2}px;top:{cy}px;width:{cw}px;z-index:4">{v.wd(f"{uid}_cap", caption, csz, ccol, False)}</div>'
        js += v.enter(f"#{uid}_cap", ts + v.sp(0.5), "blur")
        v.ev(ts + v.sp(0.5), "pop", 1, label=caption, sound="click")
    _scene(v, uid, at, end, bg, html)
    v.js(js + _finish(v, uid, at, end))
