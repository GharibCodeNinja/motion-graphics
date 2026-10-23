---
name: add-style
description: Ingest a reference video (URL or local file) into the video style library. Runs the download/measure/Gemini pipeline, then writes or merges a style card. Use when the user gives a reference video and wants it saved as an editing style.
---

# /add-style <url-or-file>

Run from the project root (`video-styles/`). If `$ARGUMENTS` is empty, ask for a URL or file path.

## 1. Run the machine steps

```
.venv/bin/python scripts/ingest.py "$ARGUMENTS"
```

This downloads the video, measures it, extracts keyframes, and asks Gemini to analyze it. It needs `GEMINI_API_KEY` in the environment; if missing, tell the user to export it and stop. Note the `REF_ID=` line in the output.

Working data lands in `raw/<REF_ID>/`: `measurements.json`, `gemini.json`, `keyframes/`.

## 2. Reconcile and write the card

Read `measurements.json`, `gemini.json`, and view the images in `keyframes/`.

- Measurements are ground truth (cut count, shot lengths, colors, and the `audio` block: sound-event timestamps, tempo, silences, cut/sound sync). Gemini hears audio at only 1 kbps, so for SFX and beats trust `measurements.json`, and use Gemini only to name what a sound is.
- Measurements are ground truth (cut count, shot lengths, colors, tempo). When Gemini disagrees, use the measurement and record the conflict in the card's "Conflicts and uncertainty" section.
- Use the keyframes to confirm look, typography, and framing. Do not copy Gemini claims that the frames contradict.
- Gemini's own `confidence` rating is not reliable (it rated a badly wrong first test run "high"). Judge accuracy by checking against measurements and keyframes.
- Items Gemini marked "unclear" stay unclear; do not fill them in.

## 3. Cluster

Read `styles/index.json` (build it with `.venv/bin/python scripts/build_index.py` if missing) and compare against existing styles.

- Close match to an existing style: add the ref id to that style's `refs`, refine its `style.md`, and copy 2-3 of the best keyframes into its `thumbs/`.
- Otherwise: create `styles/<style-id>/` from `styles/_template/style.md`, copy 6-10 keyframes to `thumbs/`, and write `refs.txt` with the ref id and source.
- Tell the user which you chose and why; they can override.

## 4. Finish

Run `.venv/bin/python scripts/build_index.py`, then report: style id, one-line summary, the five most important traits, and any low-confidence areas. Do not build a HyperFrames template here; that is a separate phase.

Only analyze videos the user supplied. Copy editing style, never the footage or music.
