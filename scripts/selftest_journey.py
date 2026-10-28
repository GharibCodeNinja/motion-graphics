"""Self-test of hero_journey (the one-take 'hero through stations' video).

    python scripts/selftest_journey.py

Numbers first (hfkit/journey_path.py): the path is continuous, every contact is after the one before it, the hero stays in the middle two thirds of the frame while the camera follows,
a beat grid snaps the landings. Then builds in English, Arabic (right to left), 16:9 and 1:1: the frame QA must report 0 errors and `hyperframes check` must pass; the refusals (a
beat that is too short, an unknown station, too few or too many stations) must stop the build with a message that says what to change.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from hfkit import journey_path as jp  # noqa: E402

failures: list[str] = []
P = ROOT / "projects" / "_selftest_journey"

FULL = [{"kind": "toggle", "label": "Agent"}, {"kind": "slider", "label": "Building"}, {"kind": "stack", "items": ["Agent: writing files", "Preview: ready", "Deploy: live"]},
        {"kind": "keys", "word": "live", "label": "Name it"}, {"kind": "button", "label": "Publish", "done": "Published", "toast": "Live at your-app.example"}]
AR = [{"kind": "toggle", "label": "الوكيل"}, {"kind": "stack", "items": ["كتابة الملفات", "المعاينة جاهزة"]}, {"kind": "button", "label": "انشر", "done": "تم", "toast": "الموقع شغال"}]


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def numbers() -> None:
    for fw, fh in ((1080, 1920), (1920, 1080), (1080, 1080)):
        pl = jp.plan(FULL, fw, fh)
        h = pl["hero"]
        step = max(math.hypot(h[i + 1][0] - h[i][0], h[i + 1][1] - h[i][1]) for i in range(len(h) - 1))
        check(f"{fw}x{fh}: the hero never jumps (largest step per frame)", step < 60, f"{step:.1f} px")
        ts = [c["t"] for c in pl["contacts"]]
        check(f"{fw}x{fh}: contacts are in order", ts == sorted(ts))
        fr = jp.framing_report(pl, fw, fh)
        check(f"{fw}x{fh}: the hero stays in the middle two thirds of the frame while followed", fr["middle_two_thirds"] >= 0.97, f"{fr['middle_two_thirds']:.3f}, half {fr['middle_half']:.3f}")
        cam = pl["cam"]
        jerk = max(abs(cam[i + 1][0] - 2 * cam[i][0] + cam[i - 1][0]) * cam[i][2] for i in range(1, len(cam) - 1))
        check(f"{fw}x{fh}: the camera does not jerk (largest change of speed per frame, screen px)", jerk < 25, f"{jerk:.1f}")
    pl = jp.plan(FULL, 1080, 1920, beat=0.5)
    off = max(abs(c["t"] / 0.5 - round(c["t"] / 0.5)) for c in pl["contacts"] if c["what"] == "land")
    check("with a beat the landings snap to the grid", off < 1e-6, f"{off:.2e}")
    try:
        jp.plan([{"kind": "toggle"}], 1080, 1920)
        check("one station is refused", False)
    except ValueError as e:
        check("one station is refused", "2 to 6" in str(e))


def storyboard(stations: list, lang: str, fmt: str, end: float, **extra) -> dict:
    return {"title": "journey", "format": fmt, "language": lang, "direction": "rtl" if lang == "ar" else "ltr", "treatment": {"primary": "dark-glow-glass-ui-voiceover-promo"},
            "grid": {"period": 0.5}, "duration": str(end),
            "beats": [{"id": "j", "component": "hero_journey", "at": 0, "end": end, "bg": "dark", "concept": "one take", "params": {"stations": stations, **extra}}]}


def build_and_check(name: str, sb: dict, hf: bool = False) -> None:
    from frame_qa import run as qa_run
    from kit_build import build
    P.mkdir(parents=True, exist_ok=True)
    (P / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False))
    build(P, vendor=False)
    issues, _ = qa_run(P, "reels" if sb["format"] == "9:16" else "none", 25)
    errs = [i for i in issues if i["severity"] == "error"]
    check(f"{name}: frame QA", not errs, "; ".join(e["message"][:90] for e in errs[:2]))
    if hf:
        r = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "check"], cwd=P, capture_output=True, text=True)
        bad = [l.strip()[:140] for l in (r.stdout + r.stderr).splitlines() if "✗" in l]
        check(f"{name}: HyperFrames check", r.returncode == 0 and not bad, "; ".join(bad[:2]))


def refuses(stations: list, end: float, needle: str, name: str) -> None:
    from kit_build import build
    (P / "storyboard.json").write_text(json.dumps(storyboard(stations, "en", "9:16", end), ensure_ascii=False))
    try:
        build(P, vendor=False)
        check(name, False, "it built")
    except SystemExit as e:
        check(name, needle in str(e), str(e)[:110])


def main() -> None:
    numbers()
    build_and_check("English, 9:16, five stations", storyboard(FULL, "en", "9:16", 13.0), hf=True)
    build_and_check("Arabic (right to left), 9:16, three stations", storyboard(AR, "ar", "9:16", 9.0))
    for fmt in ("16:9", "1:1"):
        build_and_check(f"English, {fmt}, five stations", storyboard(FULL, "en", fmt, 13.0))
    refuses(FULL, 6.0, "needs at least", "a beat too short for the course is refused")
    refuses([{"kind": "toggle"}, {"kind": "teleporter"}], 9.0, "must be one of", "an unknown station kind is refused")
    refuses([{"kind": "toggle"}], 9.0, "2 to 6", "a single station is refused")
    print(f"[journey] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
