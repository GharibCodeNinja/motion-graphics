"""Write a page that plays two versions of a video in sync, to show a client what a revision changed (or what motion blur does).

    python scripts/compare_page.py <slug> [--mode revision|blur] [--a path --b path --labels "Before" "After"]

Default: output/<slug>/compare.html compares the newest earlier version in output/<slug>/previous/ (A, "Before") with the current video (B, "Now"); with no earlier version it
compares the sharp render (A) with the motion-blur render (B). The page sits next to the videos and uses relative paths, so open it from the folder (or send the folder).
Views: side by side, stacked, or a wipe you drag; one play button and one scrubber drive both videos (the second follows the first and is re-synced if it drifts); a sound
selector (A, B or off, so you hear one at a time); markers on the scrubber at each beat of the current version when projects/<slug>/kit_manifest.json exists.
publish_output.py writes it automatically when a project has an earlier version or a blur render.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CSS = """
:root{--bg:#0e1116;--card:#171b22;--ink:#eef1f5;--mute:#9aa4b2;--line:#262c36;--accent:#5aa9ff}
@media (prefers-color-scheme: light){:root:not([data-theme="dark"]){--bg:#f6f7f9;--card:#fff;--ink:#14171c;--mute:#5d6673;--line:#e2e6ec;--accent:#0a7cff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:18px 16px 40px}h1{font-size:22px;margin:0 0 2px}.sub{color:var(--mute);margin:0 0 14px;font-size:14px}
.modes,.ctl{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
button{background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:8px 14px;font:inherit;font-size:14px;cursor:pointer}
button[aria-pressed=true]{background:var(--accent);color:#fff;border-color:var(--accent)}
.stage{display:flex;gap:10px;justify-content:center;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:10px}
.stage.stack{flex-direction:column;align-items:center}.stage figure{margin:0;flex:1 1 0;min-width:0;text-align:center}
.stage video{max-width:100%;max-height:70vh;border-radius:8px;background:#000}.stage figcaption{font-size:13px;color:var(--mute);margin-top:4px}
.stage.stack video{max-height:34vh}
.wipewrap{position:relative;display:none;margin:0 auto;max-width:100%}.wipewrap video{display:block;max-height:70vh;max-width:100%;border-radius:8px}
.wipewrap .top{position:absolute;inset:0;width:100%;height:100%;clip-path:inset(0 0 0 50%)}
.wipewrap .bar{position:absolute;top:0;bottom:0;width:4px;background:#fff;left:50%;transform:translateX(-2px);box-shadow:0 0 0 1px rgba(0,0,0,.4);cursor:ew-resize}
.wipewrap .tag{position:absolute;top:8px;background:rgba(0,0,0,.6);color:#fff;border-radius:6px;padding:2px 8px;font-size:12px}
.scrub{position:relative;height:30px;margin:6px 0}.scrub input{width:100%;margin:0;position:relative;z-index:2}
.scrub .mk{position:absolute;top:0;width:2px;height:12px;background:var(--mute);z-index:1;opacity:.7}.scrub .mk span{position:absolute;top:-16px;left:3px;font-size:10px;white-space:nowrap;color:var(--mute)}
.time{font-variant-numeric:tabular-nums;color:var(--mute);font-size:14px}
"""

JS = """
const A=document.getElementById('a'), B=document.getElementById('b'), A2=document.getElementById('a2'), B2=document.getElementById('b2');
const stage=document.getElementById('stage'), ww=document.getElementById('ww'), top_=document.getElementById('top'), bar=document.getElementById('bar');
const seek=document.getElementById('seek'), tm=document.getElementById('tm'), play=document.getElementById('play');
const vids=[A,B,A2,B2];
let mode='side', snd='off', playing=false;
function layout(){stage.style.display=mode==='wipe'?'none':'flex';stage.classList.toggle('stack',mode==='stack');ww.style.display=mode==='wipe'?'block':'none';document.querySelectorAll('.modes button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===mode))}
document.querySelectorAll('.modes button').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;layout();sound()});
function sound(){const pick=mode==='wipe'?{a:A2,b:B2}:{a:A,b:B};vids.forEach(v=>v.muted=true);if(snd==='a')pick.a.muted=false;if(snd==='b')pick.b.muted=false;document.querySelectorAll('.snd button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.snd===snd))}
document.querySelectorAll('.snd button').forEach(b=>b.onclick=()=>{snd=b.dataset.snd;sound()});
const lead=()=>mode==='wipe'?A2:A, follow=()=>mode==='wipe'?[B2]:[B];
function setT(t){vids.forEach(v=>{try{v.currentTime=t}catch(e){}})}
play.onclick=async()=>{playing=!playing;play.textContent=playing?'Pause':'Play';const act=mode==='wipe'?[A2,B2]:[A,B];if(playing){for(const v of act){try{await v.play()}catch(e){document.getElementById('note').textContent='The browser blocked or could not play the video: '+e.message}}}else act.forEach(v=>v.pause())};
addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();play.onclick()}});
seek.oninput=()=>setT(+seek.value/1000*(lead().duration||0));
function tick(){const L=lead();const d=L.duration||0;if(d){seek.value=String(Math.round(L.currentTime/d*1000));tm.textContent=L.currentTime.toFixed(2)+' / '+d.toFixed(2)+' s'}
  for(const f of follow()){if(Math.abs(f.currentTime-L.currentTime)>0.08&&!seek.matches(':active'))try{f.currentTime=L.currentTime}catch(e){}}requestAnimationFrame(tick)}
tick();
let drag=false;const setWipe=x=>{const r=ww.getBoundingClientRect();const p=Math.max(0,Math.min(1,(x-r.left)/r.width));top_.style.clipPath='inset(0 0 0 '+(p*100)+'%)';bar.style.left=(p*100)+'%'};
bar.onpointerdown=e=>{drag=true;bar.setPointerCapture(e.pointerId)};bar.onpointermove=e=>{if(drag)setWipe(e.clientX)};bar.onpointerup=()=>drag=false;ww.onclick=e=>setWipe(e.clientX);
MARKERS.forEach(([t,l])=>{const d=A.duration||DUR;const m=document.createElement('div');m.className='mk';m.style.left=(t/DUR*100)+'%';m.innerHTML='<span>'+l+'</span>';document.getElementById('mks').appendChild(m)});
layout();sound();
"""


def pick_pair(slug: str, mode: str) -> tuple[Path, Path, str, str]:
    out = ROOT / "output" / slug
    main = out / f"{slug}.mp4"
    prev = sorted((p for p in (out / "previous").glob(f"{slug}.*.mp4")), key=lambda p: p.stat().st_mtime) if (out / "previous").exists() else []     # earlier versions of the MAIN video only
    blur = out / f"{slug}-blur.mp4"
    if mode in ("revision", "auto") and prev and main.exists():
        return prev[-1], main, f"Before ({prev[-1].stem[len(slug) + 1:] or 'earlier version'})", "Now"
    if mode in ("blur", "auto") and blur.exists() and main.exists():
        return main, blur, "Sharp", "With motion blur"
    raise SystemExit(f"nothing to compare for {slug}: it needs an earlier version in output/{slug}/previous/ (after a changed render) or a motion-blur render ({slug}-blur.mp4)")


def write(slug: str, mode: str = "auto", a: Path | None = None, b: Path | None = None, labels: tuple[str, str] | None = None, out_name: str = "compare.html") -> Path:
    out = ROOT / "output" / slug
    if a and b:
        la, lb = labels or ("A", "B")
    else:
        a, b, la, lb = pick_pair(slug, mode)
        if labels:
            la, lb = labels
    rel = lambda p: p.resolve().relative_to(out.resolve()).as_posix()
    man = ROOT / "projects" / slug / "kit_manifest.json"
    markers = [[round(x["start"], 2), x["id"]] for x in json.loads(man.read_text())["beats"]] if man.exists() else []
    dur = 0.0
    try:
        import subprocess
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(b)], capture_output=True, text=True).stdout.strip() or 0)
    except Exception:
        pass
    title = f"{slug}: {la} against {lb}"
    vid = lambda i, p, muted=True: f'<video id="{i}" src="{html.escape(rel(p))}" preload="auto" playsinline {"muted" if muted else ""}></video>'
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>{CSS}</style></head><body><div class="wrap">
<h1>{html.escape(slug)}</h1><p class="sub">{html.escape(la)} on the left or top, {html.escape(lb)} on the right or bottom. One play button drives both; pick which one you hear.</p>
<div class="modes"><button data-mode="side" aria-pressed="true">Side by side</button><button data-mode="stack" aria-pressed="false">Stacked</button><button data-mode="wipe" aria-pressed="false">Wipe</button></div>
<div class="stage" id="stage"><figure>{vid("a", a)}<figcaption>{html.escape(la)}</figcaption></figure><figure>{vid("b", b)}<figcaption>{html.escape(lb)}</figcaption></figure></div>
<div class="wipewrap" id="ww">{vid("a2", a)}<div class="top" id="top">{vid("b2", b)}</div><span class="tag" style="left:8px">{html.escape(la)}</span><span class="tag" style="right:8px">{html.escape(lb)}</span><div class="bar" id="bar"></div></div>
<div class="scrub" id="mks"><input type="range" id="seek" min="0" max="1000" value="0"></div>
<div class="ctl"><button id="play">Play</button><span class="time" id="tm">0.00 / 0.00 s</span><span class="snd">Sound: <button data-snd="off" aria-pressed="true">off</button><button data-snd="a" aria-pressed="false">{html.escape(la)}</button><button data-snd="b" aria-pressed="false">{html.escape(lb)}</button></span></div>
<p class="sub" id="note">Space plays and pauses. Markers on the scrubber are the beats of the current version.</p></div>
<script>const MARKERS={json.dumps(markers)};const DUR={dur or 1};{JS}</script></body></html>"""
    dest = out / out_name
    dest.write_text(page)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--mode", default="auto", choices=["auto", "revision", "blur"])
    ap.add_argument("--a")
    ap.add_argument("--b")
    ap.add_argument("--labels", nargs=2)
    ap.add_argument("--out", default="compare.html")
    x = ap.parse_args()
    p = write(x.slug, x.mode, Path(x.a) if x.a else None, Path(x.b) if x.b else None, tuple(x.labels) if x.labels else None, x.out)
    print(f"[compare] {p}")


if __name__ == "__main__":
    main()
