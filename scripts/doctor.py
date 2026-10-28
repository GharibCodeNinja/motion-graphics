"""Check that this machine can run the whole tool, and that the libraries are intact.

    python scripts/doctor.py [--offline] [--json]

Prints one line per check (ok, WARN or FAIL) with the command that fixes it. Exit status 1 if anything FAILS.
Checks: Python and the virtual environment, the Python packages, ffmpeg / ffprobe, Node, yt-dlp, the pinned HyperFrames
CLI and its headless Chrome, the network (fonts, scripts and the sound sites are only needed the first time), and the
integrity of the libraries: styles, niches and references agree with each other; every sound and music catalog entry has
its file; every curated pool id exists; the licensed catalogs are complete.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from common import ROOT

HF = "hyperframes@0.8.189"
results: list[dict] = []


def rec(status: str, name: str, detail: str = "", fix: str = "") -> None:
    results.append({"status": status, "name": name, "detail": detail, "fix": fix})


def sh(cmd: list[str], timeout: int = 60) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:
        return 1, str(e)


def check_python() -> None:
    v = sys.version_info
    rec("ok" if v >= (3, 9) else "FAIL", "python", f"{v.major}.{v.minor}.{v.micro}", "install Python 3.9 or newer")
    venv = ROOT / ".venv" / "bin" / "python"
    rec("ok" if venv.exists() else "FAIL", "virtual environment", str(venv.relative_to(ROOT)) if venv.exists() else "missing",
        "python3 -m venv .venv && .venv/bin/pip install -r requirements.txt")
    for mod, pkg in (("numpy", "numpy"), ("cv2", "opencv-python-headless"), ("scenedetect", "scenedetect"), ("faster_whisper", "faster-whisper")):
        ok = importlib.util.find_spec(mod) is not None
        rec("ok" if ok else "FAIL", f"package {pkg}", "", f".venv/bin/pip install {pkg}")
    rec("ok" if importlib.util.find_spec("demucs") else "WARN", "package demucs (optional)",
        "music can be separated from a voice" if importlib.util.find_spec("demucs") else "videos with a voice cannot be separated from their music", ".venv/bin/pip install demucs")


def check_binaries() -> None:
    for tool, arg in (("ffmpeg", "-version"), ("ffprobe", "-version")):
        path = shutil.which(tool)
        code, out = sh([tool, arg]) if path else (1, "")
        rec("ok" if path and code == 0 else "FAIL", tool, out.splitlines()[0][:60] if out else "not found", "brew install ffmpeg")
    path = shutil.which("node")
    code, out = sh(["node", "--version"]) if path else (1, "")
    major = int(out.strip("v").split(".")[0]) if code == 0 and out.strip("v")[:1].isdigit() else 0
    rec("ok" if major >= 18 else "FAIL", "node", out or "not found", "brew install node (18 or newer)")
    yt = shutil.which("yt-dlp")
    rec("ok" if yt else "WARN", "yt-dlp (system)", yt or "not found: the venv copy is older", "brew install yt-dlp")


def check_hyperframes() -> None:
    code, out = sh(["npx", "-y", HF, "--version"], timeout=120)
    rec("ok" if code == 0 else "FAIL", f"HyperFrames CLI {HF}", out.splitlines()[-1][:40] if out else "", f"npx -y {HF} --version")
    import os
    chrome = Path.home() / ".cache" / "hyperframes" / "chrome" / "chrome-headless-shell"
    rec("ok" if chrome.exists() else "WARN", "HyperFrames headless Chrome", str(chrome) if chrome.exists() else "not downloaded yet (it downloads on the first render or snapshot)",
        f"cd projects/<any> && npx -y {HF} snapshot --at 0")
    puppet = list((Path.home() / ".npm" / "_npx").glob("*/node_modules/puppeteer-core")) if (Path.home() / ".npm" / "_npx").exists() else []
    rec("ok" if puppet else "WARN", "puppeteer-core (for frame QA and text measuring)", "found in the npx cache" if puppet else "not found",
        f"run `npx -y {HF} check` in any project once")


def check_network() -> None:
    for name, url, need in (("Google Fonts", "https://fonts.googleapis.com/css2?family=Inter", "first render of a project that uses web fonts"),
                            ("jsDelivr (GSAP)", "https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js", "first render of a project that loads GSAP from the CDN"),
                            ("Mixkit", "https://mixkit.co/free-sound-effects/", "rebuilding the sound and music catalogs"),
                            ("Pinterest / Instagram / YouTube (yt-dlp)", "https://www.youtube.com", "ingesting new reference videos")):
        try:
            urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="HEAD"), timeout=6)
            rec("ok", f"network: {name}", "reachable")
        except Exception as e:
            rec("WARN", f"network: {name}", f"unreachable ({type(e).__name__}); needed for {need}", "projects vendored with scripts/vendor_assets.py render offline")


def check_libraries() -> None:
    styles = json.loads((ROOT / "styles" / "index.json").read_text())
    niches = json.loads((ROOT / "niches" / "index.json").read_text())
    refs = json.loads((ROOT / "library" / "refs.json").read_text())
    sid, nid = {s["id"] for s in styles}, {n["id"] for n in niches}
    bad_s = [k for k, v in refs.items() if v["style_id"] not in sid]
    bad_n = [(k, n) for k, v in refs.items() for n in v["niche_ids"] if n not in nid]
    rec("ok" if not bad_s and not bad_n else "FAIL", "library: refs point to real styles and niches", f"{len(refs)} refs, {len(sid)} styles, {len(nid)} niches" + (f"; bad: {bad_s[:3]} {bad_n[:3]}" if bad_s or bad_n else ""),
        ".venv/bin/python scripts/build_index.py")
    empty = [s for s in sid if not any(v["style_id"] == s for v in refs.values())]
    rec("ok" if not empty else "WARN", "library: every style has a reference", ", ".join(empty[:4]) if empty else "")
    missing_thumbs = [s for s in sid if not list((ROOT / "styles" / s / "thumbs").glob("*.jpg"))]
    rec("ok" if not missing_thumbs else "WARN", "library: every style has thumbnails", ", ".join(missing_thumbs[:4]))
    # treatments: every style is drawable and the styles stay distinct
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        from hfkit import treatment as tr
        from hfkit.fingerprint import treatment_features
        have = tr.all_styles()
        missing = sorted(sid - set(have))
        bad = []
        for k, t in have.items():
            f = tr.fill(t)
            if (f["type"]["family"] not in tr.FONTS or f["motion"]["enter"] not in tr.ENTERS or f["motion"]["ease"] not in tr.EASES or f["depth"] not in tr.DEPTHS or f["motion"]["camera"] not in tr.CAMERAS or f["texture"].get("hud", "none") not in ("none", "viewfinder")
                    or any(x not in tr.TRANSITIONS for x in f["transitions"]) or f["layout"] not in ("center", "left", "stack", "diagonal", "top", "bottom")):
                bad.append(k)
        rec("ok" if not missing and not bad else "FAIL", "treatments: every style has a valid treatment", f"{len(have)} of {len(sid)}" + (f"; missing {missing[:3]}" if missing else "") + (f"; invalid {bad[:3]}" if bad else ""),
            "write styles/<id>/treatment.json (see .claude/skills/add-style/SKILL.md) or run scripts/seed_treatments.py")
        feats = {k: treatment_features(tr.fill(t)) for k, t in have.items()}
        names = list(feats)
        close = [(sum(1 for q in feats[a_] if feats[a_][q] == feats[b_][q]), a_, b_) for i, a_ in enumerate(names) for b_ in names[i + 1:]]
        worst = max(close, default=(0, "", ""))
        rec("ok" if worst[0] <= 6 else "WARN", "treatments: styles stay distinct", f"closest pair shares {worst[0]} of 9 features ({worst[1]} / {worst[2]})", "give one of them its own motion, depth or layout")
    except Exception as e:           # the check must never stop the doctor
        rec("WARN", "treatments", f"could not check: {type(e).__name__}: {e}")
    # sounds
    sfx = json.loads((ROOT / "sfx" / "catalog.json").read_text())["effects"]
    gone = [c["id"] for c in sfx if not (ROOT / c["file"]).exists() or (ROOT / c["file"]).stat().st_size < 1000]
    rec("ok" if not gone else "FAIL", "sound effects: every catalog entry has its audio", f"{len(sfx)} entries" + (f"; missing {len(gone)}: {gone[:5]}" if gone else ""), ".venv/bin/python scripts/sfx_kit.py build")
    ids = {c["id"] for c in sfx}
    pools = json.loads((ROOT / "sfx" / "pools.json").read_text())
    unknown = [(n, i) for n, l in pools.items() if not n.startswith("_") for i in map(str, l) if i not in ids]
    rec("ok" if not unknown else "FAIL", "sound effects: every pool id exists", f"{len(pools) - 1} pools" + (f"; unknown {unknown[:5]}" if unknown else ""), "edit sfx/pools.json")
    short = [n for n, l in pools.items() if not n.startswith("_") and len([i for i in l if str(i) in ids]) < 3]
    rec("ok" if not short else "WARN", "sound effects: every pool has at least 3 files", ", ".join(short))
    meta = ROOT / "sfx" / "build_meta.json"
    if meta.exists():
        m = json.loads(meta.read_text())
        rec("ok" if m.get("missing", 0) == 0 else "WARN", "sound effects: catalog is complete vs the site listing", f"{m['analysed']} of {m['listed']} listed", ".venv/bin/python scripts/sfx_kit.py build")
    # music
    mus = json.loads((ROOT / "music" / "catalog.json").read_text())["tracks"]
    nokey = [t["id"] for t in mus if not t.get("key")]
    rec("ok" if len(mus) >= 300 and not nokey else "WARN", "licensed music catalog", f"{len(mus)} tracks, {len(nokey)} without key analysis", ".venv/bin/python scripts/music_kit.py build")
    rm = json.loads((ROOT / "music" / "refs" / "catalog.json").read_text())["tracks"] if (ROOT / "music" / "refs" / "catalog.json").exists() else []
    lost = [t["id"] for t in rm if not (ROOT / t["files"]["mix"]).exists()]
    rec("ok" if not lost else "WARN", "reference music files present (local only, not in git)", f"{len(rm)} entries" + (f"; {len(lost)} files missing here" if lost else ""), ".venv/bin/python scripts/extract_audio.py --all --force")
    # finished videos: every project with a final render has its output folder (scripts/publish_output.py fills it)
    missing_out = [p.name for p in sorted((ROOT / "projects").iterdir()) if p.is_dir() and not p.name.startswith("_") and (p / "renders" / f"{p.name}.mp4").exists()
                   and not (ROOT / "output" / p.name / f"{p.name}.mp4").exists()]
    rec("ok" if not missing_out else "WARN", "output: every rendered project has its output folder", ", ".join(missing_out[:4]) if missing_out else "", "python scripts/publish_output.py <slug>")
    # optional abilities (never a failure)
    try:
        import cv2
        rec("ok" if hasattr(cv2, "CascadeClassifier") else "WARN", "footage mode: automatic face finding", "available" if hasattr(cv2, "CascadeClassifier") else
            f"not available in OpenCV {cv2.__version__}: broll_inspect.py needs --keep-clear x0,y0,x1,y1 (optional)", "or install opencv-python-headless<5 in the venv")
    except Exception:
        pass
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        rec("ok", "SAM 2 cut-outs (optional)", "PyTorch and transformers are installed; the model downloads on first use with --allow-download")
    except ImportError as e:
        rec("WARN", "SAM 2 cut-outs (optional)", f"not installed ({e.name} missing): scripts/cutout.py --engine sam is unavailable, GrabCut still works", ".venv/bin/pip install torch transformers   (optional, several hundred MB)")
    # licence snapshot
    lj = ROOT / "music" / "licences.json"
    if lj.exists():
        import datetime
        age = (datetime.date.today() - datetime.date.fromisoformat(json.loads(lj.read_text())["read"])).days
        rec("ok" if age <= 60 else "WARN", "licence snapshot (Mixkit music and sound effects)", f"read {age} days ago", "python scripts/licences.py refresh")
    else:
        rec("WARN", "licence snapshot", "music/licences.json is missing", "python scripts/licences.py refresh")
    # git
    code, out = sh(["git", "-C", str(ROOT), "status", "--porcelain"])
    dirty = len([l for l in out.splitlines() if l.strip()]) if code == 0 else 0
    rec("ok" if dirty == 0 else "WARN", "git: working tree", "clean" if dirty == 0 else f"{dirty} uncommitted change(s)", "git status")
    free = shutil.disk_usage(ROOT).free / 1e9
    rec("ok" if free > 5 else "WARN", "disk space", f"{free:.0f} GB free", "free space: raw/ and projects/*/renders can be deleted")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="skip the network checks")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    check_python()
    check_binaries()
    check_hyperframes()
    if not a.offline:
        check_network()
    check_libraries()
    if a.json:
        print(json.dumps(results, indent=1))
    else:
        for r in results:
            mark = {"ok": "  ok ", "WARN": " WARN", "FAIL": " FAIL"}[r["status"]]
            print(f"{mark}  {r['name']}" + (f": {r['detail']}" if r["detail"] else ""))
            if r["status"] != "ok" and r["fix"]:
                print(f"         fix: {r['fix']}")
        n = {s: sum(1 for r in results if r["status"] == s) for s in ("ok", "WARN", "FAIL")}
        print(f"\n{n['ok']} ok, {n['WARN']} warnings, {n['FAIL']} failures")
    sys.exit(1 if any(r["status"] == "FAIL" for r in results) else 0)


if __name__ == "__main__":
    main()
