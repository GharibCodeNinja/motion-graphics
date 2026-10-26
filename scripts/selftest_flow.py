"""End-to-end check of the video creation plumbing (not the creative decisions).

    python scripts/selftest_flow.py

Scaffolds a throwaway project, validates a script, writes storyboard prompts (and checks none are written when
no image is needed), ranks styles, authors a small composition with a riser and a drop, plans SFX, renders it,
verifies the render, then scaffolds a variant and renders both at the same time. Everything lives in
projects/_selftest, which is git-ignored.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from common import ROOT

PY = [str(ROOT / ".venv" / "bin" / "python"), "-W", "ignore"]
S = ROOT / "scripts"
P = ROOT / "projects" / "_selftest"
fails = []


def step(name, cmd, expect_ok=True, cwd=ROOT):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    ok = (r.returncode == 0) == expect_ok
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)
        print((r.stdout + r.stderr)[-900:])
    return r


def py(script, *args, **kw):
    return step(f"{script} {' '.join(args)[:50]}", PY + [str(S / script), *args], **kw)


if P.exists():
    shutil.rmtree(P)

py("new_project.py", "_selftest", "--format", "9:16", "--duration", "8")

SCRIPT = """---
title: "Selftest"
format: 9:16
duration_s: 8
voiceover: none
version: 1
---
# Selftest
## Beats
| # | time | voiceover | on-screen text | visual | sfx | asset |
|---|------|-----------|----------------|--------|-----|-------|
| 1 | 0.0-1.5 | | HEY | big word | whoosh | html |
| 2 | 1.5-3.0 | | STOP SCROLLING | stacked words | slam | html |
| 3 | 3.0-5.0 | | | isolated product cutout on a pedestal | riser | gen:product-hero |
| 4 | 5.0-8.0 | | BUY NOW | product reveal and end card | drop | html |
## CTA
Buy now.
"""
(P / "script.md").write_text(SCRIPT)
r = py("script_check.py", str(P))
py("script_check.py", str(P), "--json")
py("storyboard_prompts.py", str(P), "--style", "mono-beat-flip-kinetic-type")
print("PASS storyboard written" if (P / "storyboard_prompts.md").exists() else "FAIL storyboard missing")
if not (P / "storyboard_prompts.md").exists():
    fails.append("storyboard written")
# a script with no generated assets must not produce prompts
(P / "storyboard_prompts.md").unlink()
(P / "script.md").write_text(SCRIPT.replace("gen:product-hero", "html"))
py("storyboard_prompts.py", str(P))
if (P / "storyboard_prompts.md").exists():
    fails.append("storyboard must not be written when no image is needed")
    print("FAIL storyboard written although not needed")
else:
    print("PASS no storyboard when no image is needed")
# a broken script must fail validation
(P / "script.md").write_text(SCRIPT.replace("3.0-5.0", "3.5-5.0"))
py("script_check.py", str(P), expect_ok=False)
(P / "script.md").write_text(SCRIPT.replace("gen:product-hero", "html"))

(P / "brief.json").write_text(json.dumps({"answers": {"niches": ["marketing-and-branding"], "topic": "stop scrolling brand standout", "format": "9:16",
                                                      "energy": 7, "tone": ["bold"], "voiceover": False, "duration_s": 8}}))
py("rank_styles.py", str(P), "--top", "3")

# composition: black/cyan flips, words, a riser into a drop at 5.0
events = [{"t": 0.0, "kind": "slam", "intensity": 2, "label": "HEY"}, {"t": 1.5, "kind": "transition"}, {"t": 1.55, "kind": "slam", "intensity": 3},
          {"t": 2.5, "kind": "pop"}, {"t": 3.0, "t_end": 5.0, "kind": "riser"}, {"t": 5.0, "kind": "drop", "intensity": 3}, {"t": 5.0, "kind": "slam", "intensity": 3},
          {"t": 6.0, "kind": "click"}, {"t": 6.5, "kind": "click"}, {"t": 7.0, "kind": "notify"}]
(P / "timeline.json").write_text(json.dumps({"duration_s": 8, "vo_segments": [], "events": events}))
music = ROOT / "studio" / "assets" / "audio" / "836.mp3"
spec = {"duration_s": 8}
if music.exists():
    shutil.copy(music, P / "assets" / "audio" / "track.mp3")
    spec["music"] = {"file": "assets/audio/track.mp3", "start": 11.027, "gain_db": "auto"}
(P / "audio.json").write_text(json.dumps(spec))
py("sfx_plan.py", str(P), "--profile", "punchy")
py("mixdown.py", str(P))
audio_tag = (P / "mix_audio.html").read_text()
HTML = f"""<!doctype html><html><head><meta charset="UTF-8"/><meta name="viewport" content="width=1080, height=1920"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:1080px;height:1920px;overflow:hidden;background:#0A0A0A}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:'Arial Black',Arial,sans-serif;background:#0A0A0A}}
.w{{position:absolute;left:0;top:0;width:1080px;height:1920px;display:flex;align-items:center;justify-content:center;font-size:230px;color:#fff;text-align:center;line-height:.95}}
#bg{{position:absolute;left:0;top:0;width:1080px;height:1920px;background:#0A0A0A}}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="8" data-width="1080" data-height="1920">
<div id="bg"></div>
<div class="clip w" id="a" data-start="0" data-duration="1.5" data-track-index="1">HEY</div>
<div class="clip w" id="b" data-start="1.5" data-duration="1.5" data-track-index="1" style="color:#0A0A0A;font-size:120px">STOP<br>SCROLLING</div>
<div class="clip w" id="c" data-start="3" data-duration="2" data-track-index="1" style="font-size:120px">WAIT FOR IT</div>
<div class="clip w" id="d" data-start="5" data-duration="3" data-track-index="1" style="color:#0A0A0A;font-size:200px;line-height:1.1">BUY<br>NOW</div>
{audio_tag}
</div>
<script>
const tl = gsap.timeline({{paused:true}});
tl.set('#bg',{{backgroundColor:'#0A0A0A'}},0);
tl.set('#bg',{{backgroundColor:'#CBEEF6'}},1.5);
tl.set('#bg',{{backgroundColor:'#0A0A0A'}},3);
tl.set('#bg',{{backgroundColor:'#FF2A2A'}},5);
tl.fromTo('#a',{{scale:1.4}},{{scale:1,duration:.1,ease:'power4.out'}},0);
tl.fromTo('#b',{{scale:1.4,opacity:0}},{{scale:1,opacity:1,duration:.1,ease:'power4.out'}},1.5);
tl.fromTo('#c',{{scale:.9}},{{scale:1.12,duration:2,ease:'none'}},3);
tl.fromTo('#d',{{scale:1.5,opacity:0}},{{scale:1,opacity:1,duration:.1,ease:'power4.out'}},5);
window.__timelines = window.__timelines || {{}};
window.__timelines['main'] = tl; tl.seek(0);
</script></body></html>"""
(P / "index.html").write_text(HTML)
r = step("hyperframes check", ["npx", "-y", "hyperframes@0.8.189", "check"], cwd=P)
if "error(s)" in r.stdout:
    print("   ", [l.strip() for l in r.stdout.splitlines() if "error(s)" in l][:3])

py("render_variants.py", "_selftest")
py("verify_render.py", str(P), str(P / "renders" / "_selftest.mp4"))

# variants: only when asked
py("render_variants.py", "_selftest", "--make-variant", "alt")
vi = P / "variants" / "alt" / "index.html"
vi.write_text(vi.read_text().replace("#FF2A2A", "#2F4BFF"))
py("render_variants.py", "_selftest", "--make-variant", "alt2")
vi2 = P / "variants" / "alt2" / "index.html"
vi2.write_text(vi2.read_text().replace("#FF2A2A", "#C8FF00"))
r = py("render_variants.py", "_selftest", "--variants", "alt,alt2", "--concurrency", "2")
print("   ", [l for l in r.stdout.splitlines() if l.startswith("[render]")])
py("verify_render.py", str(P / "variants" / "alt"), str(P / "renders" / "_selftest--alt.mp4"))
py("verify_render.py", str(P / "variants" / "alt2"), str(P / "renders" / "_selftest--alt2.mp4"))
step("audio extraction (ground truth)", PY + [str(S / "selftest_audio.py")])
step("frame QA (planted defects)", PY + [str(S / "selftest_qa.py")])
step("component kit (quick)", PY + [str(S / "selftest_kit.py"), "--quick"])
print("\nSELFTEST", "PASSED" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
