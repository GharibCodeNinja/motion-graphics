"""Footage mode: graphics over the client's own footage, timed to what is said.

    python scripts/broll.py check   <project-dir>            read plan.json + inspect.json, place every clip, write plan_review.md; exits 1 on a problem
    python scripts/broll.py build   <project-dir> [--draft]  render each clip with the kit (panels as transparent MOV), composite a preview over the footage, write TIMING.md
    python scripts/broll.py compare <project-dir>            a before/after page (footage only against footage with graphics)

<project-dir> = projects/<slug>/broll/ holding plan.json (written by Claude, approved by the client) and inspect.json (scripts/broll_inspect.py).

plan.json:
  {"source": "path/to/footage.mp4", "language": "en", "direction": "ltr", "treatment": {"primary": "<style id>"}, "colors": {...}, "approved": false,
   "clips": [{"id": "stat", "on_word": "percent" | "at": 12.4, "lead": 0.1, "dur": 3.4, "kind": "panel" | "full", "component": "stat_reveal", "bg": "dark",
              "params": {...}, "region": "auto" | [x0, y0, x1, y1], "why": "what the speaker says here"}]}

A "panel" is drawn on a transparent page inside a free region of the frame (clear of the speaker); a "full" clip replaces the picture for its duration (a cutaway) and the footage's sound
carries on. The footage's sound is never touched. Nothing is built until the plan says "approved": true (or --draft, which marks the preview as a draft).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

PANEL_MIN, PANEL_MAX = 1.5, 9.0
KINDS = ("panel", "full")


def load(d: Path) -> tuple[dict, dict]:
    for n in ("plan.json", "inspect.json"):
        if not (d / n).exists():
            raise SystemExit(f"{d / n} is missing" + (": run scripts/broll_inspect.py first" if n == "inspect.json" else ""))
    return json.loads((d / "plan.json").read_text()), json.loads((d / "inspect.json").read_text())


def tc(t: float, fps: float) -> str:
    f = int(round((t - int(t)) * fps))
    if f >= round(fps):
        t, f = t + 1, 0
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}.{f:02d}"


def say(words: list[dict], a: float, b: float) -> str:
    return " ".join(w["w"] for w in words if w["t0"] < b and w["t1"] > a)


def safe_box(W: int, H: int) -> tuple[int, int, int, int]:
    return (int(W * 0.06), int(H * 0.135), int(W * 0.88), int(H * 0.76)) if H > W else (int(W * 0.06), int(H * 0.09), int(W * 0.94), int(H * 0.91))


def auto_region(ins: dict, a: float, b: float) -> tuple[list[int] | None, str]:
    """The largest free band of the frame during [a, b): above or below the keep-clear boxes (and, in landscape, left or right of them), inside the safe area."""
    W, H = ins["w"], ins["h"]
    sx0, sy0, sx1, sy1 = safe_box(W, H)
    boxes = [k["box"] for k in ins["keep_clear"] if k["t0"] < b and k["t1"] > a]
    if not boxes:
        return [sx0 + 28, sy0 + 28, sx1 - 28, sy1 - 28], "no speaker box in this stretch: the whole safe area is free"
    ux0, uy0 = min(x[0] for x in boxes), min(x[1] for x in boxes)
    ux1, uy1 = max(x[2] for x in boxes), max(x[3] for x in boxes)
    m = int(0.03 * min(W, H))
    ux0, uy0, ux1, uy1 = ux0 - m, uy0 - m, ux1 + m, uy1 + m
    bands = {"above the speaker": (sx0, sy0, sx1, min(sy1, uy0)), "below the speaker": (sx0, max(sy0, uy1), sx1, sy1),
             "left of the speaker": (sx0, sy0, min(sx1, ux0), sy1), "right of the speaker": (max(sx0, ux1), sy0, sx1, sy1)}
    ok = {}
    for n, (x0, y0, x1, y1) in bands.items():
        w, h = x1 - x0, y1 - y0
        if w >= 0.3 * W and h >= 0.14 * H and (w * h) >= 0.06 * W * H:
            ok[n] = (x0, y0, x1, y1)
    if not ok:
        return None, "the speaker leaves no free band of at least 30 percent of the width and 14 percent of the height"
    n = max(ok, key=lambda k: (ok[k][2] - ok[k][0]) * (ok[k][3] - ok[k][1]))
    x0, y0, x1, y1 = ok[n]
    return [x0 + 28, y0 + 28, x1 - 28, y1 - 28], n


def place(plan: dict, ins: dict) -> tuple[list[dict], list[str]]:
    errs: list[str] = []
    out: list[dict] = []
    seen: set[str] = set()
    W, H, D = ins["w"], ins["h"], ins["duration"]
    words = ins.get("words", [])
    for c in plan.get("clips", []):
        cid = c.get("id", "?")
        if cid in seen:
            errs.append(f"clip '{cid}': the id is used twice")
        seen.add(cid)
        if c.get("kind") not in KINDS:
            errs.append(f"clip '{cid}': kind must be one of {', '.join(KINDS)}")
            continue
        if not c.get("component"):
            errs.append(f"clip '{cid}': it needs a component")
            continue
        if "on_word" in c:
            hits = [w for w in words if w["w"].strip(".,!?;:\"'()").lower() == str(c["on_word"]).lower()]
            n = int(c.get("occurrence", 1))
            if len(hits) < n:
                errs.append(f"clip '{cid}': the word '{c['on_word']}' is not in the transcript" + (" (there is none: pass --srt or --transcribe to broll_inspect.py)" if not words else f" ({len(hits)} found, wanted number {n})"))
                continue
            at = max(0.0, hits[n - 1]["t0"] - float(c.get("lead", 0.1)))
        elif "at" in c:
            at = float(c["at"])
        else:
            errs.append(f"clip '{cid}': give 'at' (seconds) or 'on_word'")
            continue
        dur = float(c.get("dur", 3.0))
        end = at + dur
        if end > D + 1e-6:
            errs.append(f"clip '{cid}': it runs to {end:.1f} s but the footage is {D:.1f} s")
        if c["kind"] == "panel" and not PANEL_MIN <= dur <= PANEL_MAX:
            errs.append(f"clip '{cid}': a panel lasts {PANEL_MIN} to {PANEL_MAX} s (this one {dur:.1f} s)")
        reg, why = None, ""
        if c["kind"] == "panel":
            r = c.get("region", "auto")
            if r == "auto" and not ins.get("speaker_known", True):
                errs.append(f"clip '{cid}': the speaker's position is unknown (faces could not be searched for), so 'auto' cannot keep the panel off them: re-run broll_inspect.py with --keep-clear x0,y0,x1,y1, or give the region by hand")
                continue
            if r == "auto":
                reg, why = auto_region(ins, at, end)
                if reg is None:
                    errs.append(f"clip '{cid}': {why}; make it a 'full' cutaway or give a region by hand")
            else:
                if not (isinstance(r, list) and len(r) == 4 and r[0] < r[2] and r[1] < r[3] and r[0] >= 0 and r[1] >= 0 and r[2] <= W and r[3] <= H):
                    errs.append(f"clip '{cid}': region must be [x0, y0, x1, y1] inside {W}x{H}")
                    continue
                reg, why = r, "region given by hand"
                for k in ins["keep_clear"]:
                    if k["t0"] < end and k["t1"] > at:
                        b = k["box"]
                        if r[0] < b[2] and r[2] > b[0] and r[1] < b[3] and r[3] > b[1]:
                            errs.append(f"clip '{cid}': its region covers the speaker (box {b} at {k['t0']:.0f}-{k['t1']:.0f} s)")
                            break
        out.append({**c, "at": round(at, 3), "end": round(end, 3), "dur": round(dur, 3), "region": reg, "region_note": why, "words_under": say(words, at, end)})
    out.sort(key=lambda c: c["at"])
    for a, b in zip(out, out[1:]):
        if b["at"] < a["end"] - 1e-6:
            errs.append(f"clips '{a['id']}' and '{b['id']}' overlap in time ({a['at']:.1f} to {a['end']:.1f} s and {b['at']:.1f} s): the viewer cannot read two overlays at once")
    if not out and not errs:
        errs.append("the plan has no clips")
    return out, errs


def review(d: Path, plan: dict, ins: dict, clips: list[dict], errs: list[str]) -> Path:
    L = [f"# Plan for {Path(plan['source']).name}", "", f"{ins['w']}x{ins['h']}, {ins['fps']} fps, {ins['duration']:.1f} s. Approved: **{'yes' if plan.get('approved') else 'NO'}** (set `\"approved\": true` in plan.json after the client has read this).", ""]
    if errs:
        L += ["## Problems", *[f"- {e}" for e in errs], ""]
    L += ["## Clips", "", "| # | when | kind | component | where | what is said |", "|---|---|---|---|---|---|"]
    for i, c in enumerate(clips, 1):
        where = f"{c['region']} ({c['region_note']})" if c["region"] else "whole frame"
        L.append(f"| {i} | {tc(c['at'], ins['fps'])} to {tc(c['end'], ins['fps'])} | {c['kind']} | {c['component']} | {where} | {c['words_under'] or c.get('why', '')} |")
    L += ["", "## Reasons", *[f"- **{c['id']}**: {c.get('why', 'no reason given')}" for c in clips], "",
          "## Limits", *[f"- {n}" for n in ins.get("notes", [])], "- Every figure and claim in the overlays must come from the client; the review above shows what is on screen when.", ""]
    p = d / "plan_review.md"
    p.write_text("\n".join(L))
    return p


def cmd_check(d: Path) -> int:
    plan, ins = load(d)
    clips, errs = place(plan, ins)
    p = review(d, plan, ins, clips, errs)
    print(f"[broll] {len(clips)} clip(s); review written to {p}")
    for e in errs:
        print(f"[broll] PROBLEM: {e}")
    return 1 if errs else 0


def kit_frame(ins: dict) -> tuple[str, int, int]:
    r = ins["w"] / ins["h"]
    return ("9:16", 1080, 1920) if r < 0.8 else ("1:1", 1080, 1080) if r < 1.25 else ("16:9", 1920, 1080)


def render_clip(d: Path, plan: dict, ins: dict, c: dict, fps: int) -> Path:
    fmt, kw, kh = kit_frame(ins)
    work = d / "clips" / c["id"]
    shutil.rmtree(work, ignore_errors=True)
    (work / "assets").mkdir(parents=True)
    for f in ("hyperframes.json", "package.json", "meta.json"):
        shutil.copy(ROOT / "projects" / "veyrox-kit" / f, work / f)
    for sub in (d.parent / "assets" / "images", ):
        if sub.exists():
            shutil.copytree(sub, work / "assets" / "images")
    sb = {"title": c["id"], "format": fmt, "language": plan.get("language", "en"), "direction": plan.get("direction", "ltr"), "treatment": plan.get("treatment"), "grid": {"period": 0.5},
          "duration": str(c["dur"]), "transparent": c["kind"] == "panel",
          "beats": [{"id": c["id"], "component": c["component"], "at": 0, "end": c["dur"], "bg": c.get("bg", "dark"), "concept": c.get("why", ""), "params": c.get("params", {})}]}
    if plan.get("colors"):
        sb["colors"] = plan["colors"]
    if c["kind"] == "panel":
        sx, sy = kw / ins["w"], kh / ins["h"]
        r = c["region"]
        sb["region"] = [int(r[0] * sx), int(r[1] * sy), int(r[2] * sx), int(r[3] * sy)]
    (work / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False))
    from kit_build import build
    build(work, vendor=False)
    from frame_qa import run as qa_run
    issues, _ = qa_run(work, "none", 25)
    bad = [i for i in issues if i["severity"] == "error"]
    if bad:
        raise SystemExit(f"clip '{c['id']}' fails the frame QA: " + "; ".join(i["message"][:120] for i in bad[:3]))
    ext = "mov" if c["kind"] == "panel" else "mp4"
    out = d / "clips" / f"{c['id']}.{ext}"
    r = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "render", str(work), "--format", ext, "-f", str(fps), "-o", str(out), "--quiet"], capture_output=True, text=True)
    if r.returncode or not out.exists():
        raise SystemExit(f"clip '{c['id']}' did not render: {(r.stdout + r.stderr)[-400:]}")
    return out


def composite(d: Path, plan: dict, ins: dict, clips: list[dict], files: dict[str, Path], out: Path) -> None:
    src = Path(plan["source"])
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src)]
    for c in clips:
        cmd += ["-i", str(files[c["id"]])]
    fl, last = [], "0:v"
    for i, c in enumerate(clips, 1):
        chain = f"[{i}:v]scale={ins['w']}:{ins['h']},format=yuva444p,setpts=PTS-STARTPTS+{c['at']}/TB"
        if c["kind"] == "full":
            chain += f",fade=t=in:st={c['at']}:d=0.15:alpha=1,fade=t=out:st={max(c['at'], c['end'] - 0.15):.3f}:d=0.15:alpha=1"
        chain += f"[o{i}]"
        fl.append(chain)
        fl.append(f"[{last}][o{i}]overlay=enable='between(t,{c['at']},{c['end']})':eof_action=pass:format=auto[v{i}]")
        last = f"v{i}"
    cmd += ["-filter_complex", ";".join(fl), "-map", f"[{last}]"]
    if ins["has_audio"]:
        cmd += ["-map", "0:a", "-c:a", "copy"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(round(ins["fps"])), str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("ffmpeg could not composite the preview: " + r.stderr[-500:])


def timing(d: Path, plan: dict, ins: dict, clips: list[dict], files: dict[str, Path]) -> Path:
    L = [f"# TIMING: overlays for {Path(plan['source']).name}", "",
         "For an editor who wants to place the overlays in their own timeline: put each clip on a track above the footage, with its first frame at the in time. Panels are ProRes 4444 with alpha",
         f"(transparent where there is no graphic); cutaways are opaque. The footage's own sound is untouched. Timecodes are mm:ss.ff at {ins['fps']:g} fps.", "",
         "| clip | in | out | duration s | kind | file | on screen | what is said |", "|---|---|---|---|---|---|---|---|"]
    for c in clips:
        L.append(f"| {c['id']} | {tc(c['at'], ins['fps'])} | {tc(c['end'], ins['fps'])} | {c['dur']:.2f} | {c['kind']} | {files[c['id']].relative_to(d).as_posix()} | {c['component']} | {c['words_under'] or ''} |")
    L += ["", "The preview (`preview.mp4`) is the same clips composited by ffmpeg over the footage, for reviewing timing; it is not a final grade.", ""]
    p = d / "TIMING.md"
    p.write_text("\n".join(L))
    return p


def cmd_build(d: Path, draft: bool) -> int:
    plan, ins = load(d)
    clips, errs = place(plan, ins)
    review(d, plan, ins, clips, errs)
    if errs:
        for e in errs:
            print(f"[broll] PROBLEM: {e}")
        return 1
    if not plan.get("approved") and not draft:
        print("[broll] the plan is not approved: show plan_review.md to the client, then set \"approved\": true in plan.json (or build a --draft)")
        return 1
    fps = 30
    files = {c["id"]: render_clip(d, plan, ins, c, fps) for c in clips}
    out = d / ("preview.draft.mp4" if not plan.get("approved") else "preview.mp4")
    composite(d, plan, ins, clips, files, out)
    t = timing(d, plan, ins, clips, files)
    print(f"[broll] {len(clips)} clip(s) rendered; preview {out}; timing {t}")
    return 0


def cmd_compare(d: Path) -> int:
    plan, ins = load(d)
    slug = d.parent.name
    prev = d / "preview.mp4"
    if not prev.exists():
        prev = d / "preview.draft.mp4"
    if not prev.exists():
        raise SystemExit("build the preview first")
    out = ROOT / "output" / slug
    out.mkdir(parents=True, exist_ok=True)
    plain = out / "footage.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", plan["source"], "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", str(plain)], check=True)
    shutil.copy(prev, out / "with-graphics.mp4")
    from compare_page import write
    p = write(slug, a=plain, b=out / "with-graphics.mp4", labels=("Footage as shot", "With graphics"), out_name="compare-footage.html")
    print(f"[broll] {p}")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "build", "compare"])
    ap.add_argument("dir")
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    d = Path(a.dir).resolve()
    sys.exit({"check": lambda: cmd_check(d), "build": lambda: cmd_build(d, a.draft), "compare": lambda: cmd_compare(d)}[a.cmd]())


if __name__ == "__main__":
    main()
