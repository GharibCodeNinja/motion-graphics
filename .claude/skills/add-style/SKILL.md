---
name: add-style
description: Ingest a reference video (URL or local file) into the video style library. Runs the download/measure/frame-sheet pipeline, then Claude views the sheets and writes or merges a style card. Use when the user gives a reference video and wants it saved as an editing style.
---

# /add-style <url-or-file>

Run from the project root (`video-styles/`). If `$ARGUMENTS` is empty, ask for a URL or file path.

## 1. Run the machine steps

```
.venv/bin/python scripts/ingest.py "$ARGUMENTS"
```

No API key is needed. This downloads the video and produces, in `raw/<REF_ID>/` (note the `REF_ID=` line in the output):

- `measurements.json`: cuts, shot lengths, colors, and the `audio` block (sound events, tempo, silences, cut/sound sync). These are ground truth.
- `motion.json`: bursts of on-screen activity (start, end, peak).
- `sheets/overview.jpg`: one frame per second, whole video.
- `sheets/sheet_NN_<t0>-<t1>s.jpg`: the whole video in time order, 18 labelled frames per sheet, spaced by motion (dense where things move, sparse where nothing does).
- `keyframes/`: stills at shot starts, used for thumbnails.

Gemini is opt-in (`--gemini`) and not part of the normal flow.

## 2. Look, then write the card

View `overview.jpg` first, then every `sheet_NN` in order. Read `measurements.json` and `motion.json`.

- Describe what you see, with timestamps from the tile labels: how text enters and exits (per letter, word, line), wipes and masks, scale and position changes, overlaps, what repeats.
- Frame spacing is about 0.07 to 0.3 s inside motion, so easing is inferred (say "snappy" or "linear-looking", not exact curves) and anything faster than a tile gap is uncertain; say so.
- Measurements win over visuals for numbers (cut times, shot lengths, colors, sound events).
- Mark anything you could not see as unclear. Never fill in plausible details.

## 3. Cluster

Read `styles/index.json` (build it with `.venv/bin/python scripts/build_index.py` if missing) and compare against existing styles.

- Close match to an existing style: add the ref id to that style's `refs`, refine its `style.md`, and copy 2-3 of the best keyframes into its `thumbs/`.
- Otherwise: create `styles/<style-id>/` from `styles/_template/style.md`, copy 6-10 keyframes to `thumbs/`, and write `refs.txt` with the ref id and source.
- Tell the user which you chose and why; they can override.

## 4. Finish

Run `.venv/bin/python scripts/build_index.py`, then report: style id, one-line summary, the five most important traits, and any low-confidence areas. Do not build a HyperFrames template here; that is a separate phase.

Only analyze videos the user supplied. Copy editing style, never the footage or music.
