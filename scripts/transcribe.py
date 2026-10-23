"""Step 2b: speech transcript (the 'script') via local faster-whisper, if the video has speech.

Writes raw/<ref-id>/transcript.json: {language, text, segments: [{start, end, text}]}.
Skips silently when the audio is silent/music-only or faster-whisper is not installed.
A script supplied by the user (--script) always takes priority over this transcript.
"""
from __future__ import annotations

import json
import sys

from common import load_config, ref_dir, video_path


def transcribe(ref_id: str) -> dict | None:
    d = ref_dir(ref_id)
    out = d / "transcript.json"
    if out.exists():
        return json.loads(out.read_text())
    m = json.loads((d / "measurements.json").read_text())
    a = m.get("audio", {})
    if not a.get("has_audio") or a.get("mean_rms_db", -120) < -55:
        print("[transcribe] skipped: no audible audio")
        return None
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("[transcribe] skipped: faster-whisper not installed (pip install faster-whisper)")
        return None
    model = WhisperModel(load_config().get("whisper_model", "base"), device="cpu", compute_type="int8")
    segs, info = model.transcribe(str(video_path(ref_id)), vad_filter=True)
    segments = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]
    text = " ".join(s["text"] for s in segments).strip()
    result = {"language": info.language, "language_probability": round(info.language_probability, 2),
              "text": text, "segments": segments}
    if not text:
        print("[transcribe] no speech found (music or effects only)")
        return None
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"[transcribe] {len(segments)} segments, language {info.language}, {len(text.split())} words")
    return result


if __name__ == "__main__":
    transcribe(sys.argv[1])
