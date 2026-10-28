"""Footage mode, step 1: look at the client's footage and write what the planner needs.

    python scripts/broll_inspect.py <video> --out projects/<slug>/broll [--srt file.srt|file.vtt] [--transcribe] [--keep-clear x0,y0,x1,y1]

Writes <out>/inspect.json:
  size, fps, duration, has_audio
  sections   layout over time, from one frame per second: "full" (picture fills the frame) or "bars" (black bars top and bottom: the free space is the bars)
  keep_clear boxes the overlays must stay off, per second: faces found with OpenCV's Haar cascade (frontal), or the box you pass with --keep-clear (applies to the whole video)
  words      [{w, t0, t1}] from an SRT/VTT file you give, or from faster-whisper with --transcribe. Words from an SRT are spread over their cue by letter count (approximate);
             words from whisper have their own timestamps.
Nothing is uploaded anywhere; the footage stays on this machine.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np


def probe(video: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(video)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"ffprobe could not read {video}: {r.stderr.strip()[:200]}")
    j = json.loads(r.stdout)
    vs = next(s for s in j["streams"] if s["codec_type"] == "video")
    num, den = (vs.get("avg_frame_rate") or "30/1").split("/")
    return {"w": int(vs["width"]), "h": int(vs["height"]), "fps": round(int(num) / max(1, int(den)), 3), "duration": round(float(j["format"]["duration"]), 3),
            "has_audio": any(s["codec_type"] == "audio" for s in j["streams"])}


def tcode(s: str) -> float:
    s = s.strip().replace(",", ".")
    parts = [float(x) for x in s.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def words_from_subtitles(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        lines = [l for l in block.split("\n") if l.strip()]
        ti = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if ti is None:
            continue
        a, b = [x.split()[0] for x in lines[ti].split("-->")]
        t0, t1 = tcode(a), tcode(b)
        toks = re.sub(r"<[^>]+>", "", " ".join(lines[ti + 1:])).split()
        if not toks:
            continue
        total = sum(len(w) + 1 for w in toks)
        t = t0
        for w in toks:
            d = (t1 - t0) * (len(w) + 1) / total
            out.append({"w": w, "t0": round(t, 3), "t1": round(t + d, 3)})
            t += d
    return out


def words_from_whisper(video: Path) -> list[dict]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("faster-whisper is not installed: give --srt, or run `.venv/bin/pip install faster-whisper`")
    from common import load_config
    model = WhisperModel(load_config().get("whisper_model", "base"), device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(video), vad_filter=True, word_timestamps=True)
    return [{"w": w.word.strip(), "t0": round(w.start, 3), "t1": round(w.end, 3)} for s in segs for w in (s.words or []) if w.word.strip()]


def sample_frames(video: Path, duration: float, step: float = 1.0):
    cap = cv2.VideoCapture(str(video))
    t = 0.0
    while t < duration:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        yield t, fr
        t += step
    cap.release()


def bars(frame: np.ndarray) -> tuple[float, float]:
    """Fractions of the frame height that are black bars at the top and at the bottom."""
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    dark = g.mean(axis=1) < 14
    top = 0
    while top < len(dark) and dark[top]:
        top += 1
    bot = 0
    while bot < len(dark) - top and dark[-1 - bot]:
        bot += 1
    return top / len(dark), bot / len(dark)


def face_finder():
    """A function frame -> face boxes, or None when this OpenCV cannot find faces (OpenCV 5 dropped the Haar cascade; 4.x still has it)."""
    if hasattr(cv2, "CascadeClassifier"):
        cascade = cv2.CascadeClassifier(str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"))
        if not cascade.empty():
            return lambda fr: faces(fr, cascade)
    return None


def faces(frame: np.ndarray, cascade) -> list[list[int]]:
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    f = cascade.detectMultiScale(g, scaleFactor=1.12, minNeighbors=6, minSize=(max(40, frame.shape[1] // 14),) * 2)
    return [[int(x), int(y), int(x + w), int(y + h)] for x, y, w, h in f]


def inspect(video: Path, keep_clear: list[int] | None = None, srt: Path | None = None, transcribe: bool = False) -> dict:
    info = probe(video)
    finder = face_finder() if keep_clear is None else None
    secs, keep = [], []
    for t, fr in sample_frames(video, info["duration"]):
        top, bot = bars(fr)
        layout = "bars" if top >= 0.06 and bot >= 0.06 else "full"
        if not secs or secs[-1]["layout"] != layout:
            secs.append({"t0": round(t, 2), "t1": round(t + 1, 2), "layout": layout, "bar_top": round(top, 3), "bar_bottom": round(bot, 3)})
        else:
            secs[-1]["t1"] = round(t + 1, 2)
        if finder:
            for b in finder(fr):
                keep.append({"t0": round(t, 2), "t1": round(t + 1, 2), "box": b, "source": "face"})
    if keep_clear is not None:
        keep = [{"t0": 0.0, "t1": info["duration"], "box": list(keep_clear), "source": "given"}]
    words = words_from_subtitles(srt) if srt else (words_from_whisper(video) if transcribe else [])
    known = keep_clear is not None or finder is not None
    note = ("keep-clear box given by hand" if keep_clear is not None else
            "faces are found with a frontal-face Haar cascade: a profile, a mask or a dark scene can be missed, so look at the frames or pass --keep-clear" if finder else
            f"this OpenCV ({cv2.__version__}) cannot find faces (OpenCV 5 dropped the cascade): the speaker's position is unknown, so give --keep-clear x0,y0,x1,y1 or panel regions by hand")
    return {**info, "video": str(video), "sections": secs, "keep_clear": keep, "words": words, "speaker_known": known,
            "notes": [note] + (["words come from subtitles and are spread evenly over each cue"] if srt else [])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", required=True)
    ap.add_argument("--srt")
    ap.add_argument("--transcribe", action="store_true")
    ap.add_argument("--keep-clear", help="x0,y0,x1,y1 in source pixels")
    a = ap.parse_args()
    kc = [int(x) for x in a.keep_clear.split(",")] if a.keep_clear else None
    if kc is not None and len(kc) != 4:
        raise SystemExit("--keep-clear needs four numbers: x0,y0,x1,y1")
    res = inspect(Path(a.video), kc, Path(a.srt) if a.srt else None, a.transcribe)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "inspect.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    sections = ", ".join("%s %s-%s" % (s_["layout"], s_["t0"], s_["t1"]) for s_ in res["sections"])
    print(f"[inspect] {res['w']}x{res['h']} {res['fps']} fps {res['duration']} s; layouts: {sections}; {len(res['keep_clear'])} keep-clear box(es); {len(res['words'])} words")
    for n in res["notes"]:
        print(f"[inspect] note: {n}")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
