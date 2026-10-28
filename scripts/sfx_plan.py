"""Turn a video's event timeline into a designed, layered, varied sound plan.

    python scripts/sfx_plan.py <project-dir> [--profile clean|punchy|cinematic|glitchy|soft] [--density 1.0] [--seed 7]

Reads  <project>/timeline.json   (written by whoever authors the composition):
    {"duration_s": 15,
     "vo_segments": [[0.4, 2.1], ...],            # optional: where a voiceover is speaking (SFX are ducked there)
     "events": [{"t": 0.5, "kind": "slam", "intensity": 2, "label": "LET'S"},
                {"t": 5.0, "t_end": 6.5, "kind": "riser"},
                {"t": 7.0, "kind": "pop", "sound": "message_in"},
                {"t": 9.0, "kind": "pop", "sound": "bubble", "note": 3}, ...]}
Writes <project>/sfx_plan.json   (every layer placed: file, start, trim, gain, pitch, pan; for mixdown.py and verify_render.py)
       <project>/sfx_report.json (variety and distribution statistics)

How sound is chosen (this is what separates a designed mix from a row of identical beeps):
  * Sounds come from named POOLS curated by purpose (sfx/pools.json), never from "the first file of a role".
  * An event is a RECIPE: one or several LAYERS (a transient, a sub body, an air whoosh that starts before the hit,
    a sparkle tail). Recipes are chosen by `sound` (what is happening on screen) or, if absent, by `kind` and intensity.
  * No repeats: a pool never returns a file it used in its last few draws.
  * Every hit is varied a little (pitch, level, stereo position), deterministically from --seed.
  * Pitched sounds (chimes, tones, pops) are tuned into the key of the music (audio.json -> music), and an event with
    `note: n` plays the n-th step of that key's pentatonic scale, so repeated UI sounds form a melody instead of a beep.
  * Alignment: each layer's attack lands on the event frame; risers land their peak on t_end.

Event kinds: cut, slam, transition, drop, riser, pop, click, type, glitch, shutter, notify, bass
Semantic sounds (any `sound` value below overrides the kind's default recipe): see RECIPES.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from common import ROOT
from sfx_kit import load

SR_MAX_VOL = 3.98          # HyperFrames limit (+12 dB)
PENT_STEPS_MINOR = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22]
PENT_STEPS_MAJOR = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21]

# kind -> (role used for validation, default recipe by intensity 1..3)
KINDS = {
    "cut": ("impact", {1: "cut_a", 2: "cut_a", 3: "hit_s"}),
    "slam": ("impact", {1: "hit_s", 2: "hit_m", 3: "hit_l"}),
    "transition": ("whoosh", {1: "whoosh_s", 2: "whoosh_m", 3: "whoosh_l"}),
    "drop": ("bass", {1: "drop", 2: "drop", 3: "drop"}),
    "riser": ("riser", {1: "riser", 2: "riser", 3: "riser"}),
    "pop": ("pop", {1: "pop", 2: "pop", 3: "pop"}),
    "click": ("click", {1: "click", 2: "click", 3: "click"}),
    "type": ("typing", {1: "type", 2: "type", 3: "type"}),
    "glitch": ("glitch", {1: "glitch", 2: "glitch", 3: "glitch"}),
    "shutter": ("camera", {1: "pop", 2: "pop", 3: "pop"}),
    "notify": ("notify", {1: "chime", 2: "chime", 3: "chime_big"}),
    "bass": ("bass", {1: "hit_s", 2: "bass_hit", 3: "bass_hit"}),
    "air": ("whoosh", {1: "whoosh_s", 2: "whoosh_s", 3: "whoosh_m"}),     # soft ambience (exhales, stirs): never judged as edit-carrying
}

# layer = (pool, peak dBFS before mixdown levelling, delay vs the event in s (negative = before), pitch, pan, align)
#   pitch: (lo, hi) semitones of random variation | "tune" (snap into the music's key) | "note" (play scale step `note`)
#   pan:   None (centre) | (lo, hi) random | "alt" (alternates left and right per use)
RECIPES = {
    # --- hits
    "hit_s":   [("thump_small", -10, 0, (-3, 0), None, "attack"), ("tick_hit", -17, 0, (-2, 2), None, "attack")],
    "hit_m":   [("snap_hit", -9, 0, (-3, 2), None, "attack"), ("sub_short", -11, 0, (-2, 1), None, "attack")],
    "hit_l":   [("snap_hit", -6, 0, (-2, 1), None, "attack"), ("sub_short", -8, 0, (-3, 0), None, "attack"),
                ("whoosh_short", -16, -0.17, (-2, 2), "alt", "peak"), ("sparkle_hit", -24, 0.02, "tune", None, "attack")],
    "cut_a":   [("thump_small", -13, 0, (-4, 2), None, "attack")],
    "bass_hit": [("sub_big", -5, 0, (-2, 0), None, "attack"), ("snap_hit", -10, 0, (-2, 1), None, "attack")],
    "drop":    [("sub_big", -3, 0, (-1, 0), None, "attack"), ("snap_hit", -6, 0, (-1, 1), None, "attack"),
                ("whoosh_long", -13, -0.28, (-1, 1), None, "peak"), ("sparkle_hit", -17, 0.03, "tune", None, "attack"),
                ("glitch_hit", -22, 0.0, (-2, 2), None, "attack")],
    # --- moves
    "whoosh_s": [("whoosh_short", -11, 0, (-3, 3), "alt", "peak")],
    "whoosh_m": [("whoosh_short", -9, 0, (-2, 2), "alt", "peak"), ("tick_hit", -20, 0.0, (-2, 2), None, "attack")],
    "whoosh_l": [("whoosh_long", -8, 0, (-2, 2), "alt", "peak"), ("sub_short", -18, 0.0, (-3, 0), None, "attack")],
    "suck":    [("whoosh_rev", -10, 0, (-3, 0), None, "peak"), ("sub_short", -19, 0.05, (-5, -2), None, "attack")],
    "riser":   [("riser", -10, 0, (0, 0), None, "peak_end")],
    # --- UI
    "pop":     [("bubble", -12, 0, (-2, 3), (-0.3, 0.3), "attack")],
    "click":   [("tick_hit", -14, 0, (-2, 2), (-0.2, 0.2), "attack")],
    "type":    [("typing", -16, 0, (0, 0), None, "onset")],
    "glitch":  [("glitch_hit", -10, 0, (-2, 2), None, "attack"), ("thump_small", -16, 0, (-3, 0), None, "attack")],
    "chime":   [("chime_ui", -9, 0, "tune", None, "attack")],
    "chime_big": [("win", -8, 0, "tune", None, "attack"), ("sparkle_hit", -18, 0.05, "tune", None, "attack")],
    "message_in":  [("msg_pop", -9, 0, "tune", (0.15, 0.35), "attack"), ("whoosh_short", -22, -0.1, (0, 2), (0.3, 0.5), "peak")],
    "message_out": [("msg_pop", -10, 0, ("note", 2), (-0.35, -0.15), "attack"), ("sparkle_hit", -22, 0.04, "tune", None, "attack")],
    "typing_dot":  [("bubble", -17, 0, "note", (-0.1, 0.1), "attack")],
    "ai_reply":    [("sparkle_hit", -13, 0, "tune", (-0.3, -0.1), "attack"), ("msg_pop", -14, 0.0, "tune", None, "attack")],
    "connect":     [("whoosh_short", -17, 0, (-3, 0), None, "peak"), ("tick_hit", -15, 0.12, ("note", 4), None, "attack")],
    "card_in":     [("whoosh_short", -14, -0.08, (-2, 2), "alt", "peak"), ("bubble", -15, 0.0, "tune", None, "attack")],
    "stage_move":  [("whoosh_short", -15, 0, (-2, 2), "alt", "peak"), ("tick_hit", -13, 0.1, "note", None, "attack")],
    "won":         [("win", -7, 0, "tune", None, "attack"), ("coin", -16, 0.06, (0, 2), None, "attack"), ("sparkle_hit", -19, 0.1, "tune", None, "attack")],
    "send":        [("whoosh_short", -12, -0.05, (1, 4), (0.2, 0.5), "peak"), ("msg_pop", -12, 0.08, "tune", None, "attack")],
    # --- stories
    "wrong":       [("wrong", -12, 0, (-1, 1), None, "attack"), ("thump_small", -14, 0, (-4, 0), None, "attack")],
    "paper":       [("paper", -11, 0, (-2, 2), None, "attack"), ("thump_small", -16, 0.0, (-3, 0), None, "attack")],
    "clock":       [("clock_tick", -11, 0, (-1, 1), None, "attack"), ("clock_tick", -15, 0.25, (-1, 2), None, "attack")],
    "tick_note":   [("tick_hit", -12, 0, "note", (-0.25, 0.25), "attack")],
    "bubble_note": [("bubble", -12, 0, "note", (-0.4, 0.4), "attack")],
    "grow":        [("riser", -12, 0, (2, 4), None, "peak_end"), ("sparkle_hit", -19, 0.0, "tune", None, "attack")],
    "snap_shut":   [("whoosh_long", -10, -0.2, (-1, 1), None, "peak"), ("tick_hit", -11, 0, (-2, 0), None, "attack"), ("sparkle_hit", -22, 0.06, "tune", None, "attack")],
    "logo":        [("sub_big", -5, 0, (-2, 0), None, "attack"), ("logo", -12, 0, (0, 0), None, "attack"), ("snap_hit", -9, 0, (-2, 0), None, "attack"),
                    ("sparkle_hit", -15, 0.05, "tune", None, "attack")],
    "ping":        [("sparkle_hit", -14, 0, "note", (0.0, 0.0), "attack")],
    "brush":       [("whoosh_short", -9, -0.04, (-3, 0), "alt", "peak"), ("paper", -12, 0.0, (-2, 1), None, "attack"), ("thump_small", -16, 0.0, (-4, -1), None, "attack")],
    "scribble":    [("scribble", -13, 0, (-1, 1), None, "onset")],
    "coin_note":   [("coin", -11, 0, "note", (-0.4, 0.4), "attack"), ("thump_small", -19, 0.0, (-3, 0), None, "attack")],
    "heartbeat":   [("sub_short", -9, 0, (-5, -2), None, "attack"), ("thump_small", -15, 0.14, (-6, -3), None, "attack")],
    "exhale":      [("whoosh_long", -15, 0, (-7, -4), None, "peak")],
}

PROFILE_PITCH = {"clean": 0.0, "punchy": 0.0, "cinematic": -1.0, "glitchy": 1.0, "soft": -1.0}
PRIORITY = {"drop": 5, "bass": 4, "slam": 3, "glitch": 2, "cut": 1}
MIN_GAP_S = 0.045   # two layers of the same pool closer than this get merged away


def tune_shift(f0: float | None, clarity: float, key: dict, mode: str, note: int | None) -> float:
    """Semitone shift that moves a pitched sound onto the key (mode 'tune') or onto scale step `note` ('note')."""
    steps = PENT_STEPS_MINOR if key["mode"] == "minor" else PENT_STEPS_MAJOR
    tonic = key["tonic_pc"]
    if f0 and clarity >= 0.75:
        midi = 69 + 12 * math.log2(f0 / 440.0)
        pc = midi % 12
        if mode == "note" and note is not None:
            # move the source to the tonic first (nearest), then up the pentatonic ladder
            d = (tonic - pc + 6) % 12 - 6
            return max(-7, min(14, d + steps[note % len(steps)]))
        pent = key["pentatonic_pcs"]
        best = min(((p - pc + 6) % 12 - 6 for p in pent), key=abs)
        return best if abs(best) <= 3 else 0.0
    # unpitched sound: only the relative melody is possible
    if mode == "note" and note is not None:
        return float(steps[note % len(steps)] - 3)
    return 0.0


class Pools:
    """Draws files from curated pools without repeating recent ones; deterministic for a given seed."""

    def __init__(self, catalog: list[dict], seed: int):
        raw = json.loads((ROOT / "sfx" / "pools.json").read_text())
        self.by_id = {c["id"]: c for c in catalog}
        self.rng = random.Random(seed)
        self.pools: dict[str, list[str]] = {}
        self.dropped: list[str] = []
        rj = ROOT / "sfx" / "rejected.json"          # files someone marked "never use" in the audition page: taste memory that outlives a project
        self.rejected = set(map(str, json.loads(rj.read_text()).get("ids", []))) if rj.exists() else set()
        for name, ids in raw.items():
            if name.startswith("_"):
                continue
            ok = []
            for i in map(str, ids):
                c = self.by_id.get(i)
                if i in self.rejected:
                    self.dropped.append(f"{name}:{i} (rejected)")
                    continue
                if c is None or c.get("foley") or c.get("loud_db", 0) < -30:
                    self.dropped.append(f"{name}:{i}")
                    continue
                ok.append(i)
            self.pools[name] = ok
        self.recent: dict[str, list[str]] = {n: [] for n in self.pools}
        self.used = Counter()

    def draw(self, name: str, avoid: set[str] | None = None) -> dict:
        ids = self.pools[name]
        memory = min(3, max(0, len(ids) - 1))
        recent = self.recent[name][-memory:] if memory else []
        choices = [i for i in ids if i not in recent and (not avoid or i not in avoid)] or [i for i in ids if i not in recent] or ids
        # prefer the least used file so far, then random among ties
        least = min(self.used[(name, i)] for i in choices)
        pick = self.rng.choice([i for i in choices if self.used[(name, i)] == least])
        self.recent[name].append(pick)
        self.used[(name, pick)] += 1
        return self.by_id[pick]


def place_layer(c: dict, align: str, t: float, t_end: float | None, delay: float, db: float, vol_scale: float, pitch_st: float, pan: float | None,
                kind: str, label, event_t: float, strict: bool) -> dict:
    anchor = (t_end if (align == "peak_end" and t_end is not None) else t) + delay
    hit = {"onset": c["onset_s"] + 0.005, "attack": c.get("attack_s", c["peak_s"]), "peak": c["peak_s"], "peak_end": c["peak_s"]}[align]
    start, media_start = anchor - hit, 0.0
    if align == "peak_end" and t_end is not None and t_end > t:
        span = t_end - t
        if hit > span:
            start, media_start = t, hit - span
        else:
            start = max(t, anchor - hit)
    if start < 0:
        media_start, start = -start, 0.0
    avail = c["dur_s"] - media_start
    if align == "onset" and t_end is not None:
        dur = min(avail, max(0.2, t_end - t) + 0.05)
    elif align == "peak_end" and t_end is not None:
        dur = min(avail, (t_end - start) + 0.35)
    else:
        dur = min(avail, c["peak_s"] - media_start + c["tail_s"] + 0.4)
    dur = max(0.05, dur)
    gain = 10 ** ((db - c["loud_db"]) / 20) * vol_scale
    gain = max(0.03, min(SR_MAX_VOL, gain))
    return {"t": round(event_t, 3), "t_end": round(t_end, 3) if t_end is not None else None, "kind": kind, "label": label, "sfx_id": c["id"], "title": c["title"],
            "file": c["file"], "start": round(start, 3), "media_start": round(media_start, 3), "duration": round(dur, 3), "volume": round(gain, 3),
            "pitch_st": round(pitch_st, 2), "pan": round(pan, 2) if pan is not None else 0.0, "hit_at": round(start - media_start + hit, 3), "layer": not strict}


def plan(project: Path, profile: str, density: float, seed: int, swaps: dict | None = None) -> tuple[list[dict], dict]:
    """`swaps` maps a slot ("<event index>.<layer index>", as written in sfx_plan.json) to a catalog id, or to "auto" for another file from the same pool.
    Event indices count the timeline's events sorted by time and kind, so they stay stable while the timeline does."""
    swaps = swaps or {}
    tl = json.loads((project / "timeline.json").read_text())
    catalog = load()
    pools = Pools(catalog, seed)
    rng = random.Random(seed * 7919 + 1)
    vo = tl.get("vo_segments", [])
    key = None
    ajson = project / "audio.json"
    if ajson.exists():
        m = json.loads(ajson.read_text()).get("music")
        if m:
            from music_key import detect
            key = detect(str(project / m["file"]), float(m.get("start", 0)), float(tl.get("duration_s", 20)))
    events = sorted(tl["events"], key=lambda e: (e["t"], e.get("kind", "")))
    dur_s = float(tl.get("duration_s", 0) or 0)
    if dur_s:
        late = [e for e in events if e["t"] < 0 or e["t"] > dur_s - 0.2]
        for e in late:
            print(f"[sfx] WARNING: event '{e.get('label') or e['kind']}' at {e['t']}s is outside or at the very end of the {dur_s:g}s video; check its scene")
    placed: list[dict] = []
    alt = {"v": 1}
    thin = {"n": 0}
    last_t_by_kind: dict[str, float] = {}
    shift_profile = PROFILE_PITCH.get(profile, 0.0)
    for ei, ev in enumerate(events):
        kind = ev["kind"]
        if kind not in KINDS:
            raise SystemExit(f"unknown event kind {kind!r}; use one of {', '.join(KINDS)}")
        if density < 1.0 and kind in ("cut", "click", "pop") and not ev.get("sound"):
            thin["n"] += 1
            if thin["n"] % round(1 / max(density, 0.1)):
                continue
        if ev["t"] - last_t_by_kind.get(kind, -9) < 0.05 and kind not in ("drop", "riser", "type"):
            continue
        last_t_by_kind[kind] = ev["t"]
        inten = int(ev.get("intensity", 2))
        recipe_name = ev.get("sound") or KINDS[kind][1][max(1, min(3, inten))]
        if recipe_name not in RECIPES:
            raise SystemExit(f"unknown sound {recipe_name!r} at t={ev['t']}; known: {', '.join(sorted(RECIPES))}")
        ducked = any(a <= ev["t"] <= b for a, b in vo) and kind not in ("drop", "slam", "riser")
        heavier = [e for e in events if e is not ev and abs(e["t"] - ev["t"]) <= 0.06 and PRIORITY.get(e["kind"], 0) > PRIORITY.get(kind, 0)]
        scale = (0.5 if ducked else 1.0) * (0.5 if heavier else 1.0) * (0.8 + 0.1 * inten)
        t, t_end = float(ev["t"]), (float(ev["t_end"]) if "t_end" in ev else None)
        used_here: set[str] = set()
        for li, (pool, db, delay, pitch, pan, align) in enumerate(RECIPES[recipe_name]):
            if li > 0 and inten == 1 and recipe_name in ("hit_l", "drop"):
                continue
            c = pools.draw(pool, avoid=used_here)
            slot = f"{ei}.{li}"
            want = swaps.get(slot)
            if want == "auto":
                c = pools.draw(pool, avoid=used_here | {c["id"]})
            elif want:
                if str(want) not in pools.by_id:
                    raise SystemExit(f"swap for slot {slot}: '{want}' is not in the sound catalog")
                c = pools.by_id[str(want)]
            used_here.add(c["id"])
            note = ev.get("note")
            if pitch == "tune":
                p = tune_shift(c.get("f0"), c.get("clarity", 0), key, "tune", None) if key else 0.0
            elif pitch == "note" or (isinstance(pitch, tuple) and pitch and pitch[0] == "note"):
                fixed = pitch[1] if isinstance(pitch, tuple) else None
                p = tune_shift(c.get("f0"), c.get("clarity", 0), key, "note", note if note is not None else fixed) if key else float((fixed or note or 0))
            else:
                p = rng.uniform(*pitch)
            p += shift_profile
            if isinstance(pan, tuple):
                pn = rng.uniform(*pan)
            elif pan == "alt":
                alt["v"] *= -1
                pn = 0.35 * alt["v"]
            else:
                pn = None
            jitter = 10 ** (rng.uniform(-1.4, 1.4) / 20)
            # the layer's level is scaled by the event's importance; supporting layers stay below the main one
            item = place_layer(c, align, t, t_end, delay, db, scale * jitter, p, pn, kind, ev.get("label"), t, strict=(li == 0 and not heavier))
            item["sound"] = recipe_name
            item["pool"] = pool
            item["slot"] = slot
            item["event"] = ei
            if want:
                item["swapped"] = True
            placed.append(item)
    placed.sort(key=lambda e: (e["start"], e["sfx_id"]))
    return placed, {"key": key, "pools_dropped": pools.dropped, "used": {f"{k[0]}:{k[1]}": v for k, v in pools.used.items()}}


