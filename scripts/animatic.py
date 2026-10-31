"""Build the animatic: a page the client approves BEFORE the audio is mixed and the video is rendered.

    python scripts/animatic.py <project-dir> [--fps 10]

Needs a built kit project (kit_manifest.json from kit_build.py). For every beat it shows: the time range, the visual concept (what the viewer sees and
why), three real frames from the composition, every piece of on-screen text, the planned sounds, and a comment box. The client can leave a note per
beat and copy all notes with one button. Output:
    projects/<slug>/animatic/animatic.html     one self-contained file (images embedded), light and dark themes, works on a phone
    projects/<slug>/animatic/contact_sheet.jpg all key frames in one picture with beat labels (for a quick look in a terminal or chat)

Publish the page with the Artifact tool when the client is remote, or open it locally.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from frame_qa import analyse, run
from visual_regression import snapshot

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#14171c;--mute:#5d6673;--line:#e2e6ec;--accent:#0a7cff;--ok:#0f9d58;--warn:#b26a00;--err:#c5221f;--chip:#eef2f7}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0e1116;--card:#171b22;--ink:#eef1f5;--mute:#9aa4b2;--line:#262c36;--accent:#5aa9ff;--ok:#4cc38a;--warn:#e0a23b;--err:#ff6b66;--chip:#202632}}
:root[data-theme="dark"]{--bg:#0e1116;--card:#171b22;--ink:#eef1f5;--mute:#9aa4b2;--line:#262c36;--accent:#5aa9ff;--ok:#4cc38a;--warn:#e0a23b;--err:#ff6b66;--chip:#202632}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:20px 16px 90px}
h1{font-size:26px;margin:0 0 4px}.sub{color:var(--mute);margin:0 0 18px}
.top{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px}.pill{background:var(--chip);border-radius:999px;padding:4px 12px;font-size:13px}
.pill.ok{color:var(--ok)}.pill.warn{color:var(--warn)}.pill.err{color:var(--err)}
.beat{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin:0 0 16px}
.bh{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline;margin-bottom:6px}.bh b{font-size:17px}.bh span{color:var(--mute);font-size:13px}
.concept{margin:4px 0 12px}
.frames{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:12px}.frames img{width:100%;border-radius:8px;border:1px solid var(--line);display:block}
.row{margin:6px 0;font-size:14px}.row small{color:var(--mute);display:block;text-transform:uppercase;letter-spacing:.04em;font-size:11px;margin-bottom:2px}
.txt{display:flex;flex-wrap:wrap;gap:6px}.txt span{background:var(--chip);border-radius:8px;padding:3px 9px;font-size:15px}
textarea{width:100%;min-height:54px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);padding:8px 10px;font:inherit;margin-top:8px;resize:vertical}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:10px 16px;display:flex;gap:10px;align-items:center;justify-content:space-between}
button{background:var(--accent);color:#fff;border:0;border-radius:10px;padding:10px 16px;font:inherit;cursor:pointer}.hint{color:var(--mute);font-size:13px}
@media (max-width:560px){.frames{grid-template-columns:repeat(3,1fr);gap:5px}h1{font-size:22px}}
"""

JS = """
const KEY='animatic:'+document.title;
const areas=[...document.querySelectorAll('textarea')];
try{const s=JSON.parse(localStorage.getItem(KEY)||'{}');areas.forEach(a=>{if(s[a.dataset.id])a.value=s[a.dataset.id]})}catch(e){}
areas.forEach(a=>a.addEventListener('input',()=>{try{const s={};areas.forEach(x=>{if(x.value.trim())s[x.dataset.id]=x.value});localStorage.setItem(KEY,JSON.stringify(s))}catch(e){}}));
document.getElementById('copy').addEventListener('click',async()=>{
  const lines=areas.filter(a=>a.value.trim()).map(a=>a.dataset.id+': '+a.value.trim());
  const text=lines.length?lines.join('\\n'):'No changes: approved as shown.';
  try{await navigator.clipboard.writeText(text);document.getElementById('hint').textContent='Copied '+(lines.length||'no')+' note(s). Paste them in the chat.'}catch(e){window.prompt('Copy your notes:',text)}
});
"""


