"""The path of a one-take 'hero through stations' video, computed in Python so it can be tested with numbers.

One hero (a ball) falls onto a chain of stations laid out on one big canvas and each station reacts to it: it rides a toggle's knob, rolls along a slider, bounces down a staircase of
notification cards, hops across the keys of a keyboard, presses a button. The camera never cuts: it follows the hero, framing each station while the hero is on it, then pulls out to
show the whole course. Everything here is a pure function of the plan (no state carried between frames), baked at 60 samples a second.

    plan(stations, frame_w, frame_h, pace=1.0, beat=None) -> dict

stations: list of {"kind": "toggle" | "slider" | "stack" | "keys" | "button", ...kind-specific fields}. `beat` (seconds, e.g. the music's period) snaps every contact to the beat grid.
"""
from __future__ import annotations

import math

G = 2600.0           # gravity, px/s^2: constant for the whole video, so every arc looks like the same world
HERO_R = 26.0        # the hero's radius in world px
FPS = 60
STEP = 1 / 240       # the camera is integrated at 240 Hz and sampled at 60
WCAM = 7.5           # the camera spring's speed (critically damped): stiff enough that a fall does not outrun the frame, soft enough that an impact does not jerk it
LEAD = 14            # frames of the hero's own motion the camera looks ahead (0.23 s)

KINDS = ("toggle", "slider", "stack", "keys", "button")


def _flight(p0, p1, T):
    """Position function of a free flight from p0 to p1 in T seconds under gravity: x linear in time, y a parabola."""
    vy0 = (p1[1] - p0[1] - 0.5 * G * T * T) / T
    return lambda u: (p0[0] + (p1[0] - p0[0]) * u / T, p0[1] + vy0 * u + 0.5 * G * u * u), vy0


def _flight_time(p0, p1, pace):
    dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    return max(0.42, min(1.15, 0.42 + 0.00042 * dist)) * pace


def station_geometry(i: int, st: dict, ax: float, ay: float) -> dict:
    """Landing point, the inner pieces after landing, takeoff point, drawing boxes and reactions of one station, in world coordinates."""
    R = HERO_R
    k = st["kind"]
    if k == "toggle":
        L = (ax - 65, ay + 60 - 50 - R)
        inner = [{"kind": "hold", "p0": L, "p1": L, "T": 0.14, "react": "toggle_on"}, {"kind": "roll", "p0": L, "p1": (ax + 65, L[1]), "T": 0.3, "react": "toggle_slide"}]
        box = (ax - 330, ay - 160, ax + 330, ay + 220)
    elif k == "slider":
        L = (ax - 300, ay + 80 - R - 7)
        inner = [{"kind": "hold", "p0": L, "p1": L, "T": 0.1, "react": "slider_start"}, {"kind": "roll", "p0": L, "p1": (ax + 300, L[1]), "T": 1.0, "react": "slider_roll"}]
        box = (ax - 400, ay - 140, ax + 400, ay + 200)
    elif k == "stack":
        n = len(st.get("items", [])) or 3
        xs = [ax - 440 + j * 440 for j in range(n)]
        ys = [ay + j * 150 for j in range(n)]
        top = lambda j: (xs[j], ys[j] - 60 - R)
        L = top(0)
        inner = [{"kind": "hold", "p0": L, "p1": L, "T": 0.06, "react": ("card", 0)}]
        for j in range(1, n):
            inner.append({"kind": "fly", "p0": top(j - 1), "p1": top(j), "T": 0.36, "react": ("card", j)})
        box = (xs[0] - 260, ay - 120, xs[-1] + 260, ys[-1] + 120)
    elif k == "keys":
        word = st.get("word", "go")[:5]
        n = len(word)
        order = [0, 2, 1, 3, 4][:n] if n > 1 else [0]
        kx = lambda s: ax - 270 + s * 135
        ky = ay + 110
        top = lambda s: (kx(s), ky - 48 - R)
        slots = [min(s, 4) for s in order]
        L = top(slots[0])
        inner = [{"kind": "hold", "p0": L, "p1": L, "T": 0.06, "react": ("key", 0, slots[0])}]
        for j in range(1, n):
            inner.append({"kind": "fly", "p0": top(slots[j - 1]), "p1": top(slots[j]), "T": 0.32, "react": ("key", j, slots[j])})
        box = (ax - 400, ay - 150, ax + 400, ay + 230)
    elif k == "button":
        L = (ax, ay + 100 - 60 - R)
        inner = [{"kind": "hold", "p0": L, "p1": L, "T": 0.9, "react": "button_press"}]
        box = (ax - 330, ay - 180, ax + 330, ay + 200)
    else:
        raise ValueError(f"unknown station kind '{k}'")
    X = inner[-1]["p1"]
    return {"landing": L, "inner": inner, "takeoff": X, "box": box, "anchor": (ax, ay + 60)}


