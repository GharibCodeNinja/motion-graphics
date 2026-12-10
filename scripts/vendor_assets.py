"""Make a HyperFrames project self-contained: download its web fonts and scripts into the project.

    python scripts/vendor_assets.py <project-dir>

Finds the Google Fonts <link> tags and the <script src="https://..."> tags in index.html, downloads the font files
(assets/fonts/) and the scripts (assets/vendor/), and rewrites index.html to use the local copies. Afterwards the
project renders without the network and cannot change when a CDN does. Safe to run twice.
"""
from __future__ import annotations

import hashlib
import re
import sys
import urllib.request
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def get(url: str) -> bytes:
    if url.startswith("https://fonts.googleapis.com/"):          # offline sandbox: fonts from @fontsource (see local_fonts.py)
        sys.path.insert(0, str(Path(__file__).parent)); import local_fonts
        return local_fonts.css(url).encode()
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def vendor(project: Path) -> dict:
    index = project / "index.html"
    html = index.read_text()
    fonts_dir, vendor_dir = project / "assets" / "fonts", project / "assets" / "vendor"
    done = {"fonts": 0, "scripts": 0}
    # --- Google Fonts
    css_parts = []
    for m in list(re.finditer(r'<link[^>]+href="(https://fonts\.googleapis\.com/[^"]+)"[^>]*/?>', html)):
        css = get(m.group(1).replace("&amp;", "&")).decode()
        def local(u):
            ext = Path(u.split("?")[0]).suffix or ".woff2"
            name = hashlib.sha1(u.encode()).hexdigest()[:12] + ext
            fonts_dir.mkdir(parents=True, exist_ok=True)
            if not (fonts_dir / name).exists():
                (fonts_dir / name).write_bytes(get(u))
            done["fonts"] += 1
            return f"assets/fonts/{name}"
        css = re.sub(r"url\(((?:https|file)://[^)]+)\)", lambda mm: f"url({local(mm.group(1))})", css)
        css_parts.append(css)
        html = html.replace(m.group(0), "")
    if css_parts:
        html = re.sub(r'<link[^>]+rel="preconnect"[^>]*/?>\s*', "", html)
        html = html.replace("</head>", f'<style id="vendored-fonts">\n{chr(10).join(css_parts)}\n</style>\n</head>', 1)
    # --- scripts
    for m in list(re.finditer(r'<script([^>]*)src="(https://[^"]+)"([^>]*)></script>', html)):
        url = m.group(2)
        name = re.sub(r"[^A-Za-z0-9._-]+", "-", url.split("//", 1)[1])[-60:]
        vendor_dir.mkdir(parents=True, exist_ok=True)
        if not (vendor_dir / name).exists():
            local = Path(__file__).parent / "vendor" / ("gsap-3.14.2.min.js" if "gsap@3.14.2/dist/gsap.min.js" in url else "")
            (vendor_dir / name).write_bytes(local.read_bytes() if local.is_file() else get(url))     # the committed copy first, the network second
        html = html.replace(m.group(0), f'<script{m.group(1)}src="assets/vendor/{name}"{m.group(3)}></script>')
        done["scripts"] += 1
    index.write_text(html)
    return done


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r = vendor(Path(sys.argv[1]))
    print(f"[vendor] {r['fonts']} font file(s) and {r['scripts']} script(s) made local in {sys.argv[1]}")
