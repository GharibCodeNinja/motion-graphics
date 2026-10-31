"""Self-test of the direction audit (scripts/direction_audit.py): the first /video ad, rebuilt as a planted failure, must trip every rule the client's review found,
and the fixed version of the same ad must pass clean.

    python scripts/selftest_direction.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from direction_audit import audit  # noqa: E402
from kit_build import build  # noqa: E402

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def codes(project: Path) -> set[str]:
    return {f["code"] for f in audit(project)}


def main() -> None:
    P = ROOT / "projects" / "_selftest_direction"
    P.mkdir(parents=True, exist_ok=True)
    stmt = lambda i, at, end, lines, **kw: {"id": i, "component": "statement", "at": at, "end": end, "bg": "dark", "concept": "x", "params": {"lines": lines, "emph": 1, **kw.pop("params", {})}, **kw}
    # the first render of the ad: one lead style, a palette override, a static camera, a circle round every key word, a thin prompt, a call to action that is more hook, a scene change that does not exist
    bad = {"title": "first render", "format": "9:16", "language": "en", "direction": "ltr", "treatment": {"primary": "neon-text-ring-loop", "borrow": {"transitions": "crimson-grayscale-object-type"}, "overrides": {"motion": {"camera": "static"}}},
           "colors": {"dark": "#05060A", "light": "#EAFBF7", "accent": "#3DFFD0"}, "grid": {"period": 0.5}, "duration": "15.0",
           "beats": [stmt("hook", 0, 1.8, ["BLANK", "TIMELINE?"]), stmt("describe", 1.8, 3.4, ["JUST", "DESCRIBE IT."]),
                     {"id": "demo", "component": "typing_ui", "at": 3.4, "end": 10.4, "bg": "dark", "concept": "x", "transition_in": "blur",
                      "params": {"prompt": "a 15s ad", "button": "Make it", "steps": ["Writes the script", "Picks the style", "Adds music + sound"], "result": "ad.mp4 ready", "camera": False}},
                     stmt("approve", 10.4, 12.6, ["YOU APPROVE.", "THEN IT RENDERS."]), stmt("cta", 12.6, 15.0, ["/video"], params={"emph": 0})]}
    (P / "storyboard.json").write_text(json.dumps(bad))
    build(P, vendor=False)
    got = codes(P)
    for code in ("one-style", "static-camera", "reference-moves", "repeated-motif", "cta-matches-hook", "thin-prompt", "transition-fallback"):
        check(f"planted failure trips '{code}'", code in got, "" if code in got else f"got {sorted(got)}")
    # the fixed ad: a style per beat, no palette override, a camera path on every beat, one ring tunnel, an action call to action, a descriptive prompt
    cam = [{"t": 0, "scale": 1.1, "focus": [440, 800], "rot": -3}, {"t": 1.2, "scale": 1.0, "focus": [540, 960], "rot": 0}]
    good = {"title": "fixed", "format": "9:16", "language": "en", "direction": "ltr", "treatment": {"primary": "neon-text-ring-loop"}, "grid": {"period": 0.5}, "duration": "15.0",
            "beats": [stmt("hook", 0, 1.6, ["BLANK", "TIMELINE?"], camera=cam, params={"size": 150, "rings": "Blank timeline?", "motif_kind": "none"}),
                      stmt("describe", 1.6, 3.0, ["JUST", "DESCRIBE IT."], camera=cam, style="mono-beat-flip-kinetic-type", transition_in="zoom", bg="light", params={"size": 150}),
                      {"id": "demo", "component": "typing_ui", "at": 3.0, "end": 9.8, "bg": "dark", "concept": "x", "style": "dark-glow-glass-ui-voiceover-promo", "transition_in": "zoom", "camera": cam,
                       "params": {"prompt": "a 15s vertical ad for my coffee shop", "cps": 36, "button": "Make it", "steps": ["Writes the script", "You approve it", "Adds music + sound"], "result": "ad.mp4 ready"}},
                      {"id": "cta", "component": "tilted_card", "at": 9.8, "end": 15.0, "bg": "light", "concept": "x", "style": "clean-grey-ui-card-explainer", "transition_in": "zoom", "camera": cam,
                       "params": {"title": "Try it", "toggle": "Clone the repo", "button": "Try it", "done": "Ready", "progress": "Cloning", "toast": "Repo ready", "pace": 0.6, "footer": ["github.com/x"]}}]}
    (P / "storyboard.json").write_text(json.dumps(good))
    build(P, vendor=False)
    left = audit(P)
    check("the fixed ad passes the audit clean", not left, "; ".join(f"{f['code']}: {f['message'][:80]}" for f in left[:2]))
    # an accepted finding is silent, and a shrunk text is reported
    acc = dict(bad)
    acc["beats"] = [dict(b) for b in bad["beats"]]
    acc["beats"][2]["accept"] = {"thin-prompt": "the client's own example"}
    (P / "storyboard.json").write_text(json.dumps(acc))
    build(P, vendor=False)
    check("a finding the director accepted in the beat is not repeated", "thin-prompt" not in codes(P))
    shr = {"title": "shrunk", "format": "9:16", "language": "en", "direction": "ltr", "treatment": {"primary": "neon-text-ring-loop"}, "grid": {"period": 0.5}, "duration": "3.0",
           "beats": [stmt("a", 0, 3.0, ["A WHOLE SENTENCE ON ONE LINE WAY TOO LONG TO FIT", "SHORT"], params={"size": 190})]}
    (P / "storyboard.json").write_text(json.dumps(shr))
    v, _ = build(P, vendor=False)
    check("text the kit shrinks to under 45% of the asked size is reported", any(n.startswith("text-shrunk") for n in v.notes), "; ".join(v.notes)[:100])
    print("[direction] " + ("FAIL: " + ", ".join(failures) if failures else "PASS"))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