def layout(stations: list[dict], frame_w: int, frame_h: int) -> list[tuple[float, float]]:
    """Station anchors: a descending zig-zag, so every fall makes sense from the side."""
    dy = 1000 if frame_h >= frame_w else 760
    zig = [0, 240, -240, 200, -200, 160, -160]
    return [(zig[i % len(zig)], i * dy) for i in range(len(stations))]


def plan(stations: list[dict], frame_w: int, frame_h: int, pace: float = 1.0, beat: float | None = None, payoff: float = 0.9, reveal: float = 2.6, lead_in: float = 0.4) -> dict:
    if not 2 <= len(stations) <= 6:
        raise ValueError("a journey needs 2 to 6 stations")
    anchors = layout(stations, frame_w, frame_h)
    geo = [station_geometry(i, st, ax, ay) for i, (st, (ax, ay)) in enumerate(zip(stations, anchors))]
    pieces: list[dict] = []
    contacts: list[dict] = []
    cur = (geo[0]["landing"][0] - 30, geo[0]["landing"][1] - 620)
    t = lead_in
    snap = (lambda x: math.ceil(x / beat - 1e-9) * beat) if beat else (lambda x: x)
    for i, g in enumerate(geo):
        T = _flight_time(cur, g["landing"], pace)
        T = snap(t + T) - t                                   # land on a beat
        fn, _ = _flight(cur, g["landing"], T)
        pieces.append({"kind": "fly", "t0": t, "t1": t + T, "fn": fn, "station": i, "mode": "fall"})
        t += T
        contacts.append({"t": t, "station": i, "what": "land", "kind": stations[i]["kind"], "p": g["landing"]})
        for pc in g["inner"]:
            T2 = pc["T"] * pace
            if pc["kind"] == "fly":
                T2 = snap(t + T2) - t
                fn2, _ = _flight(pc["p0"], pc["p1"], T2)
                pieces.append({"kind": "fly", "t0": t, "t1": t + T2, "fn": fn2, "station": i, "mode": "interact"})
            elif pc["kind"] == "roll":
                p0, p1 = pc["p0"], pc["p1"]
                pieces.append({"kind": "roll", "t0": t, "t1": t + T2, "fn": (lambda u, p0=p0, p1=p1, T2=T2: ((p0[0] + (p1[0] - p0[0]) * (lambda x: x * x * (3 - 2 * x))(min(1, u / T2)), p0[1]))),
                               "station": i, "mode": "interact"})
            else:
                p0 = pc["p0"]
                pieces.append({"kind": "hold", "t0": t, "t1": t + T2, "fn": (lambda u, p0=p0: p0), "station": i, "mode": "interact"})
            react = pc.get("react")
            if react is not None:
                contacts.append({"t": t + (T2 if pc["kind"] == "fly" else 0.0), "station": i, "what": react, "kind": stations[i]["kind"], "p": pc["p1"] if pc["kind"] == "fly" else pc["p0"],
                                 "t_end": t + T2})
            t += T2
        cur = g["takeoff"]
        if i < len(geo) - 1:
            pass
    t_last = t
    # the last station keeps the hero: a payoff hold, then the pull-out to show the whole course
    t_reveal = t_last + payoff
    t_end = t_reveal + reveal
    xs = [b for g in geo for b in (g["box"][0], g["box"][2])]
    ys = [b for g in geo for b in (g["box"][1], g["box"][3])]
    bbox = (min(xs) - 200, min(ys) - 300, max(xs) + 200, max(ys) + 200)
    k = frame_w / 1080 if frame_h >= frame_w else frame_h / 1080 * 1.15
    # vertical frames: the action is framed on the middle of the safe band (clear of the Reels interface: top 11.5 percent, bottom 22 percent), not of the whole frame
    anchor_y = (0.115 + 0.78) / 2 if frame_h > frame_w else 0.5
    band_h = (0.78 - 0.115) * frame_h if frame_h > frame_w else frame_h
    s_fit = min(frame_w * 0.94 / (bbox[2] - bbox[0]), band_h / (bbox[3] - bbox[1])) * 0.92
    n = int(math.ceil(t_end * FPS)) + 1
    for g in geo:                                                  # each station is framed to fit its own width (a staircase of cards is wider than a toggle)
        g["zoom"] = min(0.95 * k, 0.9 * frame_w / (g["box"][2] - g["box"][0]))
    t_in = [next(p["t0"] for p in pieces if p["station"] == i and p["kind"] == "fly") for i in range(len(geo))]
    # a station is lit from the moment the hero starts flying to it until the hero has landed on the NEXT one (so what it showed can still be read while the hero travels on)
    land_t = [next(c["t"] for c in contacts if c["station"] == i and c["what"] == "land") for i in range(len(geo))]
    windows = [(0.0 if i == 0 else t_in[i], land_t[i + 1] if i + 1 < len(geo) else None) for i in range(len(geo))]
    hero = _sample_hero(pieces, contacts, n, geo)
    cam = _bake_camera(pieces, geo, hero, n, k, s_fit, bbox, t_last, t_reveal, frame_w, frame_h)
    return {"anchors": anchors, "geo": geo, "pieces": pieces, "contacts": contacts, "t_land_last": t_last, "t_reveal": t_reveal, "needed": t_end, "bbox": bbox, "s_fit": s_fit,
            "hero": hero, "cam": cam, "k": k, "n": n, "anchor_y": anchor_y, "windows": windows}


