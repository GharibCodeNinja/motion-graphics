"""Build a page to listen to every planned sound effect, swap the ones you do not like, and teach the library what never to use again.

    python scripts/sfx_audition.py <project-dir>          ->  projects/<slug>/audition/index.html   (open it in a browser on this machine)

For each effect in sfx_plan.json: when it plays and what it is for, the file used (with a play button), up to 8 alternatives from the same pool (each playable), "let the
model decide" (another file from the pool), "never use this file" (stored in sfx/rejected.json: it is skipped in every pool of every later project), and a button that plays
the CURRENT MIX from a second before the effect, so you hear it in context. Choices are kept in the browser as you click. "Download swaps.json", then:

    python scripts/sfx_plan.py projects/<slug> --profile <profile> --swaps swaps.json && python scripts/mixdown.py projects/<slug>

The page plays files from this repository's sfx/ folder by relative path, so it works when opened from disk here; it is not meant to be published. Slots (event.layer) are
stable while the timeline's events are: change the storyboard's events and re-plan, and earlier swaps no longer line up (the page warns).
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#14171c;--mute:#5d6673;--line:#e2e6ec;--accent:#0a7cff;--bad:#c5221f;--chip:#eef2f7}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0e1116;--card:#171b22;--ink:#eef1f5;--mute:#9aa4b2;--line:#262c36;--accent:#5aa9ff;--bad:#ff6b66;--chip:#202632}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:20px 16px 110px}h1{font-size:24px;margin:0 0 4px}.sub{color:var(--mute);margin:0 0 16px}
.ev{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin:0 0 14px}
.eh{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline;margin-bottom:8px}.eh b{font-size:17px}.eh span{color:var(--mute);font-size:13px}
.layer{border-top:1px solid var(--line);padding:10px 0}.layer:first-of-type{border-top:0}
.cur{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.name{font-weight:600}.pool{background:var(--chip);border-radius:999px;padding:2px 10px;font-size:12px;color:var(--mute)}
.alts{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px;margin-top:8px}
label.alt{display:flex;gap:8px;align-items:center;border:1px solid var(--line);border-radius:10px;padding:6px 8px;font-size:14px;cursor:pointer}
label.alt:has(input:checked){border-color:var(--accent);background:var(--chip)}
button{background:var(--chip);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:4px 10px;font:inherit;font-size:13px;cursor:pointer}
button.go{background:var(--accent);color:#fff;border:0;border-radius:10px;padding:10px 16px;font-size:16px}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:10px 16px;display:flex;gap:10px;align-items:center;justify-content:space-between}
.hint{color:var(--mute);font-size:13px}.rej{color:var(--bad);font-size:13px;display:flex;gap:6px;align-items:center}
"""

JS = """
const KEY='audition:'+document.title; let S={swaps:{},reject:[]};
try{S=JSON.parse(localStorage.getItem(KEY)||'{"swaps":{},"reject":[]}')}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){};count()};
let cur=null;
function play(src,from){if(cur){cur.pause()}cur=new Audio(src);if(from){cur.currentTime=from}cur.play().catch(()=>{document.getElementById('hint').textContent='Could not play '+src+' (the file is not on this machine?)'})}
document.querySelectorAll('[data-play]').forEach(b=>b.onclick=()=>play(b.dataset.play,+b.dataset.from||0));
document.querySelectorAll('input[type=radio]').forEach(r=>{const slot=r.name; if(S.swaps[slot]===r.value)r.checked=true; r.onchange=()=>{if(r.value==='keep')delete S.swaps[slot];else S.swaps[slot]=r.value;save()}});
document.querySelectorAll('input[type=checkbox]').forEach(c=>{if(S.reject.includes(c.value))c.checked=true; c.onchange=()=>{S.reject=S.reject.filter(x=>x!==c.value);if(c.checked)S.reject.push(c.value);save()}});
function count(){document.getElementById('count').textContent=Object.keys(S.swaps).length+' swap(s), '+S.reject.length+' file(s) to never use'}
document.getElementById('dl').onclick=()=>{const b=new Blob([JSON.stringify({swaps:S.swaps,reject:S.reject,project:document.title},null,1)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='swaps.json';a.click()};
count();
"""