def jpg_b64(path: Path, width: int = 330) -> str:
    im = cv2.imread(str(path))
    im = cv2.resize(im, (width, int(im.shape[0] * width / im.shape[1])), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 78])
    return base64.b64encode(buf.tobytes()).decode()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--fps", type=int, default=10)
    ap.add_argument("--platform", default="reels")
    ap.add_argument("--draft", action="store_true", help="also render a quick draft video (animatic/draft.mp4) so the client can judge the camera and the motion, which stills cannot show")
    a = ap.parse_args()
    project = Path(a.project)
    man = json.loads((project / "kit_manifest.json").read_text())
    beats = man["beats"]
    times = sorted({t for b in beats for t in b["key_times"]})
    shots = snapshot(project, times)
    snap = lambda t: shots[min(shots, key=lambda k: abs(k - t))]
    issues, data = run(project, a.platform, a.fps)
    events = json.loads((project / "timeline.json").read_text())["events"]
    errs = [i for i in issues if i["severity"] == "error"]
    warns = [i for i in issues if i["severity"] == "warn"]
    out = project / "animatic"
    out.mkdir(exist_ok=True)

    from direction_audit import audit
    findings = audit(project)
    draft = out / "draft.mp4"
    if a.draft:
        import subprocess
        r = subprocess.run(["npx", "-y", "hyperframes@0.8.189", "render", "-o", str(draft.resolve()), "-q", "draft"], cwd=project, capture_output=True, text=True)
        if r.returncode != 0 or not draft.exists():
            print("[animatic] draft render failed:", (r.stderr or r.stdout)[-200:])
    cards, sheet_tiles = "", []
    for b in beats:
        texts, seen = [], set()
        for s in data["samples"]:
            if b["start"] <= s["t"] < b["end"]:
                for it in s["items"]:
                    if it["fs"] >= 28 and it["op"] >= 0.5 and it["text"] not in seen and len(it["text"]) > 1:
                        seen.add(it["text"])
                        texts.append(it["text"])
        ev = [e for e in events if b["start"] - 0.01 <= e["t"] < b["end"]]
        names = Counter((e.get("sound") or e["kind"]) for e in ev)
        sounds = ", ".join(f"{n}" + (f" x{c}" if c > 1 else "") for n, c in names.most_common(7))
        imgs = "".join(f'<img alt="{html.escape(b["id"])} at {t:.1f}s" src="data:image/jpeg;base64,{jpg_b64(snap(t))}">' for t in b["key_times"][:3])
        accept = "".join(f'<div class="row"><small>Accepted on purpose</small>{html.escape(k)}: {html.escape(w)}</div>' for k, w in (b.get("accept") or {}).items())
        cards += f"""<section class="beat" id="{html.escape(b['id'])}">
<div class="bh"><b>{html.escape(b['id'])}</b><span>{b['start']:.1f}s to {b['end']:.1f}s ({b['end'] - b['start']:.1f}s) · {html.escape(b['component'])}</span></div>
<p class="concept">{html.escape(b['concept'])}</p>
<div class="frames">{imgs}</div>
<div class="row"><small>On-screen text</small><div class="txt" dir="auto">{''.join(f'<span dir="auto">{html.escape(t)}</span>' for t in texts[:10]) or '<span>(none)</span>'}</div></div>
<div class="row"><small>Look and motion</small>style: {html.escape(str(b.get('style') or 'video default'))} · camera: {'travels along a path (pans, tilts, zooms)' if b.get('camera') == 'path' else 'no path of its own'} · scene change in: {html.escape(str(b.get('transition_in', 'auto')))}</div>
<div class="row"><small>Sound plan ({len(ev)} cues)</small>{html.escape(sounds) or 'none'}</div>{accept}
<textarea data-id="{html.escape(b['id'])}" placeholder="Anything to change in this beat? (leave empty to approve)"></textarea></section>"""
        for t in b["key_times"][:3]:
            sheet_tiles.append((b["id"], t, snap(t)))

    title = (project / "project.json").exists() and json.loads((project / "project.json").read_text()).get("title") or project.name
    status = [f'<span class="pill">{man["duration"]:.1f}s · {len(beats)} beats</span>', f'<span class="pill">{len(events)} sound cues</span>']
    status.append(f'<span class="pill {"err" if errs else "ok"}">frame QA: {len(errs)} error(s), {len(warns)} warning(s)</span>')
    review_box = ""
    if findings:
        review_box += '<div class="row" style="border-left:4px solid #d98324"><small>Direction audit: resolve or accept each before approving</small>' + "".join(
            f'<div><b>{html.escape(f["code"])}</b>{(" [" + html.escape(f["beat"]) + "]") if f["beat"] else ""}: {html.escape(f["message"])}</div>' for f in findings) + "</div>"
    if draft.exists():
        review_box += '<div class="row"><small>Motion draft (low quality): watch it, stills cannot show the camera</small><video src="draft.mp4" controls style="max-width:100%;max-height:70vh"></video></div>'
    else:
        review_box += '<div class="row"><small>Stills only</small>This page shows frames, not movement. Camera moves, zooms and transitions need a motion draft: run the animatic with --draft before approving a look that depends on movement.</div>'
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Animatic review</title><style>{CSS}</style></head><body><div class="wrap">
<h1>{html.escape(str(title))}</h1><p class="sub">The video as it will look and sound, beat by beat. Approve it as it is, or write what to change under any beat.</p>
<div class="top">{''.join(status)}</div>{review_box}{cards}</div>
<div class="bar"><span class="hint" id="hint">Notes are saved in this browser as you type.</span><button id="copy">Copy my notes</button></div>
<script>{JS}</script></body></html>"""
    (out / "animatic.html").write_text(page)

    # contact sheet for a quick look
    tw = 270
    tiles = []
    for bid, t, p in sheet_tiles:
        im = cv2.imread(str(p))
        im = cv2.resize(im, (tw, int(im.shape[0] * tw / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.rectangle(im, (0, 0), (tw, 22), (0, 0, 0), -1)
        cv2.putText(im, f"{bid} {t:.1f}s", (5, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        tiles.append(im)
    cols = 9
    h = max(t.shape[0] for t in tiles)
    rows = [np.hstack([cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 0, cv2.BORDER_CONSTANT) for t in tiles[i:i + cols]] + [np.zeros((h, tw, 3), np.uint8)] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
    cv2.imwrite(str(out / "contact_sheet.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 82])
    size = (out / "animatic.html").stat().st_size / 1e6
    print(f"[animatic] {len(beats)} beats, {len(times)} frames -> {out / 'animatic.html'} ({size:.1f} MB), contact sheet {out / 'contact_sheet.jpg'}")


if __name__ == "__main__":
    main()