def _piece_at(pieces: list[dict], t: float) -> dict:
    for p in pieces:
        if t < p["t1"]:
            return p
    return pieces[-1]


def _sample_hero(pieces, contacts, n, geo):
    """Per frame: x, y, scale x, scale y, rotation (degrees). Squash on landing, stretch in flight, a rolling spin on rolls."""
    out = []
    land_t = [c["t"] for c in contacts if c["what"] == "land" or isinstance(c["what"], tuple)]
    spin = 0.0
    last_x = None
    for f in range(n):
        t = f / FPS
        p = _piece_at(pieces, t)
        u = max(0.0, min(t, p["t1"]) - p["t0"])
        x, y = p["fn"](u) if t >= p["t0"] else p["fn"](0.0)
        sx = sy = 1.0
        if p["kind"] == "fly" and t >= p["t0"]:
            T = p["t1"] - p["t0"]
            vy0 = None
            # speed from a small finite difference of the path
            x2, y2 = p["fn"](min(u + 0.01, T))
            sp_ = math.hypot(x2 - x, y2 - y) / 0.01
            s = min(sp_ / 1800, 1.0)
            sy, sx = 1 + 0.14 * s, 1 - 0.09 * s
        dt = min((t - lt for lt in land_t if 0 <= t - lt < 0.14), default=None)
        if dt is not None:
            q = math.exp(-dt / 0.045)
            sx, sy = 1 + 0.28 * q, 1 - 0.26 * q
        if p["kind"] == "roll" and last_x is not None:
            spin += (x - last_x) / HERO_R * 180 / math.pi
        last_x = x
        out.append((round(x, 1), round(y, 1), round(sx, 3), round(sy, 3), round(spin, 1)))
    return out


def hero_boost(pl: dict) -> list[float]:
    """The hero is scaled up during the pull-out so it stays the most visible thing on screen (at least about 28 px across)."""
    boost = max(1.0, 28.0 / (2 * HERO_R * pl["s_fit"]))
    out = []
    for f in range(pl["n"]):
        u = max(0.0, min(1.0, (f / FPS - pl["t_reveal"]) / 0.8))
        out.append(round(1 + (boost - 1) * u * u * (3 - 2 * u), 3))
    return out


