"""Record a reference's two classifications in library/refs.json, then rebuild the indexes.

Usage:
  python scripts/register_ref.py <ref-id> --style <style-id> --niche <id[,id]> \\
      --topics "a,b,c" --kind <content-kind> --niche-source <user|script|transcript|metadata|on-screen-text> \\
      --confidence <high|medium|low> --summary "one line"

Source, title, duration, speech and language are filled in from raw/<ref-id>/ automatically.
"""
from __future__ import annotations

import argparse
import datetime
import json

from build_index import REFS, main as rebuild
from common import ref_dir

KINDS = {"template-preview", "showcase", "talking-head", "tutorial", "product-promo", "story", "other"}
SOURCES = {"user", "script", "transcript", "metadata", "on-screen-text"}


def read_json(path):
    return json.loads(path.read_text()) if path.exists() else {}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ref_id")
    ap.add_argument("--style", required=True)
    ap.add_argument("--niche", required=True)
    ap.add_argument("--topics", default="")
    ap.add_argument("--kind", required=True, choices=sorted(KINDS))
    ap.add_argument("--niche-source", required=True, choices=sorted(SOURCES))
    ap.add_argument("--confidence", required=True, choices=["high", "medium", "low"])
    ap.add_argument("--summary", required=True)
    a = ap.parse_args()

    d = ref_dir(a.ref_id)
    meta, transcript, m = read_json(d / "source_meta.json"), read_json(d / "transcript.json"), read_json(d / "measurements.json")
    source = (d / "source.txt").read_text().strip() if (d / "source.txt").exists() else None

    refs = read_json(REFS)
    refs[a.ref_id] = {
        "source": source,
        "title": meta.get("title"),
        "style_id": a.style,
        "niche_ids": [n.strip() for n in a.niche.split(",") if n.strip()],
        "topics": [t.strip() for t in a.topics.split(",") if t.strip()],
        "content_kind": a.kind,
        "niche_source": a.niche_source,
        "niche_confidence": a.confidence,
        "has_speech": bool(transcript.get("text")),
        "language": transcript.get("language"),
        "duration_s": m.get("duration_s"),
        "summary": a.summary,
        "added": datetime.date.today().isoformat(),
    }
    REFS.parent.mkdir(exist_ok=True)
    REFS.write_text(json.dumps(refs, indent=2, ensure_ascii=False) + "\n")
    print(f"[register] {a.ref_id}: style={a.style} niche={a.niche} ({a.confidence} confidence from {a.niche_source})")
    rebuild()
    try:
        from extract_audio import link_ref
        link_ref(a.ref_id, a.style, refs[a.ref_id]["niche_ids"])
    except Exception as ex:
        print(f"[register] (audio link skipped: {ex})")


if __name__ == "__main__":
    main()
