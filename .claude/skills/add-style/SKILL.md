---
name: add-style
description: Ingest a reference video (URL or local file) into the video style library. Runs the download/measure/frame-sheet pipeline, then Claude views the sheets and writes or merges a style card. Use when the user gives a reference video and wants it saved as an editing style.
---

# /add-style <url-or-file> [--script FILE] [--topic "text"]

Run from the project root (`video-styles/`). If `$ARGUMENTS` is empty, ask for a URL or file path.

## 1. Run the machine steps

```
.venv/bin/python scripts/ingest.py $ARGUMENTS
```

If the user gave a script or described the video's topic, pass it as `--script <file or text>` / `--topic "..."`. If they did not, do not ask up front; the ingest collects topic evidence on its own and you ask only if it is weak (step 3).

No API key is needed. This downloads the video and produces, in `raw/<REF_ID>/` (note the `REF_ID=` line in the output):

- `measurements.json`: cuts, shot lengths, colors, and the `audio` block (sound events, tempo, silences, cut/sound sync). These are ground truth.
- `motion.json`: bursts of on-screen activity (start, end, peak).
- `sheets/overview.jpg`: one frame per second, whole video.
- `sheets/sheet_NN_<t0>-<t1>s.jpg`: the whole video in time order, 18 labelled frames per sheet, spaced by motion (dense where things move, sparse where nothing does).
- `keyframes/`: stills at shot starts, used for thumbnails.
- `audio/`, plus entries in `music/refs/catalog.json` and `sfx/refs/catalog.json`: the soundtrack is extracted and classified automatically (see step 6).
- Topic evidence, any of: `topic.txt` / `script.txt` (user-supplied), `transcript.json` (speech, via local whisper, only when audio is audible), `source_meta.json` (title, description, uploader, categories from the source page).

Gemini is opt-in (`--gemini`) and not part of the normal flow.

## 2. Look, then write the card

View `overview.jpg` first, then every `sheet_NN` in order. Read `measurements.json` and `motion.json`.

- Describe what you see, with timestamps from the tile labels: how text enters and exits (per letter, word, line), wipes and masks, scale and position changes, overlaps, what repeats.
- Frame spacing is about 0.07 to 0.3 s inside motion, so easing is inferred (say "snappy" or "linear-looking", not exact curves) and anything faster than a tile gap is uncertain; say so.
- When the video has speech (`transcript.json` exists), the audio `onsets` and tempo mix speech syllables with real sound effects; do not read them as SFX or a beat, and ignore `cuts_with_sound_within_0.1s`. Use the transcript for what is said and when (segment times) and check whether on-screen words land on the spoken words.
- Measured cuts list only hard cuts; blur/fade scene changes show up in the sheets, not the cut list.
- Measurements win over visuals for numbers (cut times, shot lengths, colors, sound events).
- Mark anything you could not see as unclear. Never fill in plausible details.

## 3. Classify the niche (separate from the editing style)

Two independent labels per reference:

- **Editing style** = how it is made (technique). Step 4.
- **Niche** = what it is about and who it is for (subject, audience). This step.

A style card never says what the video is about; a niche card never describes technique. One style can serve many niches and one niche many styles; that relationship is learned from the registry (`library/affinity.json`), not written into cards.

Gather evidence, strongest first, and record which you used as `niche_source`:
1. `user`: `topic.txt` / `script.txt`, or what the user told you.
2. `script` / `transcript`: `script.txt` or `transcript.json` (read the whole text; note language, hook, claims).
3. `metadata`: `source_meta.json` title, description, uploader, categories (often only weak hints; descriptions can be in any language).
4. `on-screen-text`: words you read in the frame sheets.

