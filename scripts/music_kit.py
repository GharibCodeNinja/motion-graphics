"""Find a music track by tempo, genre and where its drop falls (Mixkit "Stock Music Free License").

    python scripts/music_kit.py build                      # list Mixkit tracks, analyse each (downloaded temporarily), write music/catalog.json
    python scripts/music_kit.py find [--bpm 110-140] [--genre trap,edm] [--drop 4-14] [--min-build] [--soft] [--top 10]
    python scripts/music_kit.py pick <id> --project <dir> [--drop-at 6.5] [--duration 15]

catalog entry: id, title, artist, genre, dur_s, bpm, drop_s (first strong bass hit after an audible build, or null),
drop_strength, has_build (the high end climbs into the drop), url.
`pick` downloads the track into <project>/assets/audio/track.mp3 and prints the "music" block for audio.json with
the right entry point so the drop lands at --drop-at in the video. Tracks are third-party and not committed.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from common import ROOT

MUSIC = ROOT / "music"
CATALOG = MUSIC / "catalog.json"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
TAGS = ["trap", "hip-hop", "edm", "house", "techno", "electronic", "dubstep", "drum-and-bass", "rock", "cinematic", "upbeat", "pop", "corporate", "chillout", "ambient", "jazz", "funk", "lo-fi"]
LICENSE = "Mixkit Stock Music Free License (https://mixkit.co/license/#musicFree): free for commercial video use, no attribution, not for redistribution on its own"
SR = 22050
N, HOP = 2048, 1103  # about 50 ms


def get(url: str) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()


def listing() -> dict:
    items = {}
    for tag in TAGS:
        try:
            h = get(f"https://mixkit.co/free-stock-music/tag/{tag}/").decode("utf8", "ignore")
        except Exception:
            continue
        for m in re.finditer(r'\{"@id":"[^"]*","@type":"MusicRecording","name":"([^"]*)","genre":"([^"]*)","byArtist":"([^"]*)","duration":"PT(?:(\d+)M)?(?:(\d+)S)?","url":"([^"]*)"', h):
            name, genre, artist, mi, se, url = (json.loads(f'"{g}"') if i < 3 else g for i, g in enumerate(m.groups()))
            tid = re.search(r"/music/(\d+)/", url).group(1)
            items[tid] = {"id": tid, "title": html.unescape(name), "artist": html.unescape(artist), "genre": genre, "dur_s": int(mi or 0) * 60 + int(se or 0), "url": url}
    return items


def analyse(path: str) -> dict:
    """Measure one licensed track with the shared features (tempo, key, brightness, bass weight, drop...)."""
    from audio_features import decode as _decode, music_features
    x = _decode(path, 75)
    if len(x) < SR * 10:
        return {}
    ft = music_features(x)
    keep = ("bpm", "bpm_confidence", "drop_s", "drop_strength", "has_build", "key", "mode", "key_confidence", "centroid_hz", "low_ratio", "high_ratio", "flatness", "dynamics_db", "rms_db")
    return {k: ft.get(k) for k in keep}


def build() -> None:
    """Analyse every listed track; incremental (tracks already measured with the current fields are kept) and polite
    (two downloads at a time, retries with backoff), so it can be re-run until the catalog is complete."""
    import time
    MUSIC.mkdir(exist_ok=True)
    items = listing()
    have = {t["id"]: t for t in (json.loads(CATALOG.read_text())["tracks"] if CATALOG.exists() else []) if t.get("key") and t.get("centroid_hz")}
    todo = [it for tid, it in items.items() if tid not in have]
    print(f"[music] {len(items)} tracks listed, {len(have)} already measured, analysing {len(todo)} (each is downloaded to a temp file and deleted)")

    def work(it):
        for attempt in range(4):
            try:
                with tempfile.NamedTemporaryFile(suffix=".mp3") as tmp:
                    tmp.write(get(it["url"]))
                    tmp.flush()
                    r = analyse(tmp.name)
                    return {**it, **r} if r.get("bpm") else None
            except Exception:
                time.sleep(3 * (attempt + 1))
        return None

    with ThreadPoolExecutor(2) as ex:
        got = [r for r in ex.map(work, todo) if r]
    out = list(have.values()) + got
    out.sort(key=lambda r: int(r["id"]))
    CATALOG.write_text(json.dumps({"license": LICENSE, "tracks": out}, indent=1))
    import datetime
    (MUSIC / "build_meta.json").write_text(json.dumps({"date": datetime.date.today().isoformat(), "listed": len(items), "analysed": len(out), "missing": len(items) - len(out),
                                                         "missing_ids": sorted(set(items) - {r["id"] for r in out})[:50]}, indent=1))
    print(f"[music] catalog: {len(out)} tracks of {len(items)}, {sum(1 for r in out if r.get('drop_s'))} with a detectable build and drop; {len(items) - len(out)} still missing")


def match_licensed(entry: dict, top: int = 3) -> list[dict]:
    """The licensed (Mixkit) tracks that sound closest to a measured reference track: tempo (half and double time count),
    mode, brightness, bass weight, loudness. Returns id, title, genre and a 0 to 100 score with the reasons."""
    import math
    rows = json.loads(CATALOG.read_text())["tracks"]
    out = []
    for r in rows:
        if not r.get("bpm") or not entry.get("bpm"):
            continue
        tempo = min(abs(math.log(entry["bpm"] * f / r["bpm"])) for f in (1, 2, 0.5))
        sc, why = 0.0, []
        s_t = max(0.0, 1 - tempo / 0.12)
        sc += 32 * s_t
        if s_t > 0.6:
            why.append(f"tempo {r['bpm']}")
        if entry.get("mode") and r.get("mode"):
            if entry["mode"] == r["mode"]:
                sc += 14
                why.append(r["mode"])
        if entry.get("centroid_hz") and r.get("centroid_hz"):
            c = abs(math.log(entry["centroid_hz"] / r["centroid_hz"]))
            sc += 18 * max(0.0, 1 - c / 0.7)
            if c < 0.25:
                why.append("similar brightness")
        if entry.get("low_ratio") is not None and r.get("low_ratio") is not None:
            l = abs(entry["low_ratio"] - r["low_ratio"])
            sc += 18 * max(0.0, 1 - l / 0.35)
            if l < 0.12:
                why.append("similar bass weight")
        if entry.get("dynamics_db") is not None and r.get("dynamics_db") is not None:
            sc += 8 * max(0.0, 1 - abs(entry["dynamics_db"] - r["dynamics_db"]) / 14)
        if entry.get("has_build") and r.get("has_build"):
            sc += 6
            why.append("build and drop")
        if entry.get("flatness") is not None and r.get("flatness") is not None:
            sc += 4 * max(0.0, 1 - abs(entry["flatness"] - r["flatness"]) / 0.05)
        out.append({"id": r["id"], "title": r["title"], "artist": r.get("artist"), "genre": r.get("genre"), "bpm": r["bpm"], "score": round(sc, 1), "why": why})
    out.sort(key=lambda m: -m["score"])
    return out[:top]


def find(a) -> None:
    rows = json.loads(CATALOG.read_text())["tracks"]
    lo, hi = (map(float, a.bpm.split("-")) if a.bpm else (0, 999))
    gs = {g.strip().lower() for g in a.genre.split(",")} if a.genre else None
    dlo, dhi = (map(float, a.drop.split("-")) if a.drop else (None, None))
    res = []
    for r in rows:
        bpm = r["bpm"]
        # tempo is ambiguous by a factor of two; accept half- and double-time
        if not (lo <= bpm <= hi or lo <= bpm * 2 <= hi or lo <= bpm / 2 <= hi):
            continue
        if gs and r["genre"].lower() not in gs:
            continue
        if dlo is not None and not (r.get("drop_s") and dlo <= r["drop_s"] <= dhi):
            continue
        if a.min_build and not r.get("has_build"):
            continue
        res.append(r)
    if a.soft:      # calm briefs: the gentlest tracks first (small drop, little bass, steady level)
        res.sort(key=lambda r: (r.get("drop_strength") or 0) + 60 * (r.get("low_ratio") or 0) + 2 * (r.get("dynamics_db") or 0))
    else:
        res.sort(key=lambda r: -(r.get("drop_strength") or 0))
    for r in res[: a.top]:
        if a.soft:
            print(f"{r['id']:>5} {r['title'][:28]:28} {r['genre']:11} {r['artist'][:14]:14} bpm {r['bpm']:>3} key {r.get('key')} {r.get('mode')} bass {r.get('low_ratio')} dyn {r.get('dynamics_db')} drop {r.get('drop_s')} strength {r.get('drop_strength')} build {'yes' if r.get('has_build') else 'no '} {r['dur_s']}s")
            continue
        print(f"{r['id']:>5} {r['title'][:28]:28} {r['genre']:11} {r['artist'][:14]:14} bpm {r['bpm']:>3} drop {str(r.get('drop_s')):>6} strength {str(r.get('drop_strength')):>5} build {'yes' if r.get('has_build') else 'no '} {r['dur_s']}s")
    print(f"({len(res)} matches)")


def refs(a) -> None:
    """List the music extracted from reference videos (reference-only, see the licence note in the catalog)."""
    cat = json.loads((MUSIC / "refs" / "catalog.json").read_text())["tracks"]
    lo, hi = (map(float, a.bpm.split("-")) if a.bpm else (0, 999))
    shown = 0
    for t in cat:
        b = t.get("bpm") or 0
        if a.bpm and not (lo <= b <= hi or lo <= b * 2 <= hi or lo <= b / 2 <= hi):
            continue
        if a.mood and a.mood.lower() not in " ".join([t.get("mood") or ""] + t.get("tags", [])).lower():
            continue
        if a.style and t.get("style_id") != a.style:
            continue
        if a.niche and a.niche not in t.get("niche_ids", []):
            continue
        if t.get("music_confidence") == "none":
            continue
        shown += 1
        print(f"{t['id']:12} {str(t.get('bpm')):>4} BPM {str(t.get('key') or '?'):10} energy {t['energy']:>2} {t.get('mood'):9} {t['duration_s']:5.1f}s  {'speech ' if t['has_speech'] else '       '}"
              f"{(t.get('style_id') or '')[:34]:34} {', '.join(t.get('tags', []))[:60]}")
        if a.verbose:
            for m in t.get("similar_licensed", []):
                print(f"{'':16} licensed match: {m['id']:>4} {m['title'][:30]:30} {m.get('genre') or '':11} score {m['score']}  ({', '.join(m['why'])})")
    print(f"({shown} reference tracks; reference-only: use the licensed matches for a real video)")


def match(a) -> None:
    cat = {t["id"]: t for t in json.loads((MUSIC / "refs" / "catalog.json").read_text())["tracks"]}
    t = cat[a.ref_id]
    print(f"{a.ref_id}: {t.get('bpm')} BPM {t.get('key')} energy {t['energy']} {t.get('mood')} {t.get('tags')}")
    for m in match_licensed(t, a.top):
        print(f"  {m['id']:>4} {m['title'][:32]:32} {m.get('genre') or '':11} {m.get('artist') or '':16} {m['bpm']} BPM  score {m['score']}  ({', '.join(m['why'])})")


def pick_ref(a) -> None:
    cat = {t["id"]: t for t in json.loads((MUSIC / "refs" / "catalog.json").read_text())["tracks"]}
    t = cat[a.id]
    src = ROOT / (t["files"]["bed_estimate"] if a.bed and t["files"].get("bed_estimate") else t["files"]["mix"])
    dest = Path(a.project) / "assets" / "audio" / "track.mp3"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(src.read_bytes())
    print(f"[music] WARNING: {a.id} comes from someone else's video and is almost certainly copyrighted ({t['license']}). "
          f"Use it to preview timing and feel; for a published video prefer a licensed match:")
    for m in t.get("similar_licensed", [])[:3]:
        print(f"         {m['id']:>4} {m['title']} ({m.get('genre')}, {m['bpm']} BPM, score {m['score']})")
    print("audio.json music block:", json.dumps({"file": "assets/audio/track.mp3", "start": 0.0, "gain_db": "auto"}))


def pick(a) -> None:
    if a.id.startswith("ref-"):
        return pick_ref(a)
    rows = {r["id"]: r for r in json.loads(CATALOG.read_text())["tracks"]}
    r = rows[a.id]
    proj = Path(a.project)
    dest = proj / "assets" / "audio" / "track.mp3"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(get(r["url"]))
    block = {"file": "assets/audio/track.mp3", "gain_db": "auto"}
    if r.get("drop_s") and a.drop_at is not None:
        # refine the drop to the actual hit by looking for the sharpest sub-bass rise near the coarse estimate
        start = r["drop_s"] - a.drop_at
        if start < 0:
            sys.exit(f"the drop is at {r['drop_s']}s in the file; it cannot land at {a.drop_at}s (would need {-start:.1f}s of lead-in)")
        block["start"] = round(start, 3)
        print(f"[music] {r['title']} ({r['bpm']} BPM): enter at {block['start']}s so the drop lands at {a.drop_at}s")
    else:
        block["start"] = 0.0
        print(f"[music] {r['title']} ({r['bpm']} BPM): entering from the start (no drop alignment requested)")
    print("audio.json music block:", json.dumps(block))
    # remember where the track came from: scripts/sound_report.py writes it into CREDITS.txt and checks it against the licence
    (proj / "track_source.json").write_text(json.dumps({"id": r["id"], "title": r["title"], "artist": r["artist"], "genre": r.get("genre"), "url": r["url"],
                                                               "licence": "Mixkit Stock Music Free License", "drop_file_s": r.get("drop_s")}, indent=1, ensure_ascii=False))
    print("Tip: refine the exact hit with studio/analyze_track.py <file> <coarse_drop_s>.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    f = sub.add_parser("find")
    f.add_argument("--bpm")
    f.add_argument("--genre")
    f.add_argument("--drop")
    f.add_argument("--min-build", action="store_true")
    f.add_argument("--soft", action="store_true", help="gentlest first, for calm briefs (small drop, little bass, steady level)")
    f.add_argument("--top", type=int, default=10)
    rf = sub.add_parser("refs", help="music extracted from reference videos")
    rf.add_argument("--bpm")
    rf.add_argument("--mood")
    rf.add_argument("--style")
    rf.add_argument("--niche")
    rf.add_argument("-v", "--verbose", action="store_true")
    mt = sub.add_parser("match", help="licensed tracks closest to a reference track")
    mt.add_argument("ref_id")
    mt.add_argument("--top", type=int, default=5)
    p = sub.add_parser("pick")
    p.add_argument("--bed", action="store_true", help="for ref- tracks: the estimate with sound effects removed")
    p.add_argument("id")
    p.add_argument("--project", required=True)
    p.add_argument("--drop-at", type=float)
    p.add_argument("--duration", type=float, default=15)
    a = ap.parse_args()
    {"build": lambda: build(), "find": lambda: find(a), "pick": lambda: pick(a), "refs": lambda: refs(a), "match": lambda: match(a)}[a.cmd]()
