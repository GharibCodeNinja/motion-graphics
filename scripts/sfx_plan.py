"""Turn a video's event timeline into placed sound effects.

    python scripts/sfx_plan.py <project-dir> [--profile clean|punchy|cinematic|glitchy|soft] [--density 1.0]

Reads  <project>/timeline.json   (written by whoever authors the composition):
    {"duration_s": 15,
     "vo_segments": [[0.4, 2.1], ...],            # optional: where a voiceover is speaking (SFX are ducked there)
     "events": [{"t": 0.5, "kind": "slam", "intensity": 2, "label": "LET'S"},
                {"t": 5.0, "t_end": 6.5, "kind": "riser"},
                {"t": 6.5, "kind": "drop", "intensity": 3}, ...]}
Writes <project>/sfx_plan.json   (what was placed, for review and for verify_render.py)
       <project>/sfx_audio.html  (<audio> tags to paste into the composition)
       <project>/assets/sfx/     (the audio files used)

Alignment: every effect is shifted so its loudest transient (peak_s) lands exactly on the event time; risers
land their peak on t_end; clicks and pops land on their onset. If that would start before 0 s, the head of
the file is trimmed with data-media-start. Volumes are normalised per file so one loud file never dominates.

Event kinds: cut, slam, transition, drop, riser, pop, click, type, glitch, shutter, notify, bass

Choice of sound: sfx/curated.json lists hand-picked files per kind (best first); the planner takes the first ones
whose length fits, alternating between the top two so repeated events do not sound copy-pasted. Only if a kind has
no curated file does it fall back to a scored search of the whole role.

Mix: pass --music <file> --music-start <s> --music-duration <s> to measure the music and get a recommended
data-volume that sits it about 3 dB under the effects (written to mix.json and printed).
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
from pathlib import Path

import subprocess

from common import ROOT
from sfx_kit import load

# kind -> role, wanted duration range (s), max tail after the peak (s), target peak level (dBFS), base volume, align on
KINDS = {
    "cut": dict(role="impact", dur=(0.1, 0.9), tail=(0, 0.35), db=-9, vol=0.55, align="attack"),
    "slam": dict(role="impact", dur=(0.2, 1.6), tail=(0.05, 0.9), db=-4, vol=0.9, align="attack"),
    "transition": dict(role="whoosh", dur=(0.4, 2.6), tail=(0, 0.9), db=-8, vol=0.8, align="peak"),
    "drop": dict(role="bass", dur=(1.0, 6.0), tail=(0.4, 3.0), db=-2, vol=1.0, align="attack"),
    "riser": dict(role="riser", dur=(1.0, 8.0), tail=(0, 1.0), db=-9, vol=0.8, align="peak_end"),
    "pop": dict(role="pop", dur=(0.05, 0.9), tail=(0, 0.5), db=-9, vol=0.7, align="attack"),
    "click": dict(role="click", dur=(0.05, 0.8), tail=(0, 0.4), db=-10, vol=0.6, align="attack"),
    "type": dict(role="typing", dur=(0.1, 4.0), tail=(0, 0.3), db=-14, vol=0.5, align="onset"),
    "glitch": dict(role="glitch", dur=(0.1, 1.5), tail=(0, 0.8), db=-8, vol=0.7, align="attack"),
    "shutter": dict(role="camera", dur=(0.1, 1.5), tail=(0, 0.8), db=-8, vol=0.7, align="attack"),
    "notify": dict(role="notify", dur=(0.3, 2.5), tail=(0.1, 1.5), db=-9, vol=0.7, align="attack"),
    "bass": dict(role="bass", dur=(0.4, 3.0), tail=(0.2, 2.0), db=-3, vol=0.95, align="attack"),
}
# how profiles bias the choice: preferred brightness (Hz) and a tail multiplier
PROFILES = {
    "clean": dict(bright=(1500, 4500), tail=1.0),
    "punchy": dict(bright=(2500, 6000), tail=0.7),
    "cinematic": dict(bright=(500, 2500), tail=1.6),
    "glitchy": dict(bright=(3500, 8000), tail=0.8),
    "soft": dict(bright=(400, 2000), tail=1.0),
}
PRIORITY = {"drop": 5, "bass": 4, "slam": 3, "glitch": 2, "cut": 1}  # for layering at the same instant
MIN_GAP = {"impact": 0.10, "whoosh": 0.25, "pop": 0.06, "click": 0.05, "bass": 0.5, "riser": 0.5}  # same-role spacing (s)
MAX_VOL = 3.98  # HyperFrames limit (+12 dB)


def curated(kind: str, catalog: list[dict]) -> list[dict]:
    path = ROOT / "sfx" / "curated.json"
    if not path.exists():
        return []
    ids = [str(i) for i in json.loads(path.read_text()).get(kind, [])]
    by_id = {c["id"]: c for c in catalog}
    spec = KINDS[kind]
    out = [by_id[i] for i in ids if i in by_id]
    return [c for c in out if spec["dur"][0] <= c["dur_s"] <= spec["dur"][1] + (3.0 if kind in ("type", "riser", "drop") else 0) + 4.0]


def pick(kind: str, profile: str, rank: int, catalog: list[dict]) -> dict:
    spec, prof = KINDS[kind], PROFILES[profile]
    good = curated(kind, catalog)
    if good:
        return good[: 2][rank % min(2, len(good))] if kind not in ("drop", "riser") else good[0]
    lo_b, hi_b = prof["bright"]
    cands = []
    for c in catalog:
        if c["role"] != spec["role"]:
            continue
        if not (spec["dur"][0] <= c["dur_s"] <= spec["dur"][1] + (3.0 if kind in ("type", "riser", "drop") else 0)):
            continue
        tail_after = c["tail_s"]
        if not (spec["tail"][0] <= tail_after <= spec["tail"][1] * prof["tail"] + 0.15):
            continue
        if c["loud_db"] < -30:
            continue
        mid = (lo_b + hi_b) / 2
        score = -abs(math.log(max(c["bright"], 100) / mid)) * 2.0
        if lo_b <= c["bright"] <= hi_b:
            score += 1.0
        score -= abs(c["onset_s"]) * 1.5            # prefer files that start right away (less trimming)
        score -= max(0.0, c["dur_s"] - (spec["dur"][1])) * 0.3
        cands.append((score, c["id"], c))
    if not cands:  # relax: any file of the role
        cands = [(-abs(c["dur_s"] - sum(spec["dur"]) / 2), c["id"], c) for c in catalog if c["role"] == spec["role"] and c["loud_db"] > -30]
    cands.sort(key=lambda t: (-t[0], t[1]))
    top = [c for _, _, c in cands[:3]]
    return top[rank % len(top)]


def place(ev: dict, c: dict, kind: str, vol_scale: float) -> dict:
    spec = KINDS[kind]
    t = float(ev["t"])
    t_end = float(ev.get("t_end", t))
    anchor = t_end if kind == "riser" else t
    hit = {"onset": c["onset_s"] + 0.005, "attack": c.get("attack_s", c["peak_s"]), "peak": c["peak_s"], "peak_end": c["peak_s"]}[spec["align"]]
    start = anchor - hit
    media_start = 0.0
    if kind == "riser" and t_end > t:
        span = t_end - t
        if hit > span:                       # the file builds for longer than the window: use only its last `span` seconds before the peak
            start, media_start = t, hit - span
        else:
            start = max(t, anchor - hit)
    if start < 0:
        media_start = -start
        start = 0.0
    avail = c["dur_s"] - media_start
    if kind == "type":
        want = max(0.2, t_end - t)
        dur = min(avail, want + 0.05)
    elif kind == "riser":
        dur = min(avail, (t_end - start) + 0.35)
    else:
        dur = min(avail, c["peak_s"] - media_start + c["tail_s"] + 0.4)
    dur = max(0.05, dur)
    gain = 10 ** ((spec["db"] - c["loud_db"]) / 20)
    vol = max(0.05, min(MAX_VOL, spec["vol"] * gain * vol_scale * (0.75 + 0.25 * int(ev.get("intensity", 2)) / 2)))
    return {"t": round(t, 3), "t_end": round(t_end, 3) if "t_end" in ev else None, "kind": kind, "label": ev.get("label"), "sfx_id": c["id"], "title": c["title"],
            "file": c["file"], "start": round(start, 3), "media_start": round(media_start, 3), "duration": round(dur, 3),
            "volume": round(vol, 3), "hit_at": round(start - media_start + hit, 3)}


def plan(project: Path, profile: str, density: float) -> list[dict]:
    tl = json.loads((project / "timeline.json").read_text())
    catalog = load()
    vo = tl.get("vo_segments", [])
    events = sorted(tl["events"], key=lambda e: (e["t"], e.get("kind", "")))
    placed, last_by_role, counters = [], {}, {}
    for ev in events:
        kind = ev["kind"]
        if kind not in KINDS:
            raise SystemExit(f"unknown event kind {kind!r}; use one of {', '.join(KINDS)}")
        role = KINDS[kind]["role"]
        if density < 1.0 and kind in ("cut", "click", "pop") and (counters.get("_n", 0) % round(1 / max(density, 0.1))):
            counters["_n"] = counters.get("_n", 0) + 1
            continue
        if kind in ("cut", "click", "pop"):
            counters["_n"] = counters.get("_n", 0) + 1
        if ev["t"] - last_by_role.get(role, -9) < MIN_GAP.get(role, 0.0) and kind not in ("drop", "riser"):
            continue
        last_by_role[role] = ev["t"]
        n = counters.get(kind, 0)
        counters[kind] = n + 1
        c = pick(kind, profile, n % 2 if kind not in ("drop", "riser") else 0, catalog)
        ducked = any(a <= ev["t"] <= b for a, b in vo) and kind not in ("drop", "slam", "riser")
        # layering: when a heavier event lands within 60 ms, this one is a supporting layer and plays 6 dB lower
        heavier = [e for e in events if e is not ev and abs(e["t"] - ev["t"]) <= 0.06 and PRIORITY.get(e["kind"], 0) > PRIORITY.get(kind, 0)]
        item = place(ev, c, kind, (0.5 if ducked else 1.0) * (0.5 if heavier else 1.0))
        item["layer"] = bool(heavier)            # a supporting layer under a heavier hit at the same instant
        placed.append(item)
    return placed


def write(project: Path, placed: list[dict]) -> None:
    out = project / "assets" / "sfx"
    out.mkdir(parents=True, exist_ok=True)
    tags = []
    for i, p in enumerate(placed):
        src = ROOT / p["file"]
        shutil.copy(src, out / src.name)
        tags.append(
            f'<audio id="sfx{i}" class="sfx" src="assets/sfx/{src.name}" data-start="{p["start"]}" data-duration="{p["duration"]}" '
            f'data-media-start="{p["media_start"]}" data-volume="{p["volume"]}" data-track-index="{20 + i % 6}"></audio>  '
            f'<!-- {p["kind"]} @ {p["t"]}s: {p["title"]} -->')
    (project / "sfx_audio.html").write_text("\n".join(tags) + "\n")
    (project / "sfx_plan.json").write_text(json.dumps({"effects": placed}, indent=1))


def music_volume(path: str, start: float, dur: float, target_lufs: float = -17.0) -> dict:
    """Measure the part of the music that will be used and return the data-volume that puts it at target_lufs."""
    r = subprocess.run(["ffmpeg", "-nostats", "-ss", str(start), "-t", str(dur), "-i", path, "-filter_complex", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    import re as _re
    m = _re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    if not m:
        return {"error": "could not measure"}
    lufs = float(m[-1])
    vol = max(0.05, min(MAX_VOL, 10 ** ((target_lufs - lufs) / 20)))
    return {"track_lufs": lufs, "target_lufs": target_lufs, "music_volume": round(vol, 3)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--music", help="music file to measure")
    ap.add_argument("--music-start", type=float, default=0.0)
    ap.add_argument("--music-duration", type=float, default=15.0)
    ap.add_argument("--profile", default="clean", choices=sorted(PROFILES))
    ap.add_argument("--density", type=float, default=1.0, help="below 1 thins out cuts, clicks and pops")
    a = ap.parse_args()
    project = Path(a.project)
    placed = plan(project, a.profile, a.density)
    write(project, placed)
    if a.music:
        mix = music_volume(a.music, a.music_start, a.music_duration)
        (project / "mix.json").write_text(json.dumps(mix, indent=1))
        print("[mix]", mix)
    from collections import Counter
    print(f"[sfx] placed {len(placed)} effects ({dict(Counter(p['kind'] for p in placed))}) profile={a.profile}")
    for p in placed[:40]:
        print(f"  {p['t']:6.2f}s {p['kind']:10} {p['title'][:36]:36} start {p['start']:5.2f} trim {p['media_start']:4.2f} vol {p['volume']:.2f}")


if __name__ == "__main__":
    main()
