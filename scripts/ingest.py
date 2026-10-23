"""Run the machine steps of ingestion for one reference.

Usage: python scripts/ingest.py <url-or-file> [--skip-gemini]

Steps 1-4 happen here. Step 5 (Claude reconciles and writes the style card)
and step 6 (clustering) are done by Claude via the /add-style skill.
"""
from __future__ import annotations

import sys

from analyze_video import analyze
from common import RAW
from download import fetch
from keyframes import keyframes
from measure import measure


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ref_id = fetch(sys.argv[1])
    measure(ref_id)
    keyframes(ref_id)
    if "--skip-gemini" not in sys.argv:
        analyze(ref_id)
    print(f"\nDone. Working data: {RAW / ref_id}")
    print(f"REF_ID={ref_id}")


if __name__ == "__main__":
    main()