def _bake_camera(pieces, geo, hero, n, k, s_fit, bbox, t_last, t_reveal, fw, fh):
    """Camera x, y (the world point at the centre of the frame), scale and tilt, per frame. Target = a blend of the hero (plus a lead of a quarter of a second) and the current station's
    anchor, smoothed by a critically damped spring (w = WCAM) integrated at 240 Hz: it never jerks on an impact. Weights: 0.7 on the anchor during an interaction, 0.04 during a fall (the hero leads), 0.85 on the
    payoff hold. At the reveal the target becomes the whole course (scale s_fit) with a slight 3D tilt."""
    w = WCAM
    cx_, cy_ = geo[0]["anchor"]
    pos = [cx_, cy_, geo[0]["zoom"]]
    vel = [0.0, 0.0, 0.0]
    out = []
    steps = int(round(1 / (FPS * STEP)))
    bc = ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
    for f in range(n):
        for _ in range(steps):
            t = f / FPS + _ * STEP
            fi = min(n - 1, int(t * FPS))
            hx, hy = hero[fi][0], hero[fi][1]
            hx2, hy2 = hero[min(n - 1, fi + LEAD)][0], hero[min(n - 1, fi + LEAD)][1]
            lead = (hx2, hy2)                                                  # where the hero will be in a quarter of a second
            p = _piece_at(pieces, t)
            ax, ay = geo[p["station"]]["anchor"]
            if t >= t_reveal:
                rv = min(1.0, (t - t_reveal) / 0.5)
                rv = rv * rv * (3 - 2 * rv)
                tg = [bc[0] * rv + (ax * 0.85 + lead[0] * 0.15) * (1 - rv), bc[1] * rv + (ay * 0.85 + lead[1] * 0.15) * (1 - rv), s_fit * rv + geo[-1]["zoom"] * (1 - rv)]
            else:
                zi = geo[p["station"]]["zoom"]
                zn = geo[min(p["station"] + 1, len(geo) - 1)]["zoom"]
                if t >= t_last:
                    wa, s = 0.85, zi
                elif p["mode"] == "interact":
                    wa, s = 0.7, zi
                else:
                    wa, s = 0.04, min(0.72 * k, zi, zn)
                tg = [ax * wa + lead[0] * (1 - wa), ay * wa + lead[1] * (1 - wa), s]
            for d in range(3):
                acc = w * w * (tg[d] - pos[d]) - 2 * w * vel[d]
                vel[d] += acc * STEP
                pos[d] += vel[d] * STEP
        tt = f / FPS
        tilt = 0.0
        if tt >= t_reveal + 0.2:
            u = min(1.0, (tt - t_reveal - 0.2) / 1.4)
            tilt = 18.0 * u * u * (3 - 2 * u)
        out.append((round(pos[0], 1), round(pos[1], 1), round(pos[2], 4), round(tilt, 2)))
    return out


def framing_report(pl: dict, frame_w: int, frame_h: int) -> dict:
    """How well the camera keeps the hero in frame: the share of the following part (before the reveal) where the hero is within the middle half and the middle two thirds of the frame."""
    n_follow = int(pl["t_reveal"] * FPS)
    in_half = in_two_thirds = 0
    worst = 0.0
    for f in range(n_follow):
        if f < 12:                                    # the first 0.2 s is the hero falling into view from above the frame
            continue
        hx, hy = pl["hero"][f][0], pl["hero"][f][1]
        cx, cy, s, _ = pl["cam"][f]
        dx, dy = abs(hx - cx) * s / frame_w, abs(hy - cy) * s / frame_h
        in_half += dx <= 0.25 and dy <= 0.25
        in_two_thirds += dx <= 1 / 3 and dy <= 1 / 3
        worst = max(worst, dx * 2, dy * 2)
    n_follow -= 12
    return {"samples": n_follow, "middle_half": in_half / n_follow, "middle_two_thirds": in_two_thirds / n_follow, "worst_fraction_of_half_frame": round(worst, 2)}
