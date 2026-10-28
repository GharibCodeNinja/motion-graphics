"""Automatic frame QA for a HyperFrames project: catches what the framework's own check does not.

    python scripts/frame_qa.py <project-dir> [--platform reels|none] [--fps 25] [--strict]

The composition is opened in headless Chrome, its timeline is sought to 25 moments per second, and the position of every
piece of text is recorded (only clips that are on screen at that moment count, like in the player). Then:

  ERROR  text cut off by the frame           readable text leaves the canvas for 0.2 s or more
  ERROR  text collides with other text       two readable texts overlap by a quarter of the smaller one for 0.2 s or more
  ERROR  a sound cue has no picture          a timeline.json event whose `label` is on-screen text, but that text is not visible
                                             around the event's time (the bug that once put a phrase on the next scene)
  ERROR  a sound cue outside every scene     an event time with no scene on screen, or after the video ends
  WARN   text in the platform UI zone        for Reels / TikTok: readable text under the caption and button area for 0.4 s or more
  WARN   text too close to the edge          within 24 px of an edge for 0.5 s or more
  WARN   text on screen too briefly          shorter than 0.5 s + 0.3 s per word (x0.85)
  WARN   blank first frame                   no readable text at 0 s (the thumbnail)
  INFO   short transients                    overshoot during a 0.1 s slam is normal and only counted

Opt-outs inside a composition: data-layout-ignore (decoration such as mirror echoes) and data-qa-bleed (text that is meant to
bleed off the frame, e.g. giant cropped type). Exit status 1 when there is an error (or any warning with --strict).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from common import ROOT

PLATFORMS = {                       # fractions of the canvas that the app draws over (9:16 only)
    "reels": {"top": 0.115, "bottom": 0.22, "right": 0.1},
    "none": None,
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))          # drops Arabic marks (shadda, fatha...) and accents
    s = s.replace("ـ", "")                                         # tatweel
    return re.sub(r"[\W_]+", "", s.lower())


def runs(flags: list[bool], times: list[float]) -> list[tuple[float, float]]:
    out, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = times[i]
        if (not f or i == len(flags) - 1) and start is not None:
            end = times[i] if not f else times[i] + 1 / 25
            out.append((start, end))
            start = None
    return out


def analyse(data: dict, events: list[dict], platform: str, slop: float = 2.0, region: list[int] | None = None) -> list[dict]:
    W, H, DUR = data["info"]["w"], data["info"]["h"], data["info"]["dur"]
    fps = data["fps"]
    scale = W / 1080
    samples = data["samples"]
    times = [s["t"] for s in samples]
    issues: list[dict] = []

    def add(sev, kind, msg, t0=None, t1=None):
        issues.append({"severity": sev, "kind": kind, "message": msg, "t0": t0, "t1": t1})

    # tracks: one per (element id, text)
    tracks: dict[str, list] = {}
    for si, s in enumerate(samples):
        for it in s["items"]:
            tracks.setdefault(f'{it["id"]}|{it["text"]}', [None] * len(samples))[si] = it
    readable = lambda it: it is not None and it["fs"] >= 28 * scale and it["op"] >= 0.5

    zone = PLATFORMS.get(platform) if H > W else None
    run_list: list[tuple] = []
    for key, seq in tracks.items():
        text = key.split("|", 1)[1]
        bleed = any(it and it["bleed"] for it in seq)
        # 1 cut off by the frame
        if not bleed:
            out = [bool(readable(it) and (it["x"] < -slop or it["x"] + it["w"] > W + slop or it["y"] < -slop or it["y"] + it["h"] > H + slop)) for it in seq]
            for a, b in runs(out, times):
                if b - a >= 0.2:
                    worst = max((i for i in seq if i and readable(i)), key=lambda i: max(-i["x"], i["x"] + i["w"] - W, -i["y"], i["y"] + i["h"] - H))
                    where = []
                    if worst["x"] < -slop: where.append(f'{-worst["x"]:.0f} px past the left edge')
                    if worst["x"] + worst["w"] > W + slop: where.append(f'{worst["x"] + worst["w"] - W:.0f} px past the right edge')
                    if worst["y"] < -slop: where.append(f'{-worst["y"]:.0f} px above the top')
                    if worst["y"] + worst["h"] > H + slop: where.append(f'{worst["y"] + worst["h"] - H:.0f} px below the bottom')
                    add("error", "cut-off", f'"{text[:40]}" is {" and ".join(where)} from {a:.2f}s to {b:.2f}s', a, b)
            near = [bool(readable(it) and not (it["x"] < -slop or it["x"] + it["w"] > W + slop) and (it["x"] < 24 * scale or it["x"] + it["w"] > W - 24 * scale)) for it in seq]
            for a, b in runs(near, times):
                if b - a >= 0.5:
                    add("warn", "edge", f'"{text[:40]}" is within 24 px of the frame edge from {a:.2f}s to {b:.2f}s', a, b)
        # 1b footage mode: text must stay inside the region the plan gave the clip (the rest of the frame is the speaker's)
        if region:
            rx0, ry0, rx1, ry1 = region[0] - 28 - slop, region[1] - 28 - slop, region[2] + 28 + slop, region[3] + 28 + slop
            outside = [bool(readable(it) and not bleed and (it["x"] < rx0 or it["x"] + it["w"] > rx1 or it["y"] < ry0 or it["y"] + it["h"] > ry1)) for it in seq]
            for a, b in runs(outside, times):
                if b - a >= 0.2:
                    worst = max((i for i in seq if i and readable(i)), key=lambda i: max(rx0 - i["x"], i["x"] + i["w"] - rx1, ry0 - i["y"], i["y"] + i["h"] - ry1))
                    over = max(rx0 - worst["x"], worst["x"] + worst["w"] - rx1, ry0 - worst["y"], worst["y"] + worst["h"] - ry1)
                    add("error", "outside-region", f'"{text[:40]}" is {over:.0f} px outside the region this clip may use ({region}) from {a:.2f}s to {b:.2f}s: the region is too small for this component, '
                        f'use a bigger region or a component with less on screen', a, b)
        # 2 platform UI zone
        if zone:
            def in_zone(it):
                if not readable(it):
                    return False
                area = it["w"] * it["h"]
                regions = [(0, 0, W, zone["top"] * H), (0, H - zone["bottom"] * H, W, H), (W - zone["right"] * W, 0, W, H)]
                inter = 0.0
                for x0, y0, x1, y1 in regions:
                    iw = max(0.0, min(it["x"] + it["w"], x1) - max(it["x"], x0))
                    ih = max(0.0, min(it["y"] + it["h"], y1) - max(it["y"], y0))
                    inter = max(inter, iw * ih)
                return inter / max(area, 1) >= 0.5
            for a, b in runs([in_zone(it) for it in seq], times):
                if b - a >= 0.4:
                    add("warn", "platform-zone", f'"{text[:40]}" sits under the {platform} interface (top {zone["top"]:.0%}, bottom {zone["bottom"]:.0%}, right {zone["right"]:.0%}) from {a:.2f}s to {b:.2f}s', a, b)
        # 3 read time (judged per phrase below)
        if len(norm(text)) >= 3:
            for a, b in runs([bool(readable(it)) for it in seq], times)[:1]:        # only the first appearance is a first read
                ref = next(it for it in seq if it)
                run_list.append((a, b, text, max(1, len(text.split())), round(ref["fs"]), ref["clip"]))

    # 3 read time: words that appear together and leave together are one phrase
    phrases: list[list[tuple]] = []
    for r in sorted(run_list):
        for ph in phrases:
            if abs(r[0] - ph[0][0]) <= 0.15 and abs(r[1] - ph[0][1]) <= 0.2 and r[5] == ph[0][5] and 0.8 <= r[4] / max(ph[0][4], 1) <= 1.25:
                ph.append(r)
                break
        else:
            phrases.append([r])
    for ph in phrases:
        a = min(r[0] for r in ph)
        b = max(r[1] for r in ph)
        words = sum(r[3] for r in ph)
        floor = (0.5 + 0.3 * words) * 0.85
        if b < DUR - 0.2 and a > 0.05 and b - a < floor - 0.06:           # runs cut by the start or the end of the video are not judged
            label = " ".join(r[2] for r in sorted(ph, key=lambda r: -r[3]))[:44]
            add("warn", "read-time", f'"{label}" is on screen {b - a:.2f}s ({a:.2f}s to {b:.2f}s); about {floor:.2f}s is needed to read {words} word(s)', a, b)

    # 4 overlaps between readable texts
    keys = list(tracks)
    overlap_runs: dict[tuple[str, str], list[bool]] = {}
    for si in range(len(samples)):
        live = [(k, tracks[k][si]) for k in keys if tracks[k][si] is not None and tracks[k][si]["op"] >= 0.6 and readable(tracks[k][si])]
        for i in range(len(live)):
            for j in range(i + 1, len(live)):
                (ka, a), (kb, b) = live[i], live[j]
                # the text box is taller than the visible letters (line spacing, accents): compare the middle 70 percent
                ay0, ay1, by0, by1 = a["y"] + 0.15 * a["h"], a["y"] + 0.85 * a["h"], b["y"] + 0.15 * b["h"], b["y"] + 0.85 * b["h"]
                iw = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
                ih = min(ay1, by1) - max(ay0, by0)
                if iw > 0 and ih > 0 and iw * ih >= 0.25 * min(a["w"] * 0.7 * a["h"], b["w"] * 0.7 * b["h"]):
                    overlap_runs.setdefault((ka, kb), [False] * len(samples))[si] = True
    for (ka, kb), flags in overlap_runs.items():
        for a, b in runs(flags, times):
            if b - a >= 0.2:
                add("error", "overlap", f'"{ka.split("|", 1)[1][:30]}" and "{kb.split("|", 1)[1][:30]}" overlap from {a:.2f}s to {b:.2f}s', a, b)

    # 5 first frame
    if not any(readable(it) for it in samples[0]["items"]):
        add("warn", "first-frame", "no readable text at 0 s: the thumbnail will be empty", 0, 0)

    # 6 sound cues versus the picture
    for e in events:
        t = e["t"]
        if t < 0 or t > DUR:
            add("error", "event-range", f'sound cue "{e.get("label") or e["kind"]}" at {t:.2f}s is outside the {DUR:.2f}s video', t, t)
            continue
        si = min(range(len(times)), key=lambda i: abs(times[i] - t))
        if not samples[si]["scenes"]:
            add("error", "event-scene", f'sound cue "{e.get("label") or e["kind"]}" at {t:.2f}s has no scene on screen', t, t)
        label = e.get("label")
        if not label or len(norm(label)) < 2:
            continue
        nl = norm(label)
        matched = [k for k in keys if (norm(k.split("|", 1)[1]) == nl or (len(nl) >= 4 and nl in norm(k.split("|", 1)[1])))]
        if not matched:
            continue
        lo, hi = t - 0.2, t + 0.4
        seen = any(tracks[k][i] is not None and tracks[k][i]["op"] >= 0.5 and lo <= times[i] <= hi
                   and -slop <= tracks[k][i]["x"] and tracks[k][i]["x"] + tracks[k][i]["w"] <= W + slop for k in matched for i in range(len(times)))
        if not seen:
            spans = []
            for k in matched:
                spans += runs([bool(tracks[k][i] and tracks[k][i]["op"] >= 0.5) for i in range(len(times))], times)
            when = ", ".join(f"{a:.2f}-{b:.2f}s" for a, b in spans[:3]) or "never"
            add("error", "cue-without-picture", f'sound cue "{label}" at {t:.2f}s but that text is not on screen then (it is visible {when})', t, t)
    return issues


def run(project: Path, platform: str, fps: int) -> tuple[list[dict], dict]:
    index = project / "index.html"
    out = project / ".hyperframes" / "frame_qa_samples.json"
    out.parent.mkdir(exist_ok=True)
    r = subprocess.run(["node", str(ROOT / "scripts" / "frame_qa.mjs"), str(index), str(fps), str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("frame QA could not sample the composition:\n" + (r.stderr or r.stdout)[-1200:])
    data = json.loads(out.read_text())
    tl = project / "timeline.json"
    events = json.loads(tl.read_text()).get("events", []) if tl.exists() else []
    sbp = project / "storyboard.json"
    region = json.loads(sbp.read_text()).get("region") if sbp.exists() else None
    issues = analyse(data, events, platform, region=region)
    # warnings a person has accepted on purpose (storyboard beat: "accept": {"read-time": "why"}) are kept in the report but no longer count
    man = project / "kit_manifest.json"
    if man.exists():
        for bt in json.loads(man.read_text())["beats"]:
            for kind, why in (bt.get("accept") or {}).items():
                for i in issues:
                    if i["severity"] == "warn" and i["kind"] == kind and i["t0"] is not None and bt["start"] - 0.05 <= i["t0"] <= bt["end"] + 0.05:
                        i["severity"], i["accepted"] = "accepted", why
    return issues, data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--platform", default="reels", choices=sorted(PLATFORMS))
    ap.add_argument("--fps", type=int, default=25)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    project = Path(a.project)
    issues, data = run(project, a.platform, a.fps)
    (project / "qa_report.json").write_text(json.dumps({"platform": a.platform, "samples": len(data["samples"]), "issues": issues}, indent=1, ensure_ascii=False))
    errs = [i for i in issues if i["severity"] == "error"]
    warns = [i for i in issues if i["severity"] == "warn"]
    accepted = [i for i in issues if i["severity"] == "accepted"]
    if a.json:
        print(json.dumps(issues, indent=1, ensure_ascii=False))
    else:
        print(f"frame QA: {len(data['samples'])} moments sampled ({data['info']['w']}x{data['info']['h']}, {data['info']['dur']:.1f}s), platform={a.platform}")
        for i in errs + warns:
            print(f"  {i['severity'].upper():5} {i['kind']:20} {i['message']}")
        for i in accepted:
            print(f"  ACCEPTED {i['kind']:18} {i['message']}  [{i['accepted']}]")
        print(f"  => {len(errs)} error(s), {len(warns)} warning(s)" + (f", {len(accepted)} accepted on purpose" if accepted else ""))
    sys.exit(1 if errs or (a.strict and warns) else 0)


if __name__ == "__main__":
    main()
