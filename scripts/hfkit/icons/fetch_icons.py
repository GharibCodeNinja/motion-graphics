"""Rebuild lucide.json from a fixed release of lucide-static (ISC licence, see LICENSE.lucide.txt).

    python scripts/hfkit/icons/fetch_icons.py

Add a name to NAMES to vendor another icon. Only the inner shapes are stored (24 x 24 grid, stroked, round caps): hfkit's `v.icon()` wraps them in an <svg> and sets
the size, colour and stroke width. The version is pinned so icons never change under a finished video.
"""
import json
import re
import urllib.request
from pathlib import Path

VERSION = "0.469.0"
NAMES = """check x plus clock clipboard-check trending-up message-circle send user users shopping-bag store star heart phone mail map-pin calendar credit-card package truck zap
sparkles shield-check search settings file-text folder chart-column bell coffee scissors camera play arrow-right globe lock gift mouse-pointer-2 loader-circle circle-check hammer
palette utensils dumbbell stethoscope scale""".split()


def main() -> None:
    out = {}
    for n in NAMES:
        svg = urllib.request.urlopen(f"https://cdn.jsdelivr.net/npm/lucide-static@{VERSION}/icons/{n}.svg", timeout=20).read().decode()
        inner = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)
        out[n] = re.sub(r"\s+", " ", inner).strip()
    (Path(__file__).parent / "lucide.json").write_text(json.dumps({"_source": f"lucide-static@{VERSION} (ISC licence, see LICENSE.lucide.txt)", "icons": out}, indent=0))
    print(f"{len(out)} icons")


if __name__ == "__main__":
    main()
