"""Find a music track by tempo, genre and where its drop falls (Mixkit "Stock Music Free License").

    python scripts/music_kit.py build                      # list Mixkit tracks, analyse each (downloaded temporarily), write music/catalog.json
    python scripts/music_kit.py find [--bpm 110-140] [--genre trap,edm] [--drop 4-14] [--min-build] [--top 10]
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
            name, genre, artist, mi, se, url = m.groups()
            tid = re.search(r"/music/(\d+)/", url).group(1)
            items[tid] = {"id": tid, "title": html.unescape(name), "artist": html.unescape(artist), "genre": genre, "dur_s": int(mi or 0) * 60 + int(se or 0), "url": url}
    return items


def decode(path: str, secs: int = 75) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-t", str(secs), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def smooth(a, k):
    return np.convolve(a, np.ones(k) / k, mode="same")


def analyse(path: str) -> dict:
    x = decode(path)
    if len(x) < SR * 10:
        return {}
    n = 1 + (len(x) - N) // HOP
    fr = np.lib.stride_tricks.as_strided(x, shape=(n, N), strides=(x.strides[0] * HOP, x.strides[0])) * np.hanning(N)
    mag = np.abs(np.fft.rfft(fr, axis=1))
    f = np.fft.rfftfreq(N, 1 / SR)
    dt = HOP / SR
    k = lambda s: max(1, int(round(s / dt)))
    eps = 1e-9
    sub = 10 * np.log10(smooth((mag[:, f < 150] ** 2).sum(1), k(0.25)) + eps)
    full = 10 * np.log10(smooth((mag ** 2).sum(1), k(0.25)) + eps)
    high = 10 * np.log10(smooth((mag[:, f > 4000] ** 2).sum(1), k(0.25)) + eps)
    peak = np.percentile(full, 98)
    best = None
    for i in range(k(4), len(full) - k(10)):
        pre, post = slice(i - k(2.0), i - k(0.1)), slice(i + k(0.1), i + k(1.6))
        d_sub = sub[post].mean() - sub[pre].mean()
        d_full = full[post].mean() - full[pre].mean()
        sustain = full[i + k(0.1): i + k(6)].mean() - full[pre].mean()
        if not (full[pre].mean() > peak - 28 and 6 <= d_sub <= 30 and 3 <= d_full <= 22 and sustain >= 2):
            continue
        riser = high[i - k(2.0): i - k(0.3)]
        rising = (riser[-k(0.6):].mean() - riser[:k(0.6)].mean()) > 1.5
        dip = full[i - k(0.5): i].min() < full[post].mean() - 8
        sc = d_sub + d_full * 0.7 + sustain * 0.5 + (3 if rising else 0) + (3 if dip else 0)
        if best is None or sc > best[0]:
            best = (sc, i * dt, bool(rising))
    # tempo from full-band flux autocorrelation
    flux = np.concatenate([[0], np.maximum(np.diff(np.log1p(mag * 20), axis=0), 0).sum(1)])
    s = flux[k(2): k(40)] - flux[k(2): k(40)].mean()
    ac = np.correlate(s, s, mode="full")[len(s) - 1:]
    lo, hi = int(0.30 / dt), int(0.85 / dt)
    bpm = round(60 / ((lo + int(np.argmax(ac[lo:hi]))) * dt)) if hi < len(ac) and ac[0] > 0 else None
    return {"bpm": bpm, "drop_s": round(best[1], 2) if best else None, "drop_strength": round(best[0], 1) if best else None, "has_build": best[2] if best else False}


def build() -> None:
    MUSIC.mkdir(exist_ok=True)
    items = listing()
    print(f"[music] {len(items)} tracks listed; analysing (each is downloaded to a temp file and deleted)")

    def work(it):
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp3") as tmp:
                tmp.write(get(it["url"]))
                tmp.flush()
                return {**it, **analyse(tmp.name)}
        except Exception as e:
            return None

    with ThreadPoolExecutor(4) as ex:
        out = [r for r in ex.map(work, items.values()) if r and r.get("bpm")]
    out.sort(key=lambda r: int(r["id"]))
    CATALOG.write_text(json.dumps({"license": LICENSE, "tracks": out}, indent=1))
    print(f"[music] catalog: {len(out)} tracks, {sum(1 for r in out if r.get('drop_s'))} with a detectable build and drop")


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
    res.sort(key=lambda r: -(r.get("drop_strength") or 0))
    for r in res[: a.top]:
        print(f"{r['id']:>5} {r['title'][:28]:28} {r['genre']:11} {r['artist'][:14]:14} bpm {r['bpm']:>3} drop {str(r.get('drop_s')):>6} strength {str(r.get('drop_strength')):>5} build {'yes' if r.get('has_build') else 'no '} {r['dur_s']}s")
    print(f"({len(res)} matches)")


def pick(a) -> None:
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
    f.add_argument("--top", type=int, default=10)
    p = sub.add_parser("pick")
    p.add_argument("id")
    p.add_argument("--project", required=True)
    p.add_argument("--drop-at", type=float)
    p.add_argument("--duration", type=float, default=15)
    a = ap.parse_args()
    {"build": lambda: build(), "find": lambda: find(a), "pick": lambda: pick(a)}[a.cmd]()
