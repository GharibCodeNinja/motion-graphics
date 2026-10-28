"""Choose styles from the library and mix them: which style leads, and which axes (motion, depth, type, layout, shape, transitions) come from others.

    python scripts/mix.py list                                   every style with its treatment, one line each
    python scripts/mix.py show <style>                           one style's treatment, its reference videos and where its look comes from
    python scripts/mix.py suggest <brief.json | project> [--n 3] [--preview] [--with-palette]
                                                                 three options for the brief: Faithful (the best-fitting style as it is), Blend, Bold
    python scripts/mix.py compose <primary> [--borrow axis=style ...]      coherence notes and the storyboard snippet for a mix
    python scripts/mix.py apply <project> <primary> [--borrow axis=style ...] [--beat id=style ...]
                                                                 write the treatment (and per-beat styles) into projects/<slug>/storyboard.json
    python scripts/mix.py check <project>                        how close this video is to the earlier ones (fingerprint), with advice

Axes: palette type motion shape depth layout transitions texture. Brand colours normally replace the palette axis (storyboard "colors"), so `suggest`
leaves it out unless --with-palette. A beat can also come from another style entirely: {"id": "...", "style": "<style-id>"} in the storyboard.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from hfkit import treatment as tr  # noqa: E402
from hfkit.fingerprint import closest, structure, treatment_features  # noqa: E402

MIXABLE = ("motion", "depth", "type", "layout", "shape", "transitions")


def treatments() -> dict[str, dict]:
    return {k: tr.fill(v) for k, v in tr.all_styles().items()}


def ref_counts() -> dict[str, int]:
    refs = json.loads((ROOT / "library" / "refs.json").read_text())
    out: dict[str, int] = {}
    for r in refs.values():
        out[r["style_id"]] = out.get(r["style_id"], 0) + 1
    return out


def one_line(t: dict) -> str:
    m = t["motion"]
    return f"e{m['energy']} {t['type']['family']:12} {m['enter']:8} {m['ease']:8} {t['shape']['language']:7} {t['depth']:6} {t['layout']:8} {','.join(t['transitions'])}"


def cmd_list(_: argparse.Namespace) -> None:
    rc = ref_counts()
    for sid, t in sorted(treatments().items()):
        print(f"{sid:42} refs {rc.get(sid, 0)}  {one_line(t)}")


def cmd_show(a: argparse.Namespace) -> None:
    t = tr.load(a.style)
    print(json.dumps({k: v for k, v in t.items() if k not in ("written",)}, indent=1, ensure_ascii=False))
    refs = json.loads((ROOT / "library" / "refs.json").read_text())
    print("\nreference videos:", ", ".join(f"{k} ({r.get('title', '')[:40]})" for k, r in refs.items() if r["style_id"] == a.style) or "none")
    print(f"card: styles/{a.style}/style.md")


def _brief(arg: str) -> dict:
    from rank_styles import load_brief
    return load_brief(arg)


def previous_treatments(exclude: Path | None = None) -> list[dict]:
    """The treatments of the real videos made so far (projects/*/treatment.json, test folders starting with _ are skipped)."""
    out = []
    for p in sorted((ROOT / "projects").glob("*/treatment.json")):
        if p.parent.name.startswith("_") or (exclude and p.parent.resolve() == exclude.resolve()):
            continue
        out.append(json.loads(p.read_text()))
    return out


def suggest(brief: dict, n: int = 3, with_palette: bool = False, avoid: list[dict] | None = None) -> list[dict]:
    """Options for a brief. The first is the best-fitting style as it is; the others are mixes chosen to differ from it and from each other
    (by treatment fingerprint) while staying coherent and inside the brief's energy. Looks that share 6 or more of the 9 fingerprint features with a
    video already made (`avoid`, default: every real project's treatment) are not offered, so a new video never looks like a recoloured old one."""
    from rank_styles import rank
    ranked, niches = rank(brief)
    T = treatments()
    ranked = [r for r in ranked if r["id"] in T]
    top = ranked[:8]
    score = {r["id"]: max(r["score"], 0.0) for r in ranked}
    top_score = max(score.values()) or 1.0
    energy = brief.get("energy")
    axes = list(MIXABLE) + (["palette"] if with_palette else [])

    def feats(t):
        return treatment_features(t)

    def dist(a, b):
        fa, fb = feats(a), feats(b)
        return sum(1 for k in fa if fa[k] != fb[k]) / len(fa)

    avoid = [tr.fill(a) for a in (avoid if avoid is not None else previous_treatments())]

    def too_close(t) -> str | None:
        fa = feats(t)
        for a in avoid:
            if sum(1 for k in fa if fa[k] == feats(a)[k]) >= 6:
                return a.get("id", "an earlier video")
        return None

    options = []
    skipped = []
    pick = None
    for cand in top:
        c0 = tr.compose(cand["id"])
        hit = too_close(c0)
        if hit is None:
            pick = (cand, c0)
            break
        skipped.append(f"{cand['id']} (too close to an earlier video: {hit})")
    if pick is None:
        pick = (top[0], tr.compose(top[0]["id"]))
        skipped.append("every top style is close to an earlier video: the best fit is offered anyway")
    first, t0 = pick[0]["id"], pick[1]
    options.append({"name": "Faithful", "primary": first, "borrow": {}, "treatment": t0, "fit": pick[0]["score"], "why": pick[0]["why"] + ([f"skipped: {', '.join(skipped)}"] if skipped else [])})
    cands = []
    for p in top[:5]:
        for k in (1, 2):
            for donors in itertools.permutations([d["id"] for d in top if d["id"] != p["id"]], k):
                for ax in itertools.combinations(axes, k):
                    borrow = dict(zip(ax, donors))
                    t = tr.compose(p["id"], borrow)
                    if t["coherence"]["score"] < 85:
                        continue
                    if energy and abs(t["motion"]["energy"] - energy) > 2:
                        continue
                    if too_close(t):
                        continue
                    fit = (score[p["id"]] + sum(score[d] for d in donors) * 0.5) / (1 + 0.5 * k) / top_score
                    cands.append((p["id"], borrow, t, fit))
    # greedy: best combination of fit and distance from what is already chosen
    for name in ("Blend", "Bold")[: max(0, n - 1)]:
        best, best_val = None, -1
        for p, borrow, t, fit in cands:
            d = min(dist(t, o["treatment"]) for o in options)
            if d < 0.34:
                continue
            val = (0.45 * fit + 0.55 * d) if name == "Blend" else (0.2 * fit + 0.8 * d)
            if name == "Blend" and len(borrow) > 1:
                val -= 0.05
            if val > best_val:
                best, best_val = (p, borrow, t, fit), val
        if best:
            p, borrow, t, fit = best
            options.append({"name": name, "primary": p, "borrow": borrow, "treatment": t, "fit": round(fit * top_score, 1),
                            "why": [f"{ax} from {d}" for ax, d in borrow.items()]})
    for o in options:
        o["distance_from_faithful"] = round(dist(o["treatment"], options[0]["treatment"]), 2)
    return options


def cmd_suggest(a: argparse.Namespace) -> None:
    brief = _brief(a.brief)
    opts = suggest(brief, a.n, a.with_palette, avoid=previous_treatments(exclude=Path(a.brief) if Path(a.brief).is_dir() else None))
    out = []
    for o in opts:
        t = o["treatment"]
        borrow = " ".join(f"--borrow {k}={v}" for k, v in o["borrow"].items())
        print(f"\n== {o['name']}: {o['primary']}" + (f" + " + ", ".join(f"{k} from {v}" for k, v in o["borrow"].items()) if o["borrow"] else ""))
        print(f"   {tr.describe(t)}")
        for w in o["why"]:
            if w.startswith("skipped:"):
                print(f"   note: {w}")
        print(f"   coherence {t['coherence']['score']}/100" + (" - " + "; ".join(t["coherence"]["notes"]) if t["coherence"]["notes"] else "") + f"; differs from Faithful in {int(o['distance_from_faithful'] * 9)} of 9 features")
        print(f"   look at it: python scripts/mix_preview.py {o['primary']} {borrow}")
        out.append({k: o[k] for k in ("name", "primary", "borrow", "fit", "distance_from_faithful")} | {"coherence": t["coherence"], "describe": tr.describe(t)})
    if a.preview:
        from mix_preview import run
        lang = "ar" if str(brief.get("language", "")).lower().startswith("ar") else "en"
        colors = tr.brand_colors((brief.get("brand") or {}).get("colors", [])) or None
        if colors:
            print(f"[mix] previews use the brand colours: {', '.join(f'{k} {v}' for k, v in colors.items())}")
        for o in opts:
            r = run(o["primary"], o["borrow"], lang, brief.get("format", "9:16"), qa=False, colors=colors)
            print(f"[mix] preview {o['name']}: {r['project']}/contact_sheet.jpg")
    p = Path(a.brief)
    if p.is_dir():
        (p / "mix_options.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
        print(f"\n[mix] saved {p / 'mix_options.json'}")


def parse_borrow(items: list[str]) -> dict[str, str]:
    out = {}
    for b in items:
        if "=" not in b:
            raise SystemExit(f"--borrow wants axis=style, got '{b}'")
        k, v = b.split("=", 1)
        out[k] = v
    return out


def cmd_compose(a: argparse.Namespace) -> None:
    t = tr.compose(a.primary, parse_borrow(a.borrow))
    print(f"{t['id']}\n{tr.describe(t)}")
    print("axes from:", ", ".join(f"{k}<-{v}" for k, v in t["provenance"].items()))
    print(f"coherence {t['coherence']['score']}/100" + "".join(f"\n  - {n}" for n in t["coherence"]["notes"]))
    print("\nstoryboard.json:\n" + json.dumps({"treatment": {"primary": a.primary, "borrow": parse_borrow(a.borrow)}}, indent=1))


def cmd_apply(a: argparse.Namespace) -> None:
    p = Path(a.project) / "storyboard.json"
    sb = json.loads(p.read_text())
    tr.compose(a.primary, parse_borrow(a.borrow))               # validates
    sb["treatment"] = {"primary": a.primary, **({"borrow": parse_borrow(a.borrow)} if a.borrow else {})}
    brief = Path(a.project) / "brief.json"
    if brief.exists() and not sb.get("colors"):
        brand = tr.brand_colors(json.loads(brief.read_text()).get("answers", {}).get("brand", {}).get("colors", []))
        if brand:
            sb["colors"] = brand
            print(f"[mix] brand colours from brief.json: {brand}")
    for item in a.beat:
        bid, sid = item.split("=", 1)
        tr.load(sid)
        hit = [b for b in sb["beats"] if b["id"] == bid]
        if not hit:
            raise SystemExit(f"no beat '{bid}' in {p}")
        hit[0]["style"] = sid
    p.write_text(json.dumps(sb, indent=1, ensure_ascii=False))
    print(f"[mix] {p}: treatment {sb['treatment']}" + (f", beats from other styles: {', '.join(a.beat)}" if a.beat else ""))


def cmd_check(a: argparse.Namespace) -> None:
    project = Path(a.project)
    sb = json.loads((project / "storyboard.json").read_text())
    tj = project / "treatment.json"
    t = json.loads(tj.read_text()) if tj.exists() else None
    rows = closest(project, t, structure(sb))
    if not rows:
        print("[mix] no earlier videos to compare with")
        return
    for r in rows[:3]:
        print(f"  {r['project']:24} similarity {r['similarity']:.2f}  (look {r['look']:.2f}, structure {r['structure']:.2f})" + (f"; shares {', '.join(r['same_features'])}" if r["same_features"] else ""))
    worst = rows[0]
    if worst["similarity"] >= 0.7:
        print(f"[mix] WARNING: this video is very close to '{worst['project']}'. Change the treatment (mix.py suggest) or the story structure before building more.")
    elif worst["similarity"] >= 0.55:
        print(f"[mix] note: fairly close to '{worst['project']}'; at least one beat should come from a different style (set \"style\" on a beat).")
    else:
        print("[mix] distinct from the earlier videos")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    s = sub.add_parser("show"); s.add_argument("style"); s.set_defaults(fn=cmd_show)
    s = sub.add_parser("suggest"); s.add_argument("brief"); s.add_argument("--n", type=int, default=3); s.add_argument("--preview", action="store_true"); s.add_argument("--with-palette", action="store_true"); s.set_defaults(fn=cmd_suggest)
    s = sub.add_parser("compose"); s.add_argument("primary"); s.add_argument("--borrow", action="append", default=[]); s.set_defaults(fn=cmd_compose)
    s = sub.add_parser("apply"); s.add_argument("project"); s.add_argument("primary"); s.add_argument("--borrow", action="append", default=[]); s.add_argument("--beat", action="append", default=[]); s.set_defaults(fn=cmd_apply)
    s = sub.add_parser("check"); s.add_argument("project"); s.set_defaults(fn=cmd_check)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
