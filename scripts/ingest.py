"""Run the machine steps of ingestion for one reference.

Usage: python scripts/ingest.py <url-or-file> [--script FILE] [--topic "text"] [--gemini]

Download, measurements, keyframes and motion-weighted frame sheets happen here.
Claude then views the sheets and writes the style card (via the /add-style skill).
The soundtrack is also extracted and classified (music/refs, sfx/refs); see extract_audio.py.
Gemini analysis is OFF by default (tested: it misses easing and over-claims); pass --gemini to add it.
"""
from __future__ import annotations

import sys
from pathlib import Path

from common import RAW, ref_dir
from contact_sheets import make_sheets
from download import fetch
from keyframes import keyframes
from measure import measure
from transcribe import transcribe


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ref_id = fetch(sys.argv[1])
    for flag, name in (("--script", "script.txt"), ("--topic", "topic.txt")):
        if flag in sys.argv:  # user-supplied topic evidence outranks anything inferred
            val = sys.argv[sys.argv.index(flag) + 1]
            text = Path(val).read_text() if flag == "--script" and Path(val).exists() else val
            (ref_dir(ref_id) / name).write_text(text)
            print(f"[ingest] saved {name}")
    measure(ref_id)
    transcribe(ref_id)
    keyframes(ref_id)
    make_sheets(ref_id)
    from extract_audio import extract_audio   # music + sound effects of every reference go into the audio libraries
    extract_audio(ref_id, force=True)
    if "--gemini" in sys.argv:
        from analyze_video import analyze  # imported lazily so the default path needs no API key
        analyze(ref_id)
    print(f"\nDone. Working data: {RAW / ref_id}")
    print(f"REF_ID={ref_id}")


if __name__ == "__main__":
    main()
