"""Offline stand-in for Google Fonts (this sandbox cannot reach fonts.googleapis.com).
Fonts come from the @fontsource npm packages (npm is reachable). css(url_or_family) returns @font-face CSS with file:// URLs."""
from __future__ import annotations
import re, subprocess, json
from pathlib import Path
from urllib.parse import urlparse, parse_qs
CACHE = Path("/home/claude/fontcache")

def ensure(family: str) -> Path:
    slug = family.strip().lower().replace(" ", "-")
    pkg = CACHE / "node_modules" / "@fontsource" / slug
    if not pkg.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["npm", "install", "--prefix", str(CACHE), f"@fontsource/{slug}", "--no-audit", "--no-fund", "--silent"], capture_output=True, text=True)
        if not pkg.exists():
            raise RuntimeError(f"font {family} not available offline: {r.stderr[-300:]}")
    return pkg

def family_css(family: str) -> str:
    pkg = ensure(family)
    slug = pkg.name
    out = []
    for f in sorted((pkg / "files").glob(f"{slug}-*-normal.woff2")):
        m = re.match(rf"{re.escape(slug)}-(latin|latin-ext)-(\d+)-normal\.woff2$", f.name)
        if not m:
            continue
        out.append(f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{m.group(2)};font-display:block;src:url(file://{f}) format('woff2');}}")
    if not out:
        raise RuntimeError(f"no latin files for {family}")
    return "\n".join(out)

def css(url: str) -> str:
    q = parse_qs(urlparse(url.replace("&amp;", "&")).query)
    fams = [f.split(":")[0].replace("+", " ") for f in q.get("family", [])]
    return "\n".join(family_css(f) for f in fams)

def css_file(family: str) -> Path:
    p = CACHE / "css" / (family.lower().replace(" ", "-") + ".css")
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(family_css(family))
    return p

if __name__ == "__main__":
    import sys
    print(css_file(sys.argv[1]))
