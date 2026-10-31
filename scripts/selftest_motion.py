"""Self-test of the motion vocabulary: spring easing, the push camera, the viewfinder HUD, carried-shape and zoom-through transitions, the ring tunnel, Lucide icons, typing_ui, signature_visual,
and the motion-blur render.

    python scripts/selftest_motion.py [--no-blur]

Each treatment feature is built on the sample video and checked in the generated page (and by the frame QA: 0 errors; `hyperframes check` for the new components).
Refusals are tested too: a typing scene that is too short, an icon that is not vendored, an unknown visual kind. The blur test renders a short project at 4 sub-frames
and requires that the fastest-moving frames lose edge energy, that duration and frame rate are kept, and that the sharp render is untouched.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

failures: list[str] = []
PYM = [sys.executable, "-W", "ignore"]


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def hf_check(project: Path) -> tuple[bool, str]:
    r = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "check"], cwd=project, capture_output=True, text=True)
    bad = [l.strip()[:140] for l in (r.stdout + r.stderr).splitlines() if "✗" in l]
    return r.returncode == 0 and not bad, "; ".join(bad[:2])


def main() -> None:
    from frame_qa import run as qa_run
    from kit_build import build
    from mix_preview import run as preview
    # 1. treatment features, each on the sample video
    for sid, needle, what in (("flat-icon-explainer-short", "SPRING(14,0.8)", "spring easing"), ("clean-grey-ui-card-explainer", "transformOrigin:'0 0'", "push camera"),
                              ("showreel-montage", "SCENE 03 / 07", "viewfinder HUD"), ("flat-object-morph-journey", "carry", "carried-shape transition")):
        r = preview(sid, {}, "en", "9:16", qa=True, sheet=False)
        proj = Path(r["project"])
        html = (proj / "index.html").read_text() + (proj / "timeline.json").read_text()
        check(f"{what} ({sid}): present in the page", needle in html)
        check(f"{what}: frame QA", not r["errors"], "; ".join(e["message"][:90] for e in r["errors"][:2]))
        ok, why = hf_check(proj)
        check(f"{what}: HyperFrames check", ok, why)
    # 2. new components, icons
    P = ROOT / "projects" / "_selftest_motion"
    P.mkdir(parents=True, exist_ok=True)
    sb = {"title": "motion test", "format": "9:16", "language": "en", "direction": "ltr", "treatment": {"primary": "dark-glow-glass-ui-voiceover-promo"}, "grid": {"period": 0.5}, "duration": "31.0",
          "beats": [
              {"id": "typing", "component": "typing_ui", "at": 0, "end": 9.5, "bg": "dark", "concept": "typing", "params": {"prompt": "Plan a launch for my shop", "button": "Generate", "steps": ["Finding your audience", "Writing the plan", "Booking the posts"], "result": "Your plan is ready"}},
              {"id": "cubes", "component": "signature_visual", "at": 9.5, "end": 14.0, "bg": "dark", "concept": "cubes", "params": {"kind": "cubes", "caption": "Built block by block"}},
              {"id": "parts", "component": "signature_visual", "at": 14.0, "end": 18.5, "bg": "light", "concept": "particles", "params": {"kind": "particles"}},
              {"id": "blob", "component": "signature_visual", "at": 18.5, "end": 23.0, "bg": "dark", "concept": "blob", "params": {"kind": "blob", "caption": "Flexible by design"}},
              {"id": "list", "component": "list_reveal", "at": 23.0, "end": 27.0, "bg": "light", "concept": "icons in markers", "params": {"title": "Why it works", "items": ["Faster", "Safer", "Clearer"], "icons": ["zap", "shield-check", "search"]}},
              {"id": "ui", "component": "ui_card", "at": 27.0, "end": 31.0, "bg": "dark", "concept": "icon rows", "params": {"title": "Today", "rows": [{"text": "Reply", "icon": "message-circle"}, {"text": "Book", "icon": "calendar"}, {"text": "Send", "icon": "send"}], "active": 1}}]}
    (P / "storyboard.json").write_text(json.dumps(sb, indent=1))
    build(P, vendor=False)
    issues, _ = qa_run(P, "reels", 25)
    errs = [i for i in issues if i["severity"] == "error"]
    check("typing_ui, signature_visual (3 kinds), icons: frame QA", not errs, "; ".join(e["message"][:90] for e in errs[:2]))
    html = (P / "index.html").read_text()
    icons = json.loads((ROOT / "scripts" / "hfkit" / "icons" / "lucide.json").read_text())["icons"]
    check("Lucide icons are drawn (list markers and ui rows)", all(icons[n] in html for n in ("zap", "shield-check", "message-circle", "calendar")))
    ok, why = hf_check(P)
    check("new components: HyperFrames check", ok, why)
    # 3. refusals
    def refuses(beat: dict, needle: str, name: str) -> None:
        bad = dict(sb)
        bad["beats"] = [beat]
        bad["duration"] = str(beat["end"])
        (P / "storyboard.json").write_text(json.dumps(bad))
        try:
            build(P, vendor=False)
            check(name, False, "it built")
        except SystemExit as e:
            check(name, needle in str(e), str(e)[:110])
    refuses({"id": "t", "component": "typing_ui", "at": 0, "end": 4, "bg": "dark", "concept": "x", "params": {"prompt": "A fairly long prompt to type out", "steps": ["a", "b", "c"]}}, "needs at least", "a typing scene that is too short is refused")
    refuses({"id": "l", "component": "list_reveal", "at": 0, "end": 4, "bg": "dark", "concept": "x", "params": {"items": ["a", "b"], "icons": ["not-an-icon", "zap"]}}, "not vendored", "an icon that is not vendored is refused")
    refuses({"id": "s", "component": "signature_visual", "at": 0, "end": 4, "bg": "dark", "concept": "x", "params": {"kind": "fireworks"}}, "must be one of", "an unknown visual kind is refused")
    # 3b. zoom-through transition and ring tunnel (a "zoom" used to fall back to a flash without saying so)
    Z = ROOT / "projects" / "_selftest_zoom"
    Z.mkdir(parents=True, exist_ok=True)
    (Z / "storyboard.json").write_text(json.dumps({"title": "zoom", "format": "9:16", "language": "en", "direction": "ltr", "treatment": {"primary": "neon-text-ring-loop"}, "grid": {"period": 0.5},
                                                  "duration": "5.2", "beats": [
        {"id": "a", "component": "statement", "at": 0, "end": 2.6, "bg": "dark", "concept": "x", "params": {"lines": ["Blank", "timeline?"], "emph": 1, "size": 150, "rings": "Blank timeline?", "motif_kind": "none"}},
        {"id": "b", "component": "statement", "at": 2.6, "end": 5.2, "bg": "dark", "concept": "x", "params": {"lines": ["Just", "describe it"], "emph": 1, "size": 150, "rings": "Just describe it", "motif_kind": "none"}}]}))
    build(Z, vendor=False)
    zhtml = (Z / "index.html").read_text()
    from hfkit.treatment import TRANSITION_FALLBACK
    check("zoom transition: the scene that ends dives (scale 5 about its key element), the next one flies in", "zm_a" in zhtml and "scale:5" in zhtml and "scale:0.42" in zhtml and "zm_b" in zhtml)
    check("zoom transition: is no longer a flash in disguise", "zoom" not in TRANSITION_FALLBACK)
    # free camera path on a beat, and one zoom wrapper per scene even when it both arrives and dives
    sbz = json.loads((Z / "storyboard.json").read_text())
    sbz["beats"][0]["camera"] = [{"t": 0, "scale": 1.2, "focus": [400, 800], "rot": -3}, {"t": 1.2, "scale": 1.0, "focus": [540, 960], "rot": 0}, {"t": 2.6, "scale": 1.1, "focus": [600, 900], "rot": 2}]
    sbz["beats"][1]["camera"] = [{"t": 0, "scale": 1.1, "focus": [600, 900]}, {"t": 2.6, "scale": 1.0}]
    sbz["beats"].append({"id": "c", "component": "statement", "at": 5.2, "end": 7.8, "bg": "dark", "concept": "x", "params": {"lines": ["Third"], "motif_kind": "none"}})
    sbz["duration"] = "7.8"
    (Z / "storyboard.json").write_text(json.dumps(sbz))
    build(Z, vendor=False)
    zh2 = (Z / "index.html").read_text()
    check("camera path: keyframes become pans, tilts, rolls and zooms on a wrapper", 'id="cm_a"' in zh2 and "rotation:-3" in zh2 and "rotation:2" in zh2 and zh2.count('id="cm_b"') == 1)
    check("a middle scene that arrives and dives has ONE zoom wrapper (two would multiply the scale)", zh2.count('id="zm_b"') == 1)
    check("rings: concentric text rings turn in alternate directions", zhtml.count("<textPath") >= 8 and "rotation:-18" in zhtml and "rotation:18" in zhtml)
    issues, _ = qa_run(Z, "reels", 25)
    zerrs = [i for i in issues if i["severity"] == "error"]
    check("zoom + rings: frame QA", not zerrs, "; ".join(e["message"][:90] for e in zerrs[:2]))
    ok, why = hf_check(Z)
    check("zoom + rings: HyperFrames check", ok, why)
    # 4. motion blur
    if "--no-blur" not in sys.argv:
        from motion_blur import render_blur, sharpness_ratio
        B = ROOT / "projects" / "_selftest_motion_blur"
        B.mkdir(parents=True, exist_ok=True)
        (B / "storyboard.json").write_text(json.dumps({"title": "blur", "format": "9:16", "language": "en", "direction": "ltr", "treatment": {"primary": "mono-beat-flip-kinetic-type"}, "grid": {"period": 0.5},
                                                      "duration": "4.0", "beats": [{"id": "a", "component": "statement", "at": 0, "end": 2.0, "bg": "dark", "concept": "x", "params": {"lines": ["Fast", "motion"], "emph": 1}},
                                                                                   {"id": "b", "component": "statement", "at": 2.0, "end": 4.0, "bg": "light", "concept": "x", "params": {"lines": ["Blurred", "edges"], "emph": 1}}]}))
        build(B, vendor=False)
        (B / "renders").mkdir(exist_ok=True)
        sharp = B / "renders" / "sharp.mp4"
        r = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "render", "-o", str(sharp), "-q", "draft"], cwd=B, capture_output=True, text=True)
        check("sharp render works", r.returncode == 0 and sharp.exists(), "" if sharp.exists() else (r.stderr or "")[-120:])
        out = B / "renders" / "blur.mp4"
        info = render_blur(B, out, samples=4, shutter=180, fps=30, quality="draft")
        check("blurred render keeps duration and frame rate", abs(info["duration"] - 4.0) < 0.15 and info["fps"] == "30/1", f"{info['duration']} s, {info['fps']}")
        ratio, n = sharpness_ratio(sharp, out)
        check("blur removes edge energy on the fastest-moving frames", ratio < 0.97 and n >= 3, f"ratio {ratio:.2f} over {n} frames")
        check("the sharp render is left alone", sharp.exists() and sharp.stat().st_size > 1000)
        r60 = subprocess.run(PYM + [str(ROOT / "scripts" / "render_variants.py"), "_selftest_motion_blur", "--skip-qa", "--fps", "60", "--quality", "draft"], capture_output=True, text=True)
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", str(B / "renders" / "_selftest_motion_blur.mp4")], capture_output=True, text=True)
        check("render_variants --fps 60 makes a 60 fps video", pr.stdout.strip() == "60/1", pr.stdout.strip() or (r60.stderr or r60.stdout)[-120:])
    # the loop check on synthetic frames
    from loop_check import difference
    same = np.full((540, 960, 3), 40, np.uint8)
    other = same.copy()
    other[:, 480:] = 220
    check("loop check: identical frames differ by 0, a half-changed frame by a lot", difference(same, same.copy()) < 0.01 and difference(same, other) > 60, f"{difference(same, other):.0f}")
    print(f"[motion] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
