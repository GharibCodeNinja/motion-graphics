"""Create a video project: a HyperFrames project plus the spec files the creation flow keeps.

    python scripts/new_project.py <slug> --format 9:16 --duration 15 [--title "..."]

projects/<slug>/
  project.json     stage + decisions so far (the flow can resume from here)
  brief.json       the agency interview answers
  script.md        the accepted script (script.vN.md keep earlier drafts)
  storyboard_prompts.md   only if images are needed
  style_choice.json       which library reference(s) the video is built from and what is borrowed from each
  timeline.json    events used to place SFX
  index.html       the HyperFrames composition (the video itself)
  assets/{footage,images,audio,sfx}/
  renders/
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import datetime

from common import ROOT

PROJECTS = ROOT / "projects"
RES = {"9:16": "portrait", "16:9": "landscape", "1:1": "square"}
STAGES = ["brief", "script", "assets", "style", "audio", "build", "render", "done"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--format", default="9:16", choices=sorted(RES))
    ap.add_argument("--duration", type=float, default=15)
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    if not re.fullmatch(r"_?[a-z0-9][a-z0-9\-]{1,60}", a.slug):
        sys.exit("slug must be lowercase letters, digits and dashes (a leading underscore is for internal test projects)")
    dest = PROJECTS / a.slug
    if dest.exists():
        sys.exit(f"{dest} already exists")
    PROJECTS.mkdir(exist_ok=True)
    env = {**os.environ, "HYPERFRAMES_SKIP_SKILLS": "1"}
    r = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "init", str(dest), "--example", "blank", "--non-interactive",
                        "--skip-transcribe", "--resolution", RES[a.format]], cwd=ROOT, env=env, capture_output=True, text=True)
    if r.returncode != 0 or not (dest / "index.html").exists():
        sys.exit("hyperframes init failed:\n" + (r.stdout + r.stderr)[-800:])
    for d in ("footage", "images", "audio", "sfx"):
        (dest / "assets" / d).mkdir(parents=True, exist_ok=True)
    (dest / "renders").mkdir(exist_ok=True)
    (ROOT / "output" / a.slug).mkdir(parents=True, exist_ok=True)            # finished videos are collected here, one folder per project (scripts/publish_output.py)
    (dest / "project.json").write_text(json.dumps({
        "slug": a.slug, "title": a.title or a.slug, "format": a.format, "duration_s": a.duration, "stage": "brief",
        "created": datetime.date.today().isoformat(), "script_version": 0, "script_accepted": False,
        "images_needed": None, "style": None, "variants_requested": False}, indent=1))
    (dest / "brief.json").write_text(json.dumps({"answers": {}}, indent=1))
    tmpl = ROOT / ".claude" / "skills" / "video" / "templates" / "storyboard.json"
    if tmpl.exists():                       # the starting point of the component-kit build (see scripts/kit_build.py)
        sb = json.loads(tmpl.read_text())
        sb["title"] = a.title or a.slug
        sb["format"] = a.format
        (dest / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=1))
    print(f"[project] created {dest.relative_to(ROOT)} ({a.format}, {a.duration:g}s)" + ("; storyboard.json started" if tmpl.exists() else ""))


if __name__ == "__main__":
    main()
