"""Run the machine steps of ingestion for one reference.

Usage: python scripts/ingest.py <url-or-file> [--gemini]

Download, measurements, keyframes and motion-weighted frame sheets happen here.
Claude then views the sheets and writes the style card (via the /add-style skill).
Gemini analysis is OFF by default (tested: it misses easing and over-claims); pass --gemini to add it.
"""
from __future__ import annotations

import sys

from common import RAW
from contact_sheets import make_sheets
from download import fetch
from keyframes import keyframes
from measure import measure


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ref_id = fetch(sys.argv[1])
    measure(ref_id)
    keyframes(ref_id)
    make_sheets(ref_id)
    if "--gemini" in sys.argv:
        from analyze_video import analyze  # imported lazily so the default path needs no API key
        analyze(ref_id)
    print(f"\nDone. Working data: {RAW / ref_id}")
    print(f"REF_ID={ref_id}")


if __name__ == "__main__":
    main()
