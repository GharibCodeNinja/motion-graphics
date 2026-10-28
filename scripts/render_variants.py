"""Render a project once, or (only when the client asked for variants) several editing-style variants at the same time.

    python scripts/render_variants.py <slug>                       # one render of projects/<slug>/index.html
    python scripts/render_variants.py <slug> --variants a,b,c      # parallel renders of projects/<slug>/variants/<id>/
    python scripts/render_variants.py <slug> --make-variant <id>   # scaffold variants/<id>/ from the main project

A variant is a full HyperFrames project that shares the script, assets, music and SFX plan of the main project
(assets are symlinked) but has its own index.html built from a different library style. Variants are never created
unless the client asks for them. Concurrency is capped by free memory because each render runs headless Chrome.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import ROOT

PROJECTS = ROOT / "projects"
HF = "hyperframes@0.8.189"


def free_gb() -> float:
    try:
        out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
        page = int(re.search(r"page size of (\d+)", out).group(1))
        pages = sum(int(re.search(rf"Pages {k}:\s+(\d+)", out).group(1)) for k in ("free", "inactive", "speculative"))
        return pages * page / 1e9
    except Exception:
        return 4.0


def make_variant(slug: str, vid: str) -> Path:
    main, dest = PROJECTS / slug, PROJECTS / slug / "variants" / vid
    if dest.exists():
        sys.exit(f"{dest} already exists")
    dest.mkdir(parents=True)
    for f in ("hyperframes.json", "package.json", "meta.json", "timeline.json", "sfx_plan.json", "sfx_audio.html", "script.md", "style_choice.json", "index.html"):
        if (main / f).exists():
            shutil.copy(main / f, dest / f)
    (dest / "assets").symlink_to(Path("..") / ".." / "assets")
    (dest / "variant.json").write_text(json.dumps({"style_id": vid, "note": "index.html is a copy of the main composition; rewrite it in this style"}, indent=1))
    print(f"[variant] scaffolded {dest.relative_to(ROOT)} (assets shared with the main project)")
    return dest


def render_one(proj: Path, out: Path, workers: int, quality: str, fps: int | None = None) -> dict:
    t0 = time.time()
    log = out.with_suffix(".log")
    cmd = ["npx", "-y", HF, "render", "-o", str(out), "-w", str(workers), "-q", quality] + (["-f", str(fps)] if fps else [])
    r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True)
    log.write_text(r.stdout + r.stderr)
    ok = r.returncode == 0 and out.exists()
    info = {}
    if ok:
        p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration", "-of", "json", str(out)], capture_output=True, text=True)
        st = json.loads(p.stdout)["streams"]
        v = next((s for s in st if s["codec_type"] == "video"), {})
        info = {"size": f'{v.get("width")}x{v.get("height")}', "duration": round(float(v.get("duration", 0)), 2), "audio": any(s["codec_type"] == "audio" for s in st),
                "mb": round(out.stat().st_size / 1e6, 1)}
    return {"project": proj.name, "out": str(out), "ok": ok, "secs": round(time.time() - t0, 1), **info}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--variants", help="comma separated variant ids (only when the client asked for variants)")
    ap.add_argument("--make-variant")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--quality", default="standard", choices=["draft", "standard", "high"])
    ap.add_argument("--fps", type=int, help="frame rate of the render (default: the composition's, 30). 60 is smoother for fast motion; check the platform accepts it. Combine with scripts/motion_blur.py --fps 60 for a 60 fps blurred version (240 fps capture)")
    ap.add_argument("--skip-qa", action="store_true", help="render even if the frame QA finds errors")
    ap.add_argument("--platform", default="reels", choices=["reels", "none"], help="interface zones the frame QA keeps text out of (vertical videos)")
    a = ap.parse_args()
    main_dir = PROJECTS / a.slug
    if not main_dir.exists():
        sys.exit(f"no project {main_dir}")
    if a.make_variant:
        make_variant(a.slug, a.make_variant)
        return
    renders = main_dir / "renders"
    renders.mkdir(exist_ok=True)
    if not a.skip_qa:                                   # gate: errors in the frame QA (text cut off, colliding, cues without picture) stop the render
        from frame_qa import run as qa_run
        targets = [main_dir] if not a.variants else [main_dir / "variants" / v.strip() for v in a.variants.split(",") if v.strip()]
        for tdir in targets:
            if not (tdir / "index.html").exists():
                continue
            issues, _ = qa_run(tdir, a.platform, 25)
            errs = [i for i in issues if i["severity"] == "error"]
            warns = [i for i in issues if i["severity"] == "warn"]
            print(f"[qa] {tdir.name}: {len(errs)} error(s), {len(warns)} warning(s)")
            for i in errs:
                print(f"     ERROR {i['kind']}: {i['message']}")
            if errs:
                sys.exit(f"[qa] not rendering {tdir.name}: fix the errors above (or pass --skip-qa)")
    if not a.variants:
        res = [render_one(main_dir, renders / f"{a.slug}.mp4", 4, a.quality, a.fps)]
    else:
        ids = [v.strip() for v in a.variants.split(",") if v.strip()]
        for v in ids:
            if not (main_dir / "variants" / v / "index.html").exists():
                sys.exit(f"variant {v} has no index.html; scaffold it first with --make-variant {v}")
        conc = max(1, min(a.concurrency, int(free_gb() // 1.8), len(ids)))
        print(f"[render] {len(ids)} variants, {conc} at a time (free memory about {free_gb():.1f} GB)")
        workers = 2 if conc > 1 else 4
        with ThreadPoolExecutor(conc) as ex:
            res = list(ex.map(lambda v: render_one(main_dir / "variants" / v, renders / f"{a.slug}--{v}.mp4", workers, a.quality, a.fps), ids))
    for r in res:
        print(("OK   " if r["ok"] else "FAIL ") + json.dumps(r))
    if any(r["ok"] for r in res):                      # every finished render is copied into output/<slug>/ (one folder per project)
        from publish_output import publish
        publish(a.slug)
    sys.exit(0 if all(r["ok"] for r in res) else 1)


if __name__ == "__main__":
    main()
