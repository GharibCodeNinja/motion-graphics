"""Step 3: have Gemini watch the video and return structured analysis (cached)."""
from __future__ import annotations

import json
import os
import sys
import time

from google import genai
from google.genai import types

from common import PROMPT, SCHEMA, load_config, ref_dir, video_path


def with_retry(fn, tries: int = 5):
    for attempt in range(tries):
        try:
            return fn()
        except Exception as e:  # rate limits / transient server errors
            msg = str(e)
            transient = any(c in msg for c in ("429", "500", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE"))
            if not transient or attempt == tries - 1:
                raise
            wait = 2 ** attempt * 5
            print(f"[analyze] transient error, retrying in {wait}s: {msg[:120]}")
            time.sleep(wait)


def analyze(ref_id: str, force: bool = False) -> dict:
    cfg = load_config()
    d = ref_dir(ref_id)
    out = d / "gemini.json"
    if out.exists() and not force:
        print(f"[analyze] cached: {out}")
        return json.loads(out.read_text())

    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY is not set. Export it in your shell, then re-run.")

    measurements = json.loads((d / "measurements.json").read_text())
    fast = measurements["avg_shot_length_s"] < cfg["fast_cut_threshold_s"]
    fps = cfg["fps_fast_cut"] if fast else cfg["fps_default"]

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    print(f"[analyze] uploading {video_path(ref_id).name} ...")
    f = with_retry(lambda: client.files.upload(file=str(video_path(ref_id))))
    while f.state and f.state.name == "PROCESSING":
        time.sleep(3)
        f = client.files.get(name=f.name)
    if f.state and f.state.name == "FAILED":
        sys.exit("Gemini failed to process the uploaded video.")

    facts = (
        "\n\nVERIFIED MEASUREMENTS (software-measured, treat as ground truth; do not contradict them):\n"
        f"- duration: {measurements['duration_s']}s, aspect ratio: {measurements['aspect_ratio']} "
        f"({measurements['width']}x{measurements['height']}), {measurements['fps']} fps\n"
        f"- hard cuts detected at (seconds): {measurements['cuts']}\n"
        f"- shot lengths (s): {measurements['shot_lengths_s']}\n"
        "Use these for timing. Spend your effort on what the measurements cannot capture: "
        "transitions, motion, text, graphics, audio, and look.\n"
    )
    video_part = types.Part(
        file_data=types.FileData(file_uri=f.uri, mime_type=f.mime_type),
        video_metadata=types.VideoMetadata(fps=fps),
    )
    config = types.GenerateContentConfig(
        temperature=cfg["gemini_temperature"],
        response_mime_type="application/json",
        response_json_schema=json.loads(SCHEMA.read_text()),
    )
    print(f"[analyze] asking {cfg['gemini_model']} at {fps} fps ...")
    resp = with_retry(lambda: client.models.generate_content(
        model=cfg["gemini_model"], contents=[video_part, PROMPT.read_text() + facts], config=config))

    data = json.loads(resp.text)
    out.write_text(json.dumps(data, indent=2))
    try:
        client.files.delete(name=f.name)
    except Exception:
        pass
    print(f"[analyze] saved {out}")
    return data


if __name__ == "__main__":
    analyze(sys.argv[1], force="--force" in sys.argv)
