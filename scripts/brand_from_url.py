"""Read a client's website for their real wording, colours, fonts and logo, so the brief starts from facts instead of guesses.

    python scripts/brand_from_url.py <url> [--project <slug>] [--download] [--write-brief]

Opens the page in headless Chrome (scripts/site_probe.mjs) and reports:
  wording      the page title, description, headings, button labels and navigation: the client's own words, to use for UI labels, captions and taglines
  colours      the dominant backgrounds and text colours (weighted by area and by amount of text) and the CSS colour variables, mapped onto the palette roles
               (dark, light, ink, accent, accent2) like mix.py does for a brief's brand colours
  fonts        the families in use, and whether each is on Google Fonts (so it can be vendored for the render) or needs a stand-in family
  logo         the logo image's address; --download saves it to projects/<slug>/assets/images/logo-source.<ext>
With --project and --write-brief the findings go into projects/<slug>/brief.json (brand colours, fonts, logo, name, and answers.site_wording) WITHOUT overwriting anything the
client already said, and projects/<slug>/site_brand.json keeps the full reading. Everything is read off the rendered page: confirm it with the client before relying on it
(a site can use a colour only in a photo, a font through an image, or an old logo). A page that cannot be loaded is reported, never guessed.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from hfkit import treatment as tr  # noqa: E402


def probe(url: str) -> dict:
    if urllib.parse.urlparse(url).scheme not in ("http", "https", "file"):
        raise SystemExit("only http, https and file addresses are read")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "probe.json"
        r = subprocess.run(["node", str(ROOT / "scripts" / "site_probe.mjs"), url, str(out)], capture_output=True, text=True, timeout=120)
        if r.returncode != 0 or not out.exists():
            raise SystemExit(f"could not open {url}: {(r.stderr or r.stdout)[-300:]}")
        return json.loads(out.read_text())


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hex_from_css(v: str) -> str | None:
    v = v.strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", v)
    if m:
        h = m.group(1)
        return "#" + ("".join(c * 2 for c in h) if len(h) == 3 else h).upper()
    m = re.match(r"rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)", v)
    return "#%02X%02X%02X" % tuple(int(float(x)) for x in m.groups()) if m else None


def _dist(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** 0.5


def palette(data: dict) -> dict:
    """Colour candidates from the reading, merged when near-identical, and the palette roles chosen with the same rules as mix.py's brand mapping."""
    import colorsys
    weights: dict[str, float] = {}
    for h, w in data.get("backgrounds", []):
        weights[h] = weights.get(h, 0) + w / 1e5
    for h, w in data.get("texts", []):
        weights[h] = weights.get(h, 0) + w / 40
    named = {}
    for n, v in (data.get("cssVars") or {}).items():
        h = _hex_from_css(v)
        if h:
            named[n] = h
            weights[h] = weights.get(h, 0) + 25             # a colour the site names as a variable is a brand decision
    tc = _hex_from_css(data.get("themeColor") or "") if data.get("themeColor") else None
    if tc:
        weights[tc] = weights.get(tc, 0) + 40
    merged: list[list] = []
    for h, w in sorted(weights.items(), key=lambda kv: -kv[1]):
        for m in merged:
            if _dist(h, m[0]) < 14:
                m[1] += w
                break
        else:
            merged.append([h, w])
    cs = [m[0] for m in sorted(merged, key=lambda m: -m[1])][:8]
    sat = lambda h: colorsys.rgb_to_hls(*(c / 255 for c in _rgb(h)))[2]
    lig = lambda h: colorsys.rgb_to_hls(*(c / 255 for c in _rgb(h)))[1]
    chromatic = [c for c in cs if sat(c) > 0.25 and 0.12 < lig(c) < 0.9]
    brand_list = list(dict.fromkeys(([tc] if tc else []) + chromatic[:3] + [c for c in cs if c not in chromatic][:3]))
    roles = tr.brand_colors(brand_list) or {}
    # the grounds of the page decide dark and light: the biggest dark background (a hero section) and the biggest light one (the page), and the most used dark text is the ink
    bgs = [(h, w) for h, w in data.get("backgrounds", [])]
    darks = [h for h, w in bgs if lig(h) < 0.3]
    lights = [h for h, w in bgs if lig(h) > 0.8]
    inks = [h for h, w in data.get("texts", []) if lig(h) < 0.3]
    if darks:
        roles["dark"] = darks[0]
    if lights:
        roles["light"] = lights[0]
        roles["white"] = lights[0]
    if inks:
        roles["ink"] = inks[0]
    return {"candidates": cs, "named_variables": named, "theme_color": tc, "roles": roles, "used_for_roles": brand_list}


