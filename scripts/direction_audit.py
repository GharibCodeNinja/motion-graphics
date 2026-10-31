"""Direction audit: does the video carry out the creative direction, or only pass the technical gates?

    python scripts/direction_audit.py projects/<slug>        (also runs after every kit_build and is printed at the top of the animatic)

The frame QA proves nothing is cut off and the HyperFrames check proves the page is valid; neither can tell that a video is one reference style all the way through,
that the camera never moves, that every beat has the same ring round its key word, or that a transition silently became a flash. Those were the defects the client found
in the first /video ad. Each rule below is one of them, written down so the next video cannot repeat it. Findings are warnings the director must resolve or accept
(record an accepted one in the beat as "accept": {"<code>": "why"}); `--strict` exits 1 on any.

codes: one-style, palette-flattened, static-camera, reference-moves, transition-fallback, repeated-motif, cta-matches-hook, thin-prompt, text-shrunk
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

# components whose own motion is a camera move (so a beat needs no extra path)
SELF_CAMERA = {"hero_journey", "signature_visual", "media_window", "cutout_parallax"}
MOTION_WORDS = re.compile(r"\b(zoom\w*|push\w*|pan\w*|fly\w*|flies|dolly|orbit\w*|tilt\w*|track\w*|swoop\w*|camera (?:move|moves|moving))\b", re.I)
STILL_PHRASE = re.compile(r"no camera|static camera|locked.?off", re.I)


def _style_text(sid: str) -> tuple[str, str]:
    """(the summary, the motion-related prose) of a style card."""
    p = ROOT / "styles" / sid / "style.md"
    if not p.exists():
        return "", ""
    text = p.read_text()
    m = re.search(r'^summary:\s*"?(.*?)"?\s*$', text, re.M)
    summary = m.group(1) if m else ""
    sec = re.search(r"## Motion language\n(.*?)(?=\n## |\Z)", text, re.S)
    return summary, (sec.group(1) if sec else "")


def audit(project: Path) -> list[dict]:
    sb = json.loads((project / "storyboard.json").read_text())
    tr_path = project / "treatment.json"
    tr = json.loads(tr_path.read_text()) if tr_path.exists() else {}
    man_path = project / "kit_manifest.json"
    man = json.loads(man_path.read_text()) if man_path.exists() else {}
    beats = sb["beats"]
    dur = float(man.get("duration") or 0)
    used = {u["beat"]: u for u in tr.get("beats", [])}
    out: list[dict] = []

    def treatment_of(beat_id: str) -> dict:
        """The treatment a beat is drawn in: its own style's file, or the video's mixed treatment (whose id has no folder of its own)."""
        sid = used.get(beat_id, {}).get("treatment") or ""
        p = ROOT / "styles" / sid / "treatment.json"
        if sid and p.exists():
            return json.loads(p.read_text())
        return tr

    def add(code: str, msg: str, beat: str | None = None) -> None:
        if beat:
            bt = next((b for b in beats if b["id"] == beat), {})
            if code in (bt.get("accept") or {}):
                return
        out.append({"code": code, "beat": beat, "message": msg})

    # 1. one reference carrying the whole video
    styles = [used.get(b["id"], {}).get("treatment") or tr.get("id") or "?" for b in beats]
    distinct = list(dict.fromkeys(styles))
    want = 1 if dur < 8 else 2 if dur < 12 else 3
    if len(beats) >= 3 and len(distinct) < want:
        add("one-style", f"{len(distinct)} style source(s) for a {dur:g} s video ({', '.join(distinct)}); a video of this length should draw on at least {want}, each beat from the style that suits "
                         f"what it says (set \"style\" on the beats). One borrowed beat out of {len(beats)} is a patch, not a mix.")
    # 2. a colour override that flattens every borrowed style onto one palette
    if sb.get("colors") and len(distinct) > 1 and {"dark", "light"} & set(sb["colors"]):
        add("palette-flattened", "storyboard \"colors\" overrides the palette of EVERY style, so the borrowed beats cannot look like their own style. Keep \"colors\" only for a client's brand colours; "
                                 "otherwise delete it and let each beat keep its style's palette.")
    # 3. camera
    def camera_kind(b: dict) -> str:
        if b.get("camera"):
            return "path"
        if b["component"] in SELF_CAMERA or (b["component"] == "typing_ui" and b.get("params", {}).get("camera", True)):
            return "component"
        cam = treatment_of(b["id"]).get("motion", {}).get("camera", "static")
        return "idle" if cam in ("push", "drift", "kick") else "static"
    kinds = {b["id"]: camera_kind(b) for b in beats}
    moving = [i for i, k in kinds.items() if k in ("path", "component")]
    if len(beats) >= 2 and len(moving) * 2 < len(beats):
        still = [i for i, k in kinds.items() if k in ("static", "idle")]
        add("static-camera", f"only {len(moving)} of {len(beats)} beats have a camera that travels (a \"camera\" path, or a component that moves it); still or barely drifting: {', '.join(still)}. "
                             "Short-form references move constantly: give each beat a path (pans, tilts, a roll, zooms in and out) unless the style is deliberately locked off.")
    # 4. the lead reference moves its camera but the treatment says static
    lead = (sb.get("treatment") or {}).get("primary") if isinstance(sb.get("treatment"), dict) else sb.get("treatment")
    if lead:
        summary, motion = _style_text(lead)
        cam = tr.get("motion", {}).get("camera", "static")      # the camera this video actually uses (the resolved treatment, overrides included)
        hits = sorted({m.group(0).lower() for m in MOTION_WORDS.finditer(summary + " " + motion)})
        if cam == "static" and hits and not [i for i, k in kinds.items() if k == "path"]:
            still_m = STILL_PHRASE.search(motion)
            card_says = ('Its card also says "' + still_m.group(0) + '". ') if still_m else ""
            add("reference-moves", f"the lead style \"{lead}\" describes camera-like motion ({', '.join(hits)}) but its treatment has camera: static and no beat has a camera path. "
                                   + card_says + "Read the card's Top traits to copy and check each is on screen; if the reference clearly moves, fix the treatment too.")
    # 5. a scene change that is not implemented (it silently became a flash before 2026-10-31)
    try:
        from hfkit.treatment import TRANSITION_FALLBACK
        auto = sb.get("transitions", "auto") == "auto"
        for i, b in enumerate(beats):
            if i == 0:
                continue
            tin = b.get("transition_in", "auto" if auto else "cut")
            vocab = treatment_of(b["id"]).get("transitions", [])
            if tin == "auto":
                vocab = [x for x in vocab if x != "cut"] or ["cut"]
                tin = vocab[(i - 1) % len(vocab)]
            if tin in TRANSITION_FALLBACK:
                add("transition-fallback", f"the scene change into this beat is \"{tin}\", which the kit does not implement: it becomes \"{TRANSITION_FALLBACK[tin]}\". Set \"transition_in\" on the beat to one that exists, or implement it.", b["id"])
    except ImportError:
        pass
    # 6. the same motif on most beats
    motifs: dict[str, list[str]] = {}
    for b in beats:
        pr = b.get("params", {})
        if b["component"] == "statement":
            m = pr.get("motif_kind")
            if m is None:
                m = treatment_of(b["id"]).get("shape", {}).get("motif", "none")
            if m != "none":
                motifs.setdefault(m, []).append(b["id"])
        if pr.get("rings"):
            motifs.setdefault("rings", []).append(b["id"])
    for m, ids in motifs.items():
        if len(ids) >= 3 or (len(beats) > 2 and len(ids) * 2 > len(beats)):
            add("repeated-motif", f"the \"{m}\" motif is on {len(ids)} of {len(beats)} beats ({', '.join(ids)}). A motif is an accent: use it once or twice, and give the other beats a different emphasis.")
    # 7. the call to action looks like the hook
    if len(beats) >= 3:
        f, l = beats[0], beats[-1]
        if f["component"] == l["component"] and styles[0] == styles[-1] and l["component"] in ("statement", "end_card", "question_word", "hook_stack"):
            add("cta-matches-hook", f"the last beat ({l['id']}) is the same component in the same style as the first ({f['id']}): the call to action reads as more of the hook. "
                                    "Make it an action (tilted_card, cta_comment, typing_ui) or draw it in another style.", l["id"])
    # 8. a typed prompt that tells the viewer nothing
    for b in beats:
        if b["component"] == "typing_ui":
            pr = b.get("params", {}).get("prompt", "")
            if len(pr) < 25 or len(pr.split()) < 5:
                add("thin-prompt", f"the typed prompt \"{pr}\" is thin ({len(pr)} characters). It is the viewer's first look at what the product accepts: give it the subject, the format and the length "
                                   "(\"a 15s vertical ad for my coffee shop\") and raise `cps` if the beat is short.", b["id"])
    # 9. text the kit had to shrink a lot to fit (a measuring bug looks exactly like this)
    for n in man.get("notes", []):
        if n.startswith("text-shrunk"):
            add("text-shrunk", n.split(":", 1)[1].strip())
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    found = audit(Path(a.project))
    for f in found:
        print(f"  DIRECTION {f['code']:18} {('[' + f['beat'] + '] ') if f['beat'] else ''}{f['message']}")
    print(f"[direction] {len(found)} finding(s)" + ("" if found else ": styles, camera, motifs, call to action and prompt all pass"))
    sys.exit(1 if (a.strict and found) else 0)


if __name__ == "__main__":
    main()