def main() -> None:
    proj = Path(sys.argv[1])
    plan = json.loads((proj / "sfx_plan.json").read_text())["effects"]
    cat = {c["id"]: c for c in json.loads((ROOT / "sfx" / "catalog.json").read_text())["effects"]}
    pools = {k: list(map(str, v)) for k, v in json.loads((ROOT / "sfx" / "pools.json").read_text()).items() if not k.startswith("_")}
    rj = ROOT / "sfx" / "rejected.json"
    rejected = set(map(str, json.loads(rj.read_text()).get("ids", []))) if rj.exists() else set()
    rel = lambda f: "../../../" + f                              # projects/<slug>/audition/index.html -> repository root
    mix = "../assets/audio/mix.wav"
    has_mix = (proj / "assets" / "audio" / "mix.wav").exists()
    by_event: dict[int, list[dict]] = {}
    for e in plan:
        if "slot" not in e:
            raise SystemExit("sfx_plan.json has no slots: re-run `python scripts/sfx_plan.py` (it is from an older version)")
        by_event.setdefault(e["event"], []).append(e)
    cards = ""
    for ei, layers in sorted(by_event.items()):
        main_ = layers[0]
        t = main_["t"]
        head = (f'<div class="eh"><b>{t:.2f}s</b><span>{html.escape(main_["kind"])} · {html.escape(main_.get("sound", ""))}'
                + (f" · {html.escape(str(main_['label']))}" if main_.get("label") else "") + "</span>"
                + (f'<button data-play="{mix}" data-from="{max(0, t - 1):.2f}">hear the mix from {max(0, t - 1):.1f}s</button>' if has_mix else "") + "</div>")
        body = ""
        for e in sorted(layers, key=lambda x: x["slot"]):
            c = cat.get(str(e["sfx_id"]), {})
            alts = [i for i in pools.get(e["pool"], []) if i != str(e["sfx_id"]) and i not in rejected and i in cat and not cat[i].get("foley")]
            alts.sort(key=lambda i: abs(cat[i]["dur_s"] - c.get("dur_s", 0)))
            slot = html.escape(e["slot"])
            opts = f'<label class="alt"><input type="radio" name="{slot}" value="keep" checked> keep this one</label><label class="alt"><input type="radio" name="{slot}" value="auto"> let the model decide</label>'
            for i in alts[:8]:
                a = cat[i]
                opts += (f'<label class="alt"><input type="radio" name="{slot}" value="{html.escape(i)}"><button type="button" data-play="{rel(a["file"])}">▶</button>'
                         f'<span>{html.escape(a["title"][:34])} <small>({a["dur_s"]:.1f}s)</small></span></label>')
            body += (f'<div class="layer"><div class="cur"><button data-play="{rel(e["file"])}">▶</button><span class="name">{html.escape(str(e["title"])[:48])}</span>'
                     f'<span class="pool">{html.escape(e["pool"])}{" · layer" if e.get("layer") else ""}{" · swapped" if e.get("swapped") else ""}</span>'
                     f'<label class="rej"><input type="checkbox" value="{html.escape(str(e["sfx_id"]))}"> never use this file</label></div><div class="alts">{opts}</div></div>')
        cards += f'<section class="ev">{head}{body}</section>'
    title = html.escape(proj.name)
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{CSS}</style></head><body><div class="wrap">'
            f'<h1>Sound audition: {title}</h1><p class="sub">Play each effect, pick another from the same pool, or let the model decide. "Never use this file" is remembered for every later project. Then download swaps.json and re-plan.</p>'
            f'{cards}</div><div class="bar"><span class="hint" id="hint"><span id="count"></span>. Re-plan: sfx_plan.py ... --swaps swaps.json, then mixdown.py</span><button class="go" id="dl">Download swaps.json</button></div><script>{JS}</script></body></html>')
    out = proj / "audition"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(page)
    print(f"[audition] {len(by_event)} effects, {len(plan)} layers -> {out / 'index.html'} ({len(page) / 1000:.0f} KB; plays files by relative path, open it on this machine)")


if __name__ == "__main__":
    main()
