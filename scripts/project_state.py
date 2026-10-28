"""Read or update projects/<slug>/project.json (the flow's resumable state).

    python scripts/project_state.py list                      # all projects and their stage
    python scripts/project_state.py show <slug>
    python scripts/project_state.py set <slug> stage=script script_version=2 script_accepted=true
Values are parsed as JSON when possible (true, 3, [1,2], {"a":1}), otherwise kept as text.
Stages in order: brief, script, assets, style, audio, build, render, done.
"""
from __future__ import annotations

import json
import sys

from common import ROOT

PROJECTS = ROOT / "projects"
STAGES = ["brief", "script", "assets", "style", "treatment", "audio", "build", "render", "done"]


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        rows = sorted(p for p in PROJECTS.glob("*/project.json") if not p.parent.name.startswith("_"))
        if not rows:
            print("(no projects yet)")
        for p in rows:
            s = json.loads(p.read_text())
            print(f"{s['slug']:28} stage {s['stage']:7} {s['format']:5} {s['duration_s']:g}s  script v{s['script_version']}{' accepted' if s['script_accepted'] else ''}  style {s.get('style')}")
        return
    path = PROJECTS / sys.argv[2] / "project.json"
    s = json.loads(path.read_text())
    if cmd == "show":
        print(json.dumps(s, indent=1))
    elif cmd == "set":
        for kv in sys.argv[3:]:
            k, _, v = kv.partition("=")
            try:
                s[k] = json.loads(v)
            except json.JSONDecodeError:
                s[k] = v
        if s["stage"] not in STAGES:
            sys.exit(f"stage must be one of {STAGES}")
        path.write_text(json.dumps(s, indent=1))
        print("ok", {k: s[k] for k in (kv.partition('=')[0] for kv in sys.argv[3:])})
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
