"""Build and query the sound-effects kit (Mixkit "Stock Sound Effects Free License").

    python scripts/sfx_kit.py build     # fetch listings, download previews to sfx/files/, analyse, write sfx/catalog.json
    python scripts/sfx_kit.py list [role]

Each catalog entry carries what the SFX planner needs to place a sound on a frame:
  role         whoosh | impact | riser | click | pop | typing | glitch | camera | notify | bass | other
  dur_s        length of the file
  onset_s      when the sound first becomes audible (envelope crosses 8 percent of peak)
  attack_s     when the sound first reaches 50 percent of its peak: the moment the ear hears the hit
  peak_s       when the loudest moment happens (where a whoosh or riser should "arrive")
  tail_s       how long the sound keeps ringing after the peak (to the point it falls under 10 percent)
  bright       spectral centroid in Hz (higher = sharper, lower = heavier)
  loud_db      peak level, so the planner can balance volumes
The audio files are third-party and not committed (sfx/files is git-ignored); the catalog is.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import ROOT

SFX_DIR = ROOT / "sfx"
FILES = SFX_DIR / "files"
CATALOG = SFX_DIR / "catalog.json"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
PAGES = ["whoosh", "swoosh", "transition", "hit", "impact", "riser", "click", "ui", "pop", "glitch", "typing",
         "camera", "notification", "bass", "cinematic",
         "interface", "technology", "sci-fi", "magic", "sparkle", "bell", "logo", "success", "zoom", "swipe", "slide", "glass",
         "bubble", "paper", "drone", "tick", "clock", "clap", "futuristic", "digital", "laser", "electric", "rumble", "reverse",
         "swell", "sweep", "whoosh-transition", "chime", "coin", "level-up", "data", "loading", "game"]
# sounds made by hitting, cutting or kicking real things; they read as film foley, not as motion graphics, so planners skip them
FOLEY = r"\b(sword|swords|punch|punches|gore|blood|soccer|ball|karate|gun|gunshot|shot|kick|scream|monster|zombie|horse|footstep|footsteps|walk|walking|door|slap|body|knife|stab|arrow|armor|hammer|wood|wooden|thunder|animal|dog|cat|bird|baby|laugh|cough|burp|fart|toilet|crowd|applause|cheer|spaceship|engine|car|boxer|saber|fire|zippo)\b"
LICENSE = "Mixkit Stock Sound Effects Free License (https://mixkit.co/license/#sfxFree): free for commercial video use, no attribution, not for redistribution on their own"

# order matters: the first matching rule wins
ROLE_RULES = [
    ("sparkle", r"sparkle|magic|fairy|twinkle|shimmer|glitter|wand|chime|bell|harp|glass|crystal"),
    ("tick", r"tick|clock|stopwatch|timer|countdown|metronome"),
    ("paper", r"paper|page|book|cloth|fabric|card"),
    ("ambient", r"drone|ambient|atmosphere|hum|pad"),
    ("riser", r"riser|rise|build.?up|tension|uplift|swell|ascend|rising"),
    ("typing", r"typing|keyboard|typewriter|keys? "),
    ("camera", r"camera|shutter|photo"),
    ("glitch", r"glitch|static|distort|digital|error|malfunction|robot"),
    ("notify", r"notification|alert|ding|bell|chime|message|success|reward|coin|cash|win|achievement|level|bonus|positive|correct|cha-?ching|register"),
    ("pop", r"pop|bubble|blip|bloop|drip|plop"),
    ("click", r"click|tap|button|switch|select|interface|ui |toggle|snap|tick|cursor"),
    ("bass", r"bass|sub |808|drop|boom|deep"),
    ("impact", r"impact|hit|punch|slam|thud|bang|explosion|strike|crash|stomp|knock|smash|thump"),
    ("whoosh", r"whoosh|woosh|swoosh|sweep|swish|swipe|fast transition|wind|flyby|fly by|passing|transition|air"),
]


def _get(url: str) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def fetch_listing() -> dict:
    items: dict = {}
    for tag in PAGES:
        for attempt in range(4):
            try:
                time.sleep(0.8)
                h = _get(f"https://mixkit.co/free-sound-effects/{tag}/").decode("utf8", "ignore")
                break
            except Exception:
                time.sleep(4 * (attempt + 1))
                h = ""
        for blk in h.split('<div class="item-grid__item">')[1:]:
            m = re.search(r'data-audio-player-preview-url-value="([^"]+)"', blk)
            iid = re.search(r'data-audio-player-item-id-value="(\d+)"', blk)
            if not (m and iid):
                continue
            t = (re.search(r'class="item-grid-card__title[^"]*"[^>]*>\s*(?:<a[^>]*>)?\s*([^<]+?)\s*<', blk)
                 or re.search(r'aria-label="Play ([^"]+)"', blk))
            items[iid.group(1)] = {"id": iid.group(1), "title": html.unescape(t.group(1)).strip() if t else iid.group(1),
                                   "url": m.group(1), "listed_under": tag}
    return items


def classify(title: str, listed_under: str) -> str:
    low = title.lower() + " "
    for role, rx in ROLE_RULES:
        if re.search(rx, low):
            return role
    return {"hit": "impact", "impact": "impact", "bass": "bass", "swoosh": "whoosh", "whoosh": "whoosh", "transition": "whoosh",
            "click": "click", "ui": "click", "pop": "pop", "glitch": "glitch", "typing": "typing", "camera": "camera",
            "notification": "notify", "riser": "riser", "interface": "click", "technology": "other", "sci-fi": "other", "magic": "sparkle",
            "sparkle": "sparkle", "bell": "sparkle", "chime": "sparkle", "glass": "sparkle", "logo": "sparkle", "success": "notify", "coin": "notify",
            "level-up": "notify", "zoom": "whoosh", "swipe": "whoosh", "slide": "whoosh", "sweep": "whoosh", "whoosh-transition": "whoosh",
            "swell": "riser", "reverse": "riser", "bubble": "pop", "paper": "paper", "drone": "ambient", "tick": "tick", "clock": "tick",
            "clap": "impact", "laser": "glitch", "electric": "glitch", "digital": "glitch", "futuristic": "other", "rumble": "bass", "loading": "other", "data": "other", "game": "other"}.get(listed_under, "other")


def analyse(path) -> dict | None:
    sr = 22050
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    if len(x) < sr // 10:
        return None
    hop = sr // 200  # 5 ms
    n = len(x) // hop
    env = np.abs(x[: n * hop]).reshape(n, hop).max(axis=1)
    peak = float(env.max())
    if peak < 1e-4:
        return None
    onset = int(np.argmax(env > 0.08 * peak)) * 0.005
    attack = int(np.argmax(env > 0.5 * peak)) * 0.005
    peak_t = int(np.argmax(env)) * 0.005
    after = env[int(peak_t / 0.005):]
    below = np.where(after < 0.10 * peak)[0]
    tail = (below[0] * 0.005) if len(below) else len(after) * 0.005
    seg = x[int(peak_t * sr): int(peak_t * sr) + 4096]
    if len(seg) < 512:
        seg = x[:4096]
    mag = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    freqs = np.fft.rfftfreq(len(seg), 1 / sr)
    bright = float((mag * freqs).sum() / (mag.sum() + 1e-9))
    spec = np.abs(np.fft.rfft(x[int(max(0, peak_t - 0.02) * sr): int(max(0, peak_t - 0.02) * sr) + 8192] * np.hanning(min(8192, len(x[int(max(0, peak_t - 0.02) * sr):])))))
    fr = np.fft.rfftfreq(2 * (len(spec) - 1), 1 / sr)
    p = spec ** 2 + 1e-12
    flat = float(np.exp(np.mean(np.log(p))) / np.mean(p))              # 1 = noise, 0 = pure tone
    tot = p.sum()
    low = float(p[fr < 200].sum() / tot)
    high = float(p[fr > 4000].sum() / tot)
    # fundamental pitch of tonal sounds (autocorrelation), so the planner can tune them to the music's key
    f0, clarity = None, 0.0
    w = x[int(max(0, peak_t + 0.01) * sr): int(max(0, peak_t + 0.01) * sr) + 4096]
    if len(w) >= 2048 and flat < 0.08:
        w = (w - w.mean()) * np.hanning(len(w))
        ac = np.correlate(w, w, mode="full")[len(w) - 1:]
        lo, hi = int(sr / 2000), int(sr / 80)
        if ac[0] > 0 and hi < len(ac):
            k = lo + int(np.argmax(ac[lo:hi]))
            clarity = float(ac[k] / ac[0])
            if clarity > 0.55:
                f0 = round(sr / k, 1)
    return {"f0": f0, "clarity": round(clarity, 2), "flatness": round(flat, 4), "low_ratio": round(low, 3), "high_ratio": round(high, 3), "dur_s": round(len(x) / sr, 3), "onset_s": round(onset, 3), "attack_s": round(attack, 3), "peak_s": round(peak_t, 3), "tail_s": round(float(tail), 3),
            "bright": round(bright), "loud_db": round(20 * np.log10(peak), 1)}


def build() -> None:
    FILES.mkdir(parents=True, exist_ok=True)
    items = fetch_listing()
    print(f"[sfx] {len(items)} effects listed")

    def dl(it):
        p = FILES / f"{it['id']}.mp3"
        if not p.exists():
            try:
                p.write_bytes(_get(it["url"]))
            except Exception:
                return None
        return it

    with ThreadPoolExecutor(8) as ex:
        got = [i for i in ex.map(dl, items.values()) if i]
    cat = []
    for it in got:
        a = analyse(FILES / f"{it['id']}.mp3")
        if not a:
            continue
        cat.append({"id": it["id"], "title": it["title"], "foley": bool(re.search(FOLEY, it["title"].lower())), "role": classify(it["title"], it["listed_under"]), "file": f"sfx/files/{it['id']}.mp3", **a})
    cat.sort(key=lambda c: (c["role"], c["id"]))
    # integrity guard: a scrape that came back much smaller than the catalog we already have is a failed scrape (rate limit, markup change)
    old = json.loads(CATALOG.read_text())["effects"] if CATALOG.exists() else []
    have = {c["id"] for c in cat}
    if old and len(cat) < 0.95 * len(old) and "--force" not in sys.argv:
        kept = [c for c in old if c["id"] not in have]
        print(f"[sfx] WARNING: this run produced {len(cat)} effects but the catalog has {len(old)}; keeping the {len(kept)} entries that were not re-fetched "
              f"(re-run later, or pass --force to replace the catalog)")
        cat = sorted(cat + kept, key=lambda c: (c["role"], c["id"]))
    CATALOG.write_text(json.dumps({"license": LICENSE, "source": "https://mixkit.co/free-sound-effects/", "effects": cat}, indent=1))
    import datetime
    (SFX_DIR / "build_meta.json").write_text(json.dumps({"date": datetime.date.today().isoformat(), "listed": len(items), "analysed": len({c["id"] for c in cat} & set(items)),
                                                         "missing": len(set(items) - {c["id"] for c in cat}), "missing_ids": sorted(set(items) - {c["id"] for c in cat})[:50]}, indent=1))
    from collections import Counter
    print(f"[sfx] catalog: {len(cat)} effects", dict(Counter(c["role"] for c in cat)), f"({len(items)} listed on the site)")


def match_licensed(entry: dict, top: int = 3) -> list[dict]:
    """The licensed sound effects that sound closest to a measured reference effect (same role first, then duration,
    brightness, noisiness, bass weight, attack)."""
    import math
    out = []
    for c in load():
        if c.get("foley"):
            continue
        sc, why = 0.0, []
        if c["role"] == entry.get("role"):
            sc += 30
            why.append(c["role"])
        d = abs(math.log((c["dur_s"] + 0.05) / (entry["dur_s"] + 0.05)))
        sc += 18 * max(0.0, 1 - d / 1.0)
        b = abs(math.log(max(c["bright"], 100) / max(entry["bright"], 100)))
        sc += 18 * max(0.0, 1 - b / 0.9)
        if b < 0.3:
            why.append("similar brightness")
        sc += 12 * max(0.0, 1 - abs(c.get("flatness", 0) - entry.get("flatness", 0)) / 0.3)
        sc += 12 * max(0.0, 1 - abs(c.get("low_ratio", 0) - entry.get("low_ratio", 0)) / 0.6)
        sc += 10 * max(0.0, 1 - abs(c["attack_s"] - entry["attack_s"]) / 0.4)
        out.append({"id": c["id"], "title": c["title"], "role": c["role"], "score": round(sc, 1), "why": why})
    out.sort(key=lambda m: -m["score"])
    return out[:top]


def load() -> list[dict]:
    return json.loads(CATALOG.read_text())["effects"]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "refs":                                  # sound effects extracted from reference videos
        cat = json.loads((SFX_DIR / "refs" / "catalog.json").read_text())["effects"]
        role = sys.argv[2] if len(sys.argv) > 2 else None
        for c in cat:
            if role is None or c["role"] == role:
                sync = f"on {c['sync']} ({c['sync_delta_s']:+.2f}s)" if c.get("sync") else "free"
                print(f"{c['id']:16} {c['role']:8} dur {c['dur_s']:4.2f} t={c['t_in_source']:6.2f}s {sync:18} {c['quality']:6} snr {c['snr_db']:5.1f}  -> licensed: " + ", ".join(f"{m['id']} {m['title'][:22]}" for m in c.get("similar_licensed", [])))
        sys.exit(0)
    if cmd == "build":
        build()
    elif cmd == "verify":                              # catalog entries all have a real audio file
        bad = [c["id"] for c in load() if not (ROOT / c["file"]).exists() or (ROOT / c["file"]).stat().st_size < 1000]
        print(f"[sfx] {len(load())} entries, {len(bad)} with a missing or empty file {bad[:10]}")
        sys.exit(1 if bad else 0)
    elif cmd == "reanalyse":  # recompute measurements from files already on disk (no network)
        cat = json.loads(CATALOG.read_text())
        for c in cat["effects"]:
            a = analyse(ROOT / c["file"])
            if a:
                c.update(a)
            c["foley"] = bool(re.search(FOLEY, c["title"].lower()))
        CATALOG.write_text(json.dumps(cat, indent=1))
        print(f"[sfx] re-analysed {len(cat['effects'])} effects")
    else:
        role = sys.argv[2] if len(sys.argv) > 2 else None
        for c in load():
            if role is None or c["role"] == role:
                print(f"{c['id']:>5} {c['role']:8} dur {c['dur_s']:5.2f} onset {c['onset_s']:4.2f} peak {c['peak_s']:4.2f} tail {c['tail_s']:4.2f} bright {c['bright']:5} | {c['title']}")
