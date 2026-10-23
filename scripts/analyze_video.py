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


def generate_with_retry(client, model: str, contents, config, tries: int = 3):
    """Retry brief RPM limits and 503 overload; give up fast on daily quota so the caller can fall back."""
    for attempt in range(tries):
        try:
            return client.models.generate_content(model=model, contents=contents, config=config)
        except Exception as e:
            msg = str(e)
            daily = "PerDay" in msg or "per day" in msg.lower() or "limit: 0" in msg
            transient = any(c in msg for c in ("429", "503", "UNAVAILABLE", "RESOURCE_EXHAUSTED"))
            if daily or not transient or attempt == tries - 1:
                raise
            wait = 20 * (attempt + 1)  # free tier RPM is 5-15, so wait out the minute window
            print(f"[analyze] {model} busy, retrying in {wait}s: {msg[:100]}")
            time.sleep(wait)


def audio_facts(m: dict) -> str:
    a = m.get("audio", {})
    if not a.get("has_audio"):
        return "- audio: none\n"
    ev = ", ".join(f"{o['t']}s ({o['band']})" for o in a["onsets"][:60])
    return (
        f"- audio (you only hear it at 1 kbps, so rely on these): {a['onset_count']} sound events "
        f"(band = pitch region of the sound) at: {ev or 'none'}; tempo: "
        f"{str(a['bpm_estimate']) + ' BPM' if a['bpm_estimate'] else 'no steady beat'}; "
        f"silences: {a['silences_s'] or 'none'}; mean loudness {a['mean_rms_db']} dB. "
        "Identify what each sound is (whoosh, click, impact, riser, voice, music...) and what it syncs to.\n"
    )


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
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                          http_options=types.HttpOptions(timeout=240_000))  # ms; fail instead of hanging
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
        f"{audio_facts(measurements)}"
        "Use these for timing. Spend your effort on what the measurements cannot capture: "
        "transitions, motion, text, graphics, audio, and look.\n"
    )
    # Gemini always works from sampled frames, so send as many as fit: the video's native
    # frame rate (API maximum is 24), backed off only if the exact token count would exceed
    # the per-request budget (free tier is 250K tokens per minute).
    def part_at(rate: float):
        return types.Part(
            file_data=types.FileData(file_uri=f.uri, mime_type=f.mime_type),
            video_metadata=types.VideoMetadata(fps=rate))

    fps = round(min(measurements["fps"], cfg["fps_max"]), 2)
    tokens = client.models.count_tokens(model=cfg["gemini_models"][0], contents=[part_at(fps)]).total_tokens
    if tokens > cfg["video_token_budget"]:
        fps = round(max(1.0, fps * cfg["video_token_budget"] / tokens), 2)
        tokens = int(tokens * fps / min(measurements["fps"], cfg["fps_max"]))
    print(f"[analyze] {fps} fps, about {tokens:,} input tokens")
    video_part = part_at(fps)
    config = types.GenerateContentConfig(
        temperature=cfg["gemini_temperature"],
        response_mime_type="application/json",
        response_json_schema=json.loads(SCHEMA.read_text()),
    )
    prompt = PROMPT.read_text() + facts
    data, used, errors = None, None, []
    for model in cfg["gemini_models"]:
        print(f"[analyze] asking {model} at {fps} fps ...")
        try:
            resp = generate_with_retry(client, model, [video_part, prompt], config)
            data, used = json.loads(resp.text), model
            break
        except Exception as e:
            errors.append(f"{model}: {str(e)[:200]}")
            print(f"[analyze] {model} unavailable, trying next. ({str(e)[:100]})")
    if data is None:
        sys.exit("All free models failed or are out of quota today:\n  " + "\n  ".join(errors))

    out.write_text(json.dumps(data, indent=2))
    (d / "gemini_meta.json").write_text(json.dumps({"model": used, "fps": fps, "skipped": errors}, indent=2))
    try:
        client.files.delete(name=f.name)
    except Exception:
        pass
    print(f"[analyze] saved {out} (model: {used})")
    return data


if __name__ == "__main__":
    analyze(sys.argv[1], force="--force" in sys.argv)