def report(placed: list[dict], dur: float) -> dict:
    by_pool: dict[str, list[str]] = {}
    for e in placed:
        by_pool.setdefault(e["pool"], []).append(e["sfx_id"])
    streaks = {}
    for pool, ids in by_pool.items():
        best = run = 1
        for a, b in zip(ids, ids[1:]):
            run = run + 1 if a == b else 1
            best = max(best, run)
        streaks[pool] = best
    mains = sorted(e["hit_at"] for e in placed if not e["layer"])
    gaps = [b - a for a, b in zip(mains, mains[1:]) if b - a > 0.02]
    # how much of the timeline has some sound playing
    covered, end_prev = 0.0, 0.0
    for a_, b_ in sorted((e["start"], e["start"] + e["duration"]) for e in placed):
        a_ = max(a_, end_prev)
        if b_ > a_:
            covered += b_ - a_
            end_prev = b_
    return {"entries": len(placed), "events": len(mains), "unique_files": len({e["sfx_id"] for e in placed}),
            "unique_per_pool": {p: len(set(v)) for p, v in by_pool.items()}, "uses_per_pool": {p: len(v) for p, v in by_pool.items()},
            "longest_same_file_streak": max(streaks.values()) if streaks else 0,
            "gap_s": {"min": round(min(gaps), 2) if gaps else None, "median": round(sorted(gaps)[len(gaps) // 2], 2) if gaps else None, "distinct_gaps": len({round(g, 1) for g in gaps})},
            "pitch_varied": sum(1 for e in placed if abs(e["pitch_st"]) > 0.3), "panned": sum(1 for e in placed if abs(e["pan"]) > 0.05),
            "coverage_pct": min(100, round(100 * covered / dur, 0))}


def write(project: Path, placed: list[dict]) -> None:
    out = project / "assets" / "sfx"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    for p in placed:
        src = ROOT / p["file"]
        shutil.copy(src, out / src.name)
    (project / "sfx_plan.json").write_text(json.dumps({"effects": placed}, indent=1))
    old = project / "sfx_audio.html"
    if old.exists():
        old.unlink()                      # the mixed file replaces per-clip tags


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--profile", default="clean", choices=sorted(PROFILE_PITCH))
    ap.add_argument("--density", type=float, default=1.0, help="below 1 thins out cuts, clicks and pops that have no `sound`")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--music", help="(deprecated) music loudness is handled by mixdown.py")
    ap.add_argument("--swaps", help="swaps.json from the audition page (scripts/sfx_audition.py): per-slot choices, and files to never use again")
    a = ap.parse_args()
    project = Path(a.project)
    swaps = {}
    if a.swaps:
        sw = json.loads(Path(a.swaps).read_text())
        swaps = {str(k): v for k, v in sw.get("swaps", {}).items()}
        rej = [str(x) for x in sw.get("reject", [])]
        if rej:
            rj = ROOT / "sfx" / "rejected.json"
            cur = json.loads(rj.read_text()) if rj.exists() else {"ids": [], "note": "files marked never-use in the audition page; sfx_plan skips them in every pool"}
            new = sorted(set(map(str, cur["ids"])) | set(rej))
            rj.write_text(json.dumps({**cur, "ids": new}, indent=1))
            print(f"[sfx] {len(set(rej) - set(map(str, cur['ids'])))} file(s) added to sfx/rejected.json (never used again): {', '.join(rej)}")
        print(f"[sfx] applying {len(swaps)} swap(s)")
    placed, meta = plan(project, a.profile, a.density, a.seed, swaps)
    write(project, placed)
    tl = json.loads((project / "timeline.json").read_text())
    rep = report(placed, float(tl.get("duration_s", 20)))
    rep["key"] = meta["key"]["key"] if meta["key"] else None
    (project / "sfx_report.json").write_text(json.dumps({**rep, "pools_dropped": meta["pools_dropped"]}, indent=1))
    print(f"[sfx] {rep['events']} events -> {rep['entries']} layers, {rep['unique_files']} different files, key {rep['key']}, profile {a.profile}")
    print(f"      longest run of the same file in a pool: {rep['longest_same_file_streak']}; {rep['pitch_varied']} layers pitch-varied, {rep['panned']} panned; "
          f"sound present over {rep['coverage_pct']:.0f}% of the video; {rep['gap_s']['distinct_gaps']} distinct gaps between events")
    for pool, n in sorted(rep["uses_per_pool"].items(), key=lambda kv: -kv[1]):
        print(f"      {pool:13} {n:2} uses, {rep['unique_per_pool'][pool]} different files")
    if meta["pools_dropped"]:
        print("      note: pool entries skipped (missing, foley, or too quiet):", ", ".join(meta["pools_dropped"][:12]))


if __name__ == "__main__":
    main()