def font_status(families: list[str]) -> list[dict]:
    out = []
    generic = {"serif", "sans-serif", "monospace", "system-ui", "-apple-system", "blinkmacsystemfont", "segoe ui", "arial", "helvetica", "helvetica neue", "times new roman", "georgia"}
    for fam in families:
        if not fam:
            continue
        if fam.lower() in generic:
            out.append({"family": fam, "status": "system font: use the nearest family in hfkit/treatment.py FONTS (geo-sans, neo-grotesk, serif...)"})
            continue
        try:
            urllib.request.urlopen(urllib.request.Request("https://fonts.googleapis.com/css2?family=" + urllib.parse.quote_plus(fam), headers={"User-Agent": "Mozilla/5.0"}), timeout=6)
            out.append({"family": fam, "status": "on Google Fonts: can be vendored into the render"})
        except Exception as e:
            out.append({"family": fam, "status": "not found on Google Fonts" if "404" in str(e) else f"could not check ({type(e).__name__}); assume not available offline"})
    return out


def download_logo(logo: dict | None, dest_dir: Path) -> str | None:
    if not logo or not logo.get("src"):
        return None
    src = logo["src"]
    ext = (Path(urllib.parse.urlparse(src).path).suffix or ".png").lower()
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"logo-source{ext}"
    if src.startswith("file://"):
        shutil.copy(urllib.parse.unquote(urllib.parse.urlparse(src).path), dest)
    else:
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        dest.write_bytes(urllib.request.urlopen(req, timeout=20).read())
    return dest.name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--project")
    ap.add_argument("--download", action="store_true", help="save the logo into the project's assets/images/")
    ap.add_argument("--write-brief", action="store_true", help="put the findings into the project's brief.json (never overwriting what is already there)")
    a = ap.parse_args()
    data = probe(a.url)
    if data.get("loadError"):
        print(f"[brand] WARNING: the page did not finish loading ({data['loadError']}); what follows may be incomplete")
    pal = palette(data)
    fams = [f for f, _ in data.get("fonts", [])][:4]
    if data.get("headingFont") and data["headingFont"] not in fams:
        fams.insert(0, data["headingFont"])
    fonts = font_status(fams)
    name = data.get("siteName") or re.split(r"[|–—-]", data.get("title") or "")[0].strip() or None
    wording = [w for w in ([data.get("description")] + data.get("headings", []) + data.get("ctas", []) + data.get("nav", [])) if w]
    result = {"url": data["url"], "name": name, "wording": {"title": data.get("title"), "description": data.get("description"), "headings": data.get("headings"), "buttons": data.get("ctas"), "navigation": data.get("nav")},
              "language": data.get("lang"), "direction": data.get("dir"), "palette": pal, "fonts": fonts, "heading_font": data.get("headingFont"), "logo": data.get("logo"),
              "unverified": "read off the rendered page: confirm colours, fonts and the logo with the client"}
    print(f"[brand] {data['url']}\n  name: {name}\n  title: {data.get('title')}\n  description: {data.get('description')}")
    print("  headings: " + " | ".join(data.get("headings", [])[:8]))
    print("  buttons:  " + " | ".join(data.get("ctas", [])[:8]))
    print("  colours:  " + ", ".join(pal["candidates"][:6]) + "   named by the site: " + (", ".join(f"{k} {v}" for k, v in pal["named_variables"].items()) or "none"))
    print("  palette roles: " + ", ".join(f"{k} {v}" for k, v in pal["roles"].items()))
    for f in fonts:
        print(f"  font {f['family']}: {f['status']}")
    print(f"  logo: {data['logo']['src'] if data.get('logo') else 'none found'}")
    if a.project:
        proj = ROOT / "projects" / a.project
        if not proj.exists():
            raise SystemExit(f"no project {proj}")
        if a.download and data.get("logo"):
            saved = download_logo(data["logo"], proj / "assets" / "images")
            result["logo_file"] = f"assets/images/{saved}" if saved else None
            print(f"  logo saved: assets/images/{saved}")
        (proj / "site_brand.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
        if a.write_brief:
            bp = proj / "brief.json"
            brief = json.loads(bp.read_text()) if bp.exists() else {"answers": {}}
            ans = brief.setdefault("answers", {})
            b = ans.setdefault("brand", {"colors": [], "fonts": [], "logo": "", "name_to_show": ""})
            if not b.get("colors") and pal["used_for_roles"]:
                b["colors"] = pal["used_for_roles"]
            if not b.get("fonts") and fams:
                b["fonts"] = fams[:2]
            if not b.get("logo") and result.get("logo_file"):
                b["logo"] = result["logo_file"]
            if not b.get("name_to_show") and name:
                b["name_to_show"] = name
            ans.setdefault("site_wording", wording[:24])
            ans.setdefault("site_url", data["url"])
            bp.write_text(json.dumps(brief, indent=1, ensure_ascii=False))
            print(f"[brand] wrote brand, site_wording and site_url into {bp.relative_to(ROOT)} (existing answers kept); full reading in site_brand.json")
    else:
        print(json.dumps(result, indent=1, ensure_ascii=False)[:1500])


if __name__ == "__main__":
    main()
