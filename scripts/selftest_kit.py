"""Tests the component kit end to end.

    python scripts/selftest_kit.py [--quick]

1. every component builds in isolation from a minimal storyboard and passes the frame QA with no errors
2. a mixed storyboard builds and its animatic (page and contact sheet) is produced
3. a bad storyboard (unknown component, unsupported format) is refused with a clear message
4. the Veyrox storyboard still looks exactly like its stored golden frames   (skipped with --quick)
5. the golden comparison is sensitive: the same storyboard with a different accent colour must FAIL it   (skipped with --quick)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from common import ROOT

PY = [str(ROOT / ".venv" / "bin" / "python"), "-W", "ignore"]
P = ROOT / "projects" / "_selftest_kit"
DUMMY = ROOT / "projects" / "_selftest_kit_dummy"        # the dummy client's drawn pictures, made once per run
fails: list[str] = []

# component -> (params, bg, seconds, grid)
EXAMPLES = {
    "hook_stack": ({"lines": [["كل", "يوم"], ["نفس"], ["الشغل؟"]], "times": ["0", "0.5", "1.0", "1.5"]}, "dark", 2.5),
    "flip_phrase": ({"lines": ["رسايل", "بتضيع"], "fragment": "cards"}, "light", 1.5),
    "question_word": ({"word": "مزهقتش؟", "flip_at": "0.6"}, "light", 1.5),
    "paper_beat": ({"words": ["تعالى", "أقولك", "الحل"], "beat": 0.5}, "#EFE7D6", 2.4),
    "flow_demo": ({}, "dark", 8.5),
    "icon_benefit": ({"kind": "checklist", "word": "إنتاجية أعلى"}, "light", 1.6),
    "coin_growth": ({"word": "كبّر شغلك"}, "#F8D90F", 2.4),
    "silhouette_calm": ({"word": "من غير وجع دماغ"}, "#270442", 2.4),
    "cta_comment": ({"top_text": "سيب كومنت", "keyword": "ابدأ", "line_a": "وخد", "line_b": "تجربتك المجانية"}, "dark", 2.8),
    "end_card": ({"keyword": "ابدأ"}, "dark", 3.0),
    # treatment-native and media components (built here without a treatment, which exercises their defaults; selftest_treatments / selftest_media cover real treatments)
    "statement": ({"lines": ["كل يوم", "نفس الشغل"], "emph": 1}, "dark", 3.0),
    "list_reveal": ({"title": "ليه ينفع", "items": ["أسرع", "أبسط", "أوضح"]}, "light", 3.4),
    "stat_reveal": ({"value": "240%", "label": "رقم تجريبي"}, "dark", 3.0),
    "ui_card": ({"title": "النهارده", "rows": ["رد", "سجل", "ابعت"], "active": 1, "caption": "بضغطة"}, "light", 3.4),
    "compare_split": ({"before": "ساعات شغل", "after": "دقايق بس"}, "dark", 3.4),
    "quote_card": ({"lines": ["بيشتغل", "وخلاص"], "who": "اسم تجريبي"}, "light", 3.4),
    "media_window": ({"image": "assets/images/kiln.png", "caption": "من النار"}, "dark", 3.0),
    "cutout_parallax": ({"cutout": "assets/images/mug-cutout.png", "words": ["خريف", "مميز"], "caption": "يدوي"}, "light", 4.0),
    "typing_ui": ({"prompt": "خطط لإطلاق متجري", "button": "ابدأ", "steps": ["بدور على جمهورك", "بكتب الخطة"], "result": "الخطة جاهزة"}, "dark", 8.0),
    "signature_visual": ({"kind": "cubes", "caption": "بنينا كل حاجة"}, "dark", 4.0),
    "kinetic_triplet": ({"words": ["أسرع", "أأمن", "أبسط"]}, "dark", 4.0),
    "tilted_card": ({"title": "خطة", "toggle": "تلقائي", "button": "شغّل", "done": "تم", "progress": "جاري", "toast": "جاهز"}, "dark", 6.0),
    "chart_reveal": ({"kind": "bars", "data": [{"label": "أ", "value": 10}, {"label": "ب", "value": 25}, {"label": "ج", "value": 40}]}, "light", 4.0),
    "logo_cloud": ({"text": "بيشتغل مع أدواتك", "items": [{"name": n} for n in ("أ", "ب", "ج", "د", "هـ", "و")]}, "light", 4.0),
    "rotating_word": ({"before": "اعمل", "words": ["بحثك", "تقاريرك"], "after": "هنا"}, "dark", 4.0),
    "hero_journey": ({"stations": [{"kind": "toggle", "label": "الوكيل"}, {"kind": "stack", "items": ["كتابة", "معاينة"]}, {"kind": "button", "label": "انشر", "done": "تم"}]}, "dark", 9.0),
}


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


def make(storyboard: dict, copy_assets: bool = True) -> None:
    shutil.rmtree(P, ignore_errors=True)
    (P / "assets").mkdir(parents=True)
    (P / "storyboard.json").write_text(json.dumps(storyboard, ensure_ascii=False))
    if copy_assets:
        veyrox = ROOT / "projects" / "veyrox-kit" / "assets" / "images"       # the Veyrox pictures are git-ignored: a fresh clone does not have them, so the dummy client's drawn ones must be enough
        if veyrox.exists():
            shutil.copytree(veyrox, P / "assets" / "images")
        else:
            (P / "assets" / "images").mkdir(parents=True)
        if DUMMY.exists():
            for f in (DUMMY / "assets" / "images").glob("*.png"):
                shutil.copy(f, P / "assets" / "images" / f.name)
    for f in ("hyperframes.json", "package.json", "meta.json"):
        shutil.copy(ROOT / "projects" / "veyrox-kit" / f, P / f)


def run(cmd: list[str]):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def single(name: str, params: dict, bg: str, secs: float) -> dict:
    return {"title": name, "format": "9:16", "language": "ar", "direction": "rtl", "grid": {"period": 0.5, "offset": 0.0, "drop": 0.0}, "duration": str(secs),
            "beats": [{"id": "t", "component": name, "at": "0", "end": "auto", "bg": bg, "concept": f"smoke test of {name}", "params": params}]}


def main() -> None:
    quick = "--quick" in sys.argv
    sys.path.insert(0, str(ROOT / "scripts"))
    from hfkit import COMPONENTS
    check("every registered component has an example in this test", set(EXAMPLES) == set(COMPONENTS), f"missing: {sorted(set(COMPONENTS) - set(EXAMPLES))}")
    # 1. isolation (the media components need pictures: the dummy client's drawn assets)
    DUMMY.mkdir(parents=True, exist_ok=True)
    run(PY + [str(ROOT / "tests" / "dummy_client" / "make_assets.py"), str(DUMMY)])
    for name, (params, bg, secs) in EXAMPLES.items():
        make(single(name, params, bg, secs))
        r = run(PY + [str(ROOT / "scripts" / "kit_build.py"), str(P), "--no-vendor"])
        errs = [l for l in r.stdout.splitlines() if " ERROR " in l or l.strip().startswith("ERROR")]
        check(f"component {name} builds and passes the frame QA", r.returncode == 0 and "frame QA: 0 error" in r.stdout, (errs[:1] or [r.stderr[-200:]])[0] if r.returncode else "")
    # 2. mixed storyboard and animatic
    mixed = {"title": "mixed", "format": "9:16", "language": "ar", "direction": "rtl", "grid": {"period": 0.5, "offset": 0.0, "drop": 3.0}, "duration": "9",
             "beats": [{"id": "hook", "component": "hook_stack", "at": "0", "end": "b(5)", "bg": "dark", "concept": "hook", "params": EXAMPLES["hook_stack"][0] | {"times": ["0", "0.5", "1.0", "1.5"]}},
                       {"id": "flip", "component": "flip_phrase", "at": "b(5)", "end": "b(7)", "bg": "light", "concept": "pain", "params": EXAMPLES["flip_phrase"][0]},
                       {"id": "ben", "component": "icon_benefit", "at": "b(7)", "end": "b(10)", "bg": "dark", "concept": "benefit", "params": {"kind": "clock", "word": "وفّر وقتك"}},
                       {"id": "cta", "component": "cta_comment", "at": "b(10)", "end": "auto", "bg": "dark", "concept": "cta", "params": EXAMPLES["cta_comment"][0]}]}
    make(mixed)
    r = run(PY + [str(ROOT / "scripts" / "kit_build.py"), str(P), "--no-vendor"])
    check("mixed storyboard builds with no QA errors", r.returncode == 0 and "0 error" in r.stdout, r.stdout[-200:] if r.returncode else "")
    r = run(PY + [str(ROOT / "scripts" / "animatic.py"), str(P)])
    page = P / "animatic" / "animatic.html"
    ok = r.returncode == 0 and page.exists() and all(b in page.read_text() for b in ("hook", "flip", "ben", "cta")) and (P / "animatic" / "contact_sheet.jpg").exists() and "http" not in page.read_text().replace("http-equiv", "")
    check("animatic page and contact sheet are produced, self-contained", ok, r.stderr[-200:] if r.returncode else f"{page.stat().st_size / 1e3:.0f} KB" if page.exists() else "")
    # 3. refusals
    bad = single("no_such_component", {}, "dark", 2)
    make(bad)
    r = run(PY + [str(ROOT / "scripts" / "kit_build.py"), str(P), "--no-vendor", "--no-qa"])
    check("unknown component is refused with a clear message", r.returncode != 0 and "unknown component" in (r.stderr + r.stdout))
    bad = single("hook_stack", EXAMPLES["hook_stack"][0], "dark", 2) | {"format": "16:9"}
    make(bad)
    r = run(PY + [str(ROOT / "scripts" / "kit_build.py"), str(P), "--no-vendor", "--no-qa"])
    check("unsupported format is refused", r.returncode != 0 and "supports" in (r.stderr + r.stdout))
    shutil.rmtree(P, ignore_errors=True)
    if not quick and not (ROOT / "projects" / "veyrox-kit" / "assets" / "images").exists():
        print("NOTE golden-frame checks skipped: projects/veyrox-kit/assets/images (the Veyrox logos, git-ignored client material) is not on this machine, and the end card needs them")
    elif not quick:
        # 4 and 5: golden frames
        kit = ROOT / "projects" / "veyrox-kit"
        r = run(PY + [str(ROOT / "scripts" / "kit_build.py"), str(kit), "--no-qa"])
        r = run(PY + [str(ROOT / "scripts" / "visual_regression.py"), str(kit), "--golden", "tests/golden/veyrox-kit"])
        check("Veyrox storyboard still looks like its golden frames", r.returncode == 0, r.stdout.strip().splitlines()[-2] if r.stdout.strip() else r.stderr[-200:])
        sb = json.loads((kit / "storyboard.json").read_text())
        sb["colors"] = {"accent": "#FF5A1F"}
        alt = ROOT / "projects" / "_selftest_kit"
        shutil.rmtree(alt, ignore_errors=True)
        (alt / "assets").mkdir(parents=True)
        shutil.copytree(kit / "assets" / "images", alt / "assets" / "images")
        for f in ("hyperframes.json", "package.json", "meta.json", "audio.json"):
            if (kit / f).exists():
                shutil.copy(kit / f, alt / f)
        (alt / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False))
        run(PY + [str(ROOT / "scripts" / "kit_build.py"), str(alt), "--no-vendor", "--no-qa"])
        r = run(PY + [str(ROOT / "scripts" / "visual_regression.py"), str(alt), "--golden", "tests/golden/veyrox-kit", "--times", "0.15,1.5,3.5,7.8,10.8,15.3,19.0,22.8,25.1"])
        check("golden comparison is sensitive (a different accent colour must fail it)", r.returncode == 1, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")
        shutil.rmtree(alt, ignore_errors=True)
        # leave the kit project as it was
        run(PY + [str(ROOT / "scripts" / "kit_build.py"), str(kit), "--no-qa"])
    print("\nKIT SELFTEST", "PASSED" if not fails else f"FAILED: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