Then:
- Read `niches/index.json`. Reuse an existing niche when its description/keywords fit; otherwise create `niches/<niche-id>/niche.md` from `niches/_template/niche.md` (kebab-case id, 5 to 10 keywords, what the content and scripts look like).
- Choose 1 to 2 `niche_ids`, 3 to 8 free-form `topics`, and a `content_kind` (`template-preview`, `showcase` for portfolio/showreel/manifesto pieces made to show off the editor's style, `talking-head`, `tutorial`, `product-promo`, `story`, `other`).
- Set `niche_confidence`: `high` when the script/user says it; `medium` for transcript/metadata that clearly agrees; `low` when evidence is thin or the video is about itself (a template preview, showreel, or demo copy tells you little about where the style gets used).
- If confidence is `low`, tell the user and ask once what niche they would use this style for; if they answer, re-register with `--niche-source user`.

## 4. Cluster the editing style

Read `styles/index.json` (build it with `.venv/bin/python scripts/build_index.py` if missing) and compare against existing styles, using technique only (pacing, motion, typography, transitions, look), never subject matter.

- Close match to an existing style: add the ref id to that style's `refs`, refine its `style.md`, and copy 2-3 of the best keyframes into its `thumbs/`.
- Otherwise: create `styles/<style-id>/` from `styles/_template/style.md`, copy 6-10 keyframes to `thumbs/`, and write `refs.txt` with the ref id and source.
- Tell the user which you chose and why; they can override.

## 5. Register and finish

Record both labels, which also rebuilds `styles/index.json`, `niches/index.json` and `library/affinity.json`:

```
.venv/bin/python scripts/register_ref.py <REF_ID> --style <style-id> --niche <niche-id[,niche-id]> \
  --topics "a,b,c" --kind <content-kind> --niche-source <source> --confidence <level> --summary "one line"
```

**Treatment.** A new style also needs `styles/<style-id>/treatment.json`, the card's look as data so the `/video` kit can draw any scene in it and mix it with other styles (`.claude/skills/video/references/mixing-styles.md`). Copy a similar style's file (`scripts/seed_treatments.py` shows the evidence used for each axis) and fill the eight axes from the card's Typography, Motion language, Graphics, Colors and Transitions sections: palette (use the measured colours in `raw/<REF_ID>/measurements.json`), type family and case, motion (enter, ease, speed, camera, energy), shape language and motif, depth, layout, transitions, texture. Set `"edited": true` so the seed script never overwrites it. Check it with `.venv/bin/python scripts/doctor.py` (every style must have a valid treatment and stay distinct from the others), and look at it with `.venv/bin/python scripts/mix_preview.py <style-id>`. If the reference has an idea that is more than an axis (a signature transition, a text effect), say so: it is a candidate component.

Report: style id and why; niche id and the evidence it came from (with confidence); the five most important style traits; low-confidence areas. Do not build a HyperFrames template here; that is a separate phase.

## 6. Audio: music and sound effects of the reference (automatic, then review)

`ingest.py` already ran `scripts/extract_audio.py <REF_ID>`. It wrote the soundtrack to `music/refs/files/`, classified it (tempo, key and mode, energy, mood, tags, build and drop, and the closest licensed tracks) in `music/refs/catalog.json`, and cut out the sound effects it found (`sfx/refs/`: role, timing, which cut or motion burst each one lands on, quality, closest licensed effects). `register_ref.py` then attaches the style and niche to the music entry.

Review it in two commands and report what you find:
```
.venv/bin/python scripts/music_kit.py refs -v | grep -A4 <REF_ID>      # the music entry and its licensed matches
.venv/bin/python scripts/sfx_kit.py refs | grep <REF_ID>                # its sound effects
```
- You cannot hear the audio. Report what was measured: tempo, key, energy, the number of effects, how many land on a cut or a motion burst, and which are marked `mixed` (the music under them could not be subtracted cleanly).
- When the video has a voice, the music cannot be separated without a source-separation model: the entry says `separation: speech-gaps-only` and `music_confidence: low` or `none`. If many references are like that, suggest the user install it (`.venv/bin/pip install demucs`; it pulls in PyTorch, several hundred MB); extraction uses it automatically on the next `extract_audio.py --force`.
- Rhythmic tracks are hard: the groove's own bass hits can be listed as effects. Effects on a cut or motion burst are the reliable ones; a `series_count` entry is one representative of a sound that repeats. Say so when it applies.
- **Licence:** music and effects from someone else's video are reference material (they stay on this machine; the files are git-ignored). They are never used in a client video by the `/video` flow. For a real video use the `similar_licensed` matches. Tell the user this once per session when they ask to use a reference's audio.

Only analyze videos the user supplied. Copy editing style, never the footage or the music; reference audio is kept for matching and study only.
