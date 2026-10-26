"""Tests the frame QA with a composition that contains one deliberate defect per check, and a clean one.

    python scripts/selftest_qa.py
"""
from __future__ import annotations

import json
import shutil
import sys

from common import ROOT
from frame_qa import run

GSAP = ROOT / "scripts" / "vendor" / "gsap-3.14.2.min.js"
P = ROOT / "projects" / "_selftest_qa"


def comp(body: str, dur: float, clips_js: str = "") -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><script src="assets/vendor/gsap.min.js"></script>
<style>*{{margin:0;padding:0}}html,body{{width:1080px;height:1920px;background:#111}}#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#111;color:#fff;font:700 120px Arial}}
.sc{{position:absolute;left:0;top:0;width:1080px;height:1920px}}.t{{position:absolute;white-space:nowrap}}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1080" data-height="1920">{body}</div>
<script>const tl=gsap.timeline({{paused:true}});{clips_js}window.__timelines=window.__timelines||{{}};window.__timelines['main']=tl;tl.seek(0);</script></body></html>"""


def write(html: str, events: list[dict]) -> None:
    if P.exists():
        shutil.rmtree(P)
    (P / "assets" / "vendor").mkdir(parents=True)
    shutil.copy(GSAP, P / "assets" / "vendor" / "gsap.min.js")
    (P / "index.html").write_text(html)
    (P / "timeline.json").write_text(json.dumps({"duration_s": 10, "events": events}))


def kinds(issues, sev=None):
    return sorted({i["kind"] for i in issues if sev is None or i["severity"] == sev})


def main() -> None:
    fails = []
    # ---- defects
    body = ('<div class="clip sc" data-start="0" data-duration="2"><div class="t" style="left:700px;top:600px">OVERFLOWING TEXT</div></div>'                     # runs off the right edge
            '<div class="clip sc" data-start="2" data-duration="2"><div class="t" style="left:100px;top:1700px">IN THE UI ZONE</div></div>'                      # under the Reels interface
            '<div class="clip sc" data-start="4" data-duration="2"><div class="t" style="left:100px;top:800px">COLLIDING</div><div class="t" style="left:140px;top:830px">OVERLAP TEXT</div></div>'
            '<div class="clip sc" data-start="6" data-duration="2"><div class="t" id="hello" style="left:100px;top:800px">HELLO</div></div>')           # visible, then gone before its sound cue
    js = "tl.set('#hello',{opacity:1},0);tl.set('#hello',{opacity:0},6.5);"
    events = [{"t": 7.5, "kind": "slam", "label": "HELLO"}, {"t": 12.0, "kind": "slam", "label": "late"}]
    write(comp(body, 8, js), events)
    issues, _ = run(P, "reels", 25)
    expect = {"cut-off": "error", "platform-zone": "warn", "overlap": "error", "cue-without-picture": "error", "event-range": "error"}
    for kind, sev in expect.items():
        ok = kind in kinds(issues, sev)
        print(("PASS " if ok else "FAIL ") + f"defect detected: {kind} ({sev})")
        if not ok:
            fails.append(kind)
    # ---- a blank first frame
    write(comp('<div class="clip sc" data-start="0.5" data-duration="2"><div class="t" style="left:100px;top:800px">LATE START</div></div>', 3), [])
    issues, _ = run(P, "reels", 25)
    ok = "first-frame" in kinds(issues, "warn")
    print(("PASS " if ok else "FAIL ") + "defect detected: first-frame (warn)")
    if not ok:
        fails.append("first-frame")
    # ---- a clean composition must produce no errors
    clean = '<div class="clip sc" data-start="0" data-duration="3"><div class="t" id="w" style="left:140px;top:700px">ALL GOOD</div></div>'
    write(comp(clean, 3, "tl.fromTo('#w',{opacity:0},{opacity:1,duration:0.1},0);"), [{"t": 1.0, "kind": "slam", "label": "ALL GOOD"}])
    issues, _ = run(P, "reels", 25)
    ok = not [i for i in issues if i["severity"] == "error"]
    print(("PASS " if ok else "FAIL ") + f"clean composition has no errors ({len(issues)} notes: {kinds(issues)})")
    if not ok:
        fails.append("clean composition flagged")
        for i in issues:
            print("   ", i["severity"], i["kind"], i["message"])
    shutil.rmtree(P, ignore_errors=True)
    print("\nQA SELFTEST", "PASSED" if not fails else f"FAILED: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
