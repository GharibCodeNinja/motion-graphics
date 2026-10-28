"""Test of brand_from_url.py against a fixture site (tests/brand_site/): wording, fonts, palette roles, logo, brief writing, and refusals.

    python scripts/selftest_brand.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

failures: list[str] = []
PY = [sys.executable, "-W", "ignore"]


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def main() -> None:
    url = "file://" + str(ROOT / "tests" / "brand_site" / "index.html")
    slug = "_selftest-brand"
    proj = ROOT / "projects" / slug
    shutil.rmtree(proj, ignore_errors=True)
    try:
        (proj / "assets" / "images").mkdir(parents=True)
        (proj / "brief.json").write_text(json.dumps({"answers": {"brand": {"colors": ["#123456", "#abcdef"], "fonts": [], "logo": "", "name_to_show": ""}}}))
        r = subprocess.run(PY + [str(ROOT / "scripts" / "brand_from_url.py"), url, "--project", slug, "--download", "--write-brief"], capture_output=True, text=True)
        check("the fixture site is read", r.returncode == 0, (r.stderr or r.stdout)[-200:])
        site = json.loads((proj / "site_brand.json").read_text()) if (proj / "site_brand.json").exists() else {}
        w = site.get("wording", {})
        check("the client's own words are collected (title, description, headings, buttons)", "Acme Pottery" in (w.get("title") or "") and "thrown by hand" in (w.get("description") or "")
              and "Mugs with a story" in w.get("headings", []) and "Shop the autumn drop" in w.get("buttons", []), json.dumps(w)[:140])
        check("the name comes from the site's own metadata", site.get("name") == "Acme Pottery", str(site.get("name")))
        fam = {f["family"]: f["status"] for f in site.get("fonts", [])}
        check("fonts are found and checked against Google Fonts", "Inter" in fam and "Playfair Display" in fam and all("Google Fonts" in s or "could not check" in s for s in fam.values()), str(list(fam)))
        roles = site.get("palette", {}).get("roles", {})
        check("palette roles: the hero's dark teal is dark, the page cream is light", roles.get("dark") == "#0B3B38" and roles.get("light") == "#FAF6EF", str(roles))
        check("palette roles: the amber button is the accent, the teal brand colour the second accent", roles.get("accent") == "#F59E0B" and roles.get("accent2") == "#0F766E", str(roles))
        check("colour variables named by the site are reported", site.get("palette", {}).get("named_variables", {}).get("--brand") == "#0F766E")
        check("the logo is found and downloaded", (proj / "assets" / "images" / "logo-source.svg").exists(), str((site.get("logo") or {}).get("src")))
        brief = json.loads((proj / "brief.json").read_text())["answers"]
        check("the brief keeps what the client already said (colours) and fills the rest (fonts, logo, name, wording)",
              brief["brand"]["colors"] == ["#123456", "#abcdef"] and brief["brand"]["name_to_show"] == "Acme Pottery" and "Inter" in brief["brand"]["fonts"] + [""] * 0
              and brief["brand"]["logo"].endswith("logo-source.svg") and any("Mugs with a story" in x for x in brief["site_wording"]), json.dumps(brief["brand"])[:150])
        check("the reading says to confirm it with the client", "confirm" in site.get("unverified", ""))
        r = subprocess.run(PY + [str(ROOT / "scripts" / "brand_from_url.py"), "ftp://example.com/x"], capture_output=True, text=True)
        check("an address that is not http, https or file is refused", r.returncode != 0 and "only http" in (r.stderr + r.stdout))
        r = subprocess.run(PY + [str(ROOT / "scripts" / "brand_from_url.py"), "http://127.0.0.1:9/"], capture_output=True, text=True)
        check("a page that cannot be loaded is reported, not guessed", "did not finish loading" in r.stdout or r.returncode != 0, (r.stdout + r.stderr)[-160:].replace("\n", " "))
    finally:
        shutil.rmtree(proj, ignore_errors=True)
    print(f"[brand] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
