"""Build a video from a storyboard: components + parameters + a beat grid -> index.html and timeline.json.

    python scripts/kit_build.py <project-dir> [--no-vendor] [--no-qa] [--platform reels|none]
    python scripts/kit_build.py --list                       # the components and what each one does

projects/<slug>/storyboard.json
  {"title": "...", "format": "9:16", "language": "ar", "direction": "rtl", "font": "Alexandria",
   "colors": {"dark": "#04141C", ...},                       # optional palette overrides
   "grid": {"period": 0.4992, "offset": 0.238, "drop": 6.5}, # the soundtrack's beat grid: b(k) before the drop, d(k) after it
   "vars": {"SH": 9},                                        # names usable in time expressions
   "duration": "round(d(25+SH)+2.5, 2)",
   "beats": [ {"id": "hook", "component": "hook_stack", "at": "0", "end": "b(3)", "bg": "dark",
               "concept": "what the viewer sees and why",   # shown in the animatic
               "params": {...}}, ... ]}

Time expressions are numbers or small expressions over b(k), d(k), P (the period), DROP and the vars. `end` may be "auto" (the next beat's start,
or the duration for the last one). Parameters named at, end, beat, flip_at, calm_at, times are evaluated as times. After building, the frame QA runs
(text cut off, collisions, sound cues without a picture...) unless --no-qa.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hfkit import COMPONENTS, Grid, Video  # noqa: E402
from hfkit import treatment as tr  # noqa: E402

TIME_KEYS = {"at", "end", "beat", "flip_at", "calm_at", "times"}


def make_eval(sb: dict, grid: Grid):
    names = {"b": grid.b, "d": grid.d, "P": grid.period, "DROP": grid.drop if grid.drop is not None else grid.offset, "round": round, "min": min, "max": max, **sb.get("vars", {})}

    def ev(x):
        if isinstance(x, (int, float)):
            return float(x)
        return float(eval(str(x), {"__builtins__": {}}, names))
    return ev


def resolve(params: dict, ev) -> dict:
    out = {}
    for k, val in params.items():
        if k in TIME_KEYS:
            out[k] = [ev(x) for x in val] if isinstance(val, list) else ev(val)
        else:
            out[k] = val
    return out


def resolve_treatment(spec, base: dict | None = None) -> dict | None:
    """A treatment spec from a storyboard: "style-id", or {"primary": id, "borrow": {axis: style-id}, "overrides": {axis: {...}}}.
    Without `primary`, the spec applies on top of `base` (the video's treatment): that is how one beat borrows an axis or a whole style."""
    if spec is None:
        return base
    if isinstance(spec, str):
        spec = {"primary": spec}
    prim = spec.get("primary")
    t = tr.compose(prim if prim else base, spec.get("borrow"), name=spec.get("name")) if (prim or base) else None
    if t is None:
        return None
    for axis, val in (spec.get("overrides") or {}).items():
        if isinstance(val, dict) and isinstance(t.get(axis), dict):
            t[axis] = {**t[axis], **val}
        else:
            t[axis] = val
    return t


def build(project: Path, vendor: bool = True) -> tuple[Video, list[dict]]:
    sb = json.loads((project / "storyboard.json").read_text())
    g = sb.get("grid", {})
    grid = Grid(g.get("period", 0.5), g.get("offset", 0.0), g.get("drop"))
    ev = make_eval(sb, grid)
    duration = ev(sb["duration"])
    w, h = (1080, 1920) if sb.get("format", "9:16") == "9:16" else ((1080, 1080) if sb["format"] == "1:1" else (1920, 1080))
    video_t = resolve_treatment(sb.get("treatment"))
    v = Video(project, duration, w=w, h=h, grid=grid, colors=sb.get("colors"), font=sb.get("font", "Alexandria"), lang=sb.get("language", "ar"),
              direction=sb.get("direction", "rtl"), title=sb.get("title", project.name), legacy_layout=bool(sb.get("legacy_layout", False)), treatment=video_t,
              transparent=bool(sb.get("transparent", False)), region=sb.get("region"))
    beats = sb["beats"]
    manifest = []
    used: list[dict] = []
    auto_tr = video_t is not None and sb.get("transitions", "auto") == "auto"
    for i, bt in enumerate(beats):
        comp = COMPONENTS.get(bt["component"])
        if comp is None:
            raise SystemExit(f"beat '{bt['id']}': unknown component '{bt['component']}'. Known: {', '.join(sorted(COMPONENTS))}")
        if sb.get("format", "9:16") not in comp["formats"]:
            raise SystemExit(f"beat '{bt['id']}': component '{bt['component']}' supports {comp['formats']}, not {sb.get('format')}")
        at = ev(bt["at"])
        raw_end = bt.get("end", "auto")
        end = (ev(beats[i + 1]["at"]) if i + 1 < len(beats) else duration) if raw_end == "auto" else ev(raw_end)
        params = resolve(bt.get("params", {}), ev)
        beat_t = resolve_treatment(bt.get("treatment") if "treatment" in bt else (bt["style"] if "style" in bt else None), video_t) if ("treatment" in bt or "style" in bt) else video_t
        v.scene_no, v.scene_total, v.scene_label = i + 1, len(beats), bt["id"]
        prev_t = v.use(beat_t) if beat_t is not video_t else None
        used.append({"beat": bt["id"], "treatment": (beat_t or {}).get("id"), "provenance": (beat_t or {}).get("provenance")})
        # scene change from the treatment's vocabulary (a beat can set "transition_in": "wipe" | "cut" | ...)
        tin = bt.get("transition_in", "auto" if auto_tr else "cut")
        if i > 0 and tin != "cut" and beat_t is not None:
            vocab = [x for x in beat_t["transitions"] if x != "cut"] or ["cut"]
            kind = vocab[(i - 1) % len(vocab)] if tin == "auto" else tin
            v.transition(kind, at, color="accent" if (i % 2) else "accent2")
        if bt.get("camera"):       # a free camera path over this beat (see Video.camera_path): "camera": {"keys": [...], "bleed": false} or just the list of keys
            cam = bt["camera"]
            v._camera = cam if isinstance(cam, dict) else {"keys": cam}
        comp["fn"](v, bt["id"], at, end, bt.get("bg", "dark"), **params) if "bg" in comp["fn"].__code__.co_varnames else comp["fn"](v, bt["id"], at, end, **params)
        if beat_t is not video_t:
            v.use(video_t)
        keys = comp["key"](at, end, params) if comp["key"] else [at + 0.3 * (end - at), at + 0.6 * (end - at), at + 0.9 * (end - at)]
        manifest.append({"id": bt["id"], "component": bt["component"], "start": at, "end": end, "concept": bt.get("concept", ""), "accept": bt.get("accept", {}),
                         "style": (beat_t or {}).get("id"), "camera": "path" if bt.get("camera") else "none", "transition_in": bt.get("transition_in", "auto" if auto_tr else "cut"),
                         "key_times": [round(min(max(t, at + 0.05), end - 0.05), 3) for t in keys]})
    info = v.build(vendor=vendor)
    if video_t:
        (project / "treatment.json").write_text(json.dumps({**video_t, "beats": used}, ensure_ascii=False, indent=1))
    (project / "kit_manifest.json").write_text(json.dumps({"duration": duration, "beats": manifest, "treatment": (video_t or {}).get("id"), "notes": v.notes, **info}, ensure_ascii=False, indent=1))
    return v, manifest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--docs", action="store_true", help="write the component reference to .claude/skills/video/references/components.md")
    ap.add_argument("--no-vendor", action="store_true")
    ap.add_argument("--no-qa", action="store_true")
    ap.add_argument("--platform", default="reels", choices=["reels", "none"])
    a = ap.parse_args()
    if a.docs:
        import inspect
        lines = ["# Component reference", "", "Generated by `python scripts/kit_build.py --docs` from the code. Do not edit by hand.", "",
                 "Use a component in `storyboard.json` as `{\"id\": \"...\", \"component\": \"<name>\", \"at\": \"b(3)\", \"end\": \"b(4)\", \"bg\": \"dark\", \"concept\": \"...\", \"params\": {...}}`.",
                 "Parameters named `at`, `end`, `beat`, `flip_at`, `calm_at`, `times` are times (numbers or expressions over b(k), d(k), P, DROP and the vars). `bg` is a palette name (dark, light, ink, accent, accent2, white) or a hex colour.", ""]
        for name, c in sorted(COMPONENTS.items()):
            sig = inspect.signature(c["fn"])
            ps = [p for n, p in sig.parameters.items() if n not in ("v", "uid", "at", "end", "bg")]
            lines += [f"## {name}", "", f"Formats: {', '.join(c['formats'])}", "", c["doc"] or "(no description)", "", "| parameter | default |", "|---|---|"]
            for p in ps:
                lines.append(f"| `{p.name}` | " + ("**required**" if p.default is inspect._empty else f"`{p.default!r}`") + " |")
            lines.append("")
        out = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "video" / "references" / "components.md"
        out.write_text("\n".join(lines))
        print(f"[kit] wrote {out}")
        return
    if a.list or not a.project:
        for name, c in sorted(COMPONENTS.items()):
            print(f"{name:16} {c['formats']}  {c['doc'].splitlines()[0] if c['doc'] else ''}")
        return
    project = Path(a.project)
    v, manifest = build(project, vendor=not a.no_vendor)
    print(f"[kit] built {project.name}: {len(manifest)} beats, {len(v.events)} sound events, {v.duration:g}s")
    if v.t:
        from hfkit.fingerprint import closest
        near = closest(project, json.loads((project / "treatment.json").read_text()), [b["component"] for b in manifest])
        if near:
            msg = f"[kit] closest earlier video: {near[0]['project']} (similarity {near[0]['similarity']:.2f})"
            if near[0]["similarity"] >= 0.55:
                msg += ": too close; change the treatment or the story structure (python scripts/mix.py suggest)"
            print(msg)
    for n in v.notes:
        print(f"  NOTE  {n}")
    from direction_audit import audit
    findings = audit(project)
    for f in findings:
        print(f"  DIRECTION {f['code']:18} {('[' + f['beat'] + '] ') if f['beat'] else ''}{f['message']}")
    print(f"[kit] direction audit: {len(findings)} finding(s)" + ("" if findings else " (styles, camera, motifs, call to action and prompt pass)"))
    if json.loads((project / "storyboard.json").read_text()).get("loop"):          # a looping video: the last frame must look like the first
        from loop_check import check as loop_check
        d, ok = loop_check(project)
        print(f"[kit] loop: first and last frame differ by {d:.1f} of 255: " + ("the seam will not jump" if ok else "WARNING: the loop will visibly jump at the seam (end on the opening look: see scripts/loop_check.py)"))
    if not a.no_qa:
        from frame_qa import run
        issues, _ = run(project, a.platform, 25)
        errs = [i for i in issues if i["severity"] == "error"]
        warns = [i for i in issues if i["severity"] == "warn"]
        for i in errs + warns:
            print(f"  {i['severity'].upper():5} {i['kind']:18} {i['message']}")
        print(f"[kit] frame QA: {len(errs)} error(s), {len(warns)} warning(s)")
        sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
