"""Self-test of the explainer components: kinetic_triplet, tilted_card, chart_reveal (bars, line, donut), logo_cloud, rotating_word.

    python scripts/selftest_explainers.py

Builds all of them in English, in Arabic (right to left), and in 16:9 and 1:1; the frame QA must report 0 errors and `hyperframes check` must pass; the refusals
(too few or too many items, a beat too short, figures that are not positive numbers) must stop the build with a message that says what to change.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

failures: list[str] = []
P = ROOT / "projects" / "_selftest_explainers"


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def B(id_, comp, at, end, bg, params):
    return {"id": id_, "component": comp, "at": at, "end": end, "bg": bg, "concept": f"test of {comp}", "params": params}


EN = [
    B("trip", "kinetic_triplet", 0, 6.4, "dark", {"words": ["Faster", "Safer", "Simpler"], "styles": ["plain", "pattern", "script"]}),
    B("tilt", "tilted_card", 6.4, 13.2, "dark", {"title": "Launch plan", "toggle": "Auto mode", "button": "Run", "done": "Done", "progress": "Building", "toast": "Plan is ready"}),
    B("bars", "chart_reveal", 13.2, 17.4, "light", {"kind": "bars", "title": "Orders per month", "data": [{"label": "Jan", "value": 120}, {"label": "Feb", "value": 180}, {"label": "Mar", "value": 260}, {"label": "Apr", "value": 410}], "note": "Sample figures for testing"}),
    B("line", "chart_reveal", 17.4, 21.6, "dark", {"kind": "line", "title": "Visits", "data": [{"label": "W1", "value": 300}, {"label": "W2", "value": 340}, {"label": "W3", "value": 520}, {"label": "W4", "value": 480}, {"label": "W5", "value": 760}]}),
    B("donut", "chart_reveal", 21.6, 25.8, "light", {"kind": "donut", "title": "Where orders come from", "data": [{"label": "Shop", "value": 52}, {"label": "Social", "value": 31}, {"label": "Direct", "value": 17}], "unit": "%", "highlight": 0}),
    B("cloud", "logo_cloud", 25.8, 31.0, "light", {"text": "Works with your tools", "items": [{"name": n} for n in ("Shopify", "Slack", "Sheets", "Stripe", "Notion", "Gmail", "Zapier", "Calendar")]}),
    B("rot", "rotating_word", 31.0, 37.0, "dark", {"before": "Do all your", "words": ["research", "outreach", "reporting"], "after": "in one place"}),
]
AR = [
    B("trip", "kinetic_triplet", 0, 6.4, "dark", {"words": ["أسرع", "أأمن", "أبسط"], "styles": ["plain", "pattern", "script"]}),
    B("tilt", "tilted_card", 6.4, 13.2, "dark", {"title": "خطة الإطلاق", "toggle": "الوضع التلقائي", "button": "شغّل", "done": "تم", "progress": "جاري البناء", "toast": "الخطة جاهزة"}),
    B("bars", "chart_reveal", 13.2, 17.4, "light", {"kind": "bars", "title": "الطلبات", "data": [{"label": "يناير", "value": 120}, {"label": "فبراير", "value": 180}, {"label": "مارس", "value": 260}], "note": "أرقام تجريبية"}),
    B("cloud", "logo_cloud", 17.4, 22.6, "light", {"text": "بيشتغل مع أدواتك", "items": [{"name": n} for n in ("شوبيفاي", "سلاك", "شيتس", "سترايب", "نوشن", "جيميل", "زابير", "تقويم")]}),
    B("rot", "rotating_word", 22.6, 28.6, "dark", {"before": "اعمل كل", "words": ["بحثك", "تواصلك", "تقاريرك"], "after": "في مكان واحد"}),
]


def storyboard(beats: list, lang: str, fmt: str) -> dict:
    return {"title": "explainers", "format": fmt, "language": lang, "direction": "rtl" if lang == "ar" else "ltr", "treatment": {"primary": "dark-glow-glass-ui-voiceover-promo"},
            "grid": {"period": 0.5}, "duration": str(beats[-1]["end"]), "beats": beats}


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


def refuses(beat: dict, needle: str, name: str) -> None:
    from kit_build import build
    (P / "storyboard.json").write_text(json.dumps(storyboard([beat], "en", "9:16"), ensure_ascii=False))
    try:
        build(P, vendor=False)
        check(name, False, "it built")
    except SystemExit as e:
        check(name, needle in str(e), str(e)[:110])


def main() -> None:
    build_and_check("English, 9:16", storyboard(EN, "en", "9:16"), hf=True)
    build_and_check("Arabic (right to left), 9:16", storyboard(AR, "ar", "9:16"))
    for fmt in ("16:9", "1:1"):
        build_and_check(f"English, {fmt}", storyboard(copy.deepcopy(EN), "en", fmt))
    refuses(B("t", "kinetic_triplet", 0, 8, "dark", {"words": ["a", "b", "c", "d", "e"]}), "2 to 4 words", "five words are refused in a triplet")
    refuses(B("t", "kinetic_triplet", 0, 2.4, "dark", {"words": ["one", "two", "three"]}), "at least 0.9 s", "a triplet with no time to read is refused")
    refuses(B("t", "tilted_card", 0, 3, "dark", {"title": "x"}), "at least 5.4 s", "a tilted-card beat that is too short is refused")
    refuses(B("t", "chart_reveal", 0, 4, "dark", {"data": [{"label": "a", "value": 5}]}), "2 to 7 data points", "a chart with one point is refused")
    refuses(B("t", "chart_reveal", 0, 4, "dark", {"data": [{"label": "a", "value": "lots"}, {"label": "b", "value": 4}]}), "none are made up", "a chart with a figure that is not a number is refused")
    refuses(B("t", "chart_reveal", 0, 4, "dark", {"data": [{"label": "a", "value": -3}, {"label": "b", "value": 4}]}), "positive number", "a chart with a negative figure is refused")
    refuses(B("t", "logo_cloud", 0, 4, "dark", {"text": "x", "items": [{"name": "a"}, {"name": "b"}]}), "6 to 14 items", "a logo cloud with two items is refused")
    refuses(B("t", "rotating_word", 0, 3, "dark", {"words": ["one", "two", "three"]}), "0.9 s", "a rotating word with no time per word is refused")
    print(f"[explainers] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
