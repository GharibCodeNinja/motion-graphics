# Video Style Library: Project Plan

## Goal

An autonomous workflow where Claude edits videos or creates motion-graphic videos in HyperFrames by choosing from a library of reference videos clustered into styles. The user drops in references they like; Claude recommends a style based on the content, topic, and the user's answers to a few questions.

## Two flows

1. **Edit an existing video.** Claude probes the footage, asks a few questions, recommends 2-3 styles from the library, and after confirmation builds the edit in HyperFrames.
2. **Create from scratch.** Claude asks questions, picks a style, outputs the images/footage needed as descriptive prompts, then builds the video once assets exist.

## Core design decision

Do not show Claude raw videos at request time. Distill each reference **once, at ingestion,** into a structured **style card** plus a reusable **HyperFrames template**. Selection then reads short text cards (fast, cheap, consistent). Gemini watches the video once; Claude does everything else.

## Architecture

```
video-styles/
  PLAN.md
  prompts/analyze_video.md          # detailed Gemini prompt (done)
  schemas/video_analysis.schema.json  # Gemini structured-output schema (done)
  scripts/
    ingest.py            # orchestrates the ingestion pipeline
    download.py          # yt-dlp wrapper
    measure.py           # ffmpeg / PySceneDetect / audio measurements
    analyze_video.py     # Gemini call (model name from config; cached)
    keyframes.py         # extract keyframes per cut
    build_index.py       # regenerate index.json from style cards
  config.json            # model name, fps rules, paths
  inbox/                 # drop reference files / links.txt here
  raw/<ref-id>/          # video, measurements.json, gemini.json, keyframes
  styles/
    index.json           # id, name, tags, best_for, mood, pace, aspect, energy
    <style-id>/
      style.md           # the style card (human + Claude readable)
      thumbs/            # 6-10 keyframes
      template/          # HyperFrames composition skeleton
      refs.txt           # reference ids / original links
  .claude/skills/
    add-style/SKILL.md   # /add-style <url|file>
    video/SKILL.md       # /video: intake, selection, build
```

## Style card (`style.md`) contents

Pacing, motion language, typography/captions, color/look, audio, graphics, footage types, best/worst content fit, required assets (as prompt templates), and HyperFrames implementation notes. Frontmatter holds the tags used by `index.json`.

## Decision (2026-10-23): Gemini removed from the default flow

Gemini's analysis needed manual correction and missed or over-claimed on easing and audio, so ingestion no longer uses it. Claude analyzes the video itself from `scripts/contact_sheets.py` output: a 1 fps overview plus frame sheets whose frames are spaced by motion (dense where things move, up to about 15 fps; sparse where static). On the first real reference this recovered detail Gemini missed (scattered-letter assembly, slat reveal, mosaic shatter, L-brackets vs arrows). Cost trade-off: about 7 images per reference go through Claude instead of a free Gemini call. `scripts/analyze_video.py`, the prompt, schema and model chain remain in the repo, opt-in via `ingest.py --gemini`.

## Two classification axes: editing style and niche

Each reference is classified twice, independently, and the link is stored in `library/refs.json`:

| Axis | Question | Lives in | Evidence |
|---|---|---|---|
| **Editing style** | How is it made? | `styles/<id>/style.md` (technique only) | frame sheets, measurements |
| **Niche** (+ topics, content kind) | What is it about, for whom? | `niches/<id>/niche.md` | user topic/script > transcript (local whisper) > source title/description/categories > on-screen text |

`scripts/build_index.py` writes `styles/index.json`, `niches/index.json` and `library/affinity.json` (niche x style -> ref ids). Each registry entry records `niche_source` and `niche_confidence`; template previews and showreels are about themselves, so their niche is `low` confidence and the skill asks the user once which niche they would use the style for.

**How `/video` will choose a style (Phase 4):**
1. Establish the user's niche and topics from the script or footage transcript (if available) plus the intake answers; match to `niches/index.json` (or create a new niche).
2. Candidate styles = styles seen in that niche (`affinity.json`, weighted by ref count and confidence) plus styles whose `best_for`/`mood`/`pace`/aspect fit the answers. The style card's `best_for` is a soft, technique-based hint and the cold-start fallback for niches with no references.
3. Rank 2-3 with reasons (what the niche evidence says, what the style's technique gives), show thumbnails, user confirms.

## Reference collection (2026-10-23)

50 candidate links gathered for user review (nothing downloaded or analyzed): `review/candidates.json` (links and my style/niche guesses), `review/candidates.html` (review page with approve/reject, published as an artifact; decisions saved to its `decisions` collection). 30 vertical YouTube Shorts (found through hashtag feeds, then verified with the `/shorts/` URL test plus oEmbed) and 20 horizontal YouTube videos. Not covered: Pinterest, Behance, Dribbble, Instagram, TikTok (need a logged-in browser; Claude in Chrome tools were not available in this session) and Vimeo (installed yt-dlp requires login for it).

Known issue: the venv's yt-dlp (2025.10.14, capped by Python 3.9) fails on YouTube with "The page needs to be reloaded". Before running `/add-style` on YouTube links, install a current yt-dlp (it needs Python 3.10+, e.g. `brew install yt-dlp`) and point `scripts/download.py` at it.

## Progress log

- 2026-10-24: yt-dlp from Homebrew (2026.10.21) now used for YouTube; downloads capped at 720p. Batch 1 of the 19-link queue ingested (4 videos); each landed in its own new style, so the library has 6 styles, 5 niches, 6 references. Bug fixed along the way: frame-sheet tiles are now sized to each video's aspect ratio (landscape sheets were squashed). Remaining queue: 15 links (`inbox/links.txt`; processed ones in `inbox/processed.txt`).

- 2026-10-24 (later): all 19 queued references ingested. Library: 18 styles, 10 niches, 21 references (`library/refs.json`). 15 references added in one pass; 12 new styles (two of them merge two references: mono-beat-flip-kinetic-type, flat-object-morph-journey; showreel-montage merges two reels). Long videos were read from the 1 fps overview plus 2 to 4 of their frame sheets, and each card lists which stretches came from the overview only. Roughly 120K new tokens for the 15 videos, about 8K each. Many references are self-referential (reels, templates, student pieces), so their niche confidence is low and `motion-design-templates` is the catch-all; real niche evidence will come from user-supplied topics.

- 2026-10-24: HyperFrames 0.8.189 set up in `studio/` (blank 1920x1080 starter, pinned version in its npm scripts). Verified: `npm run check` passes and `npm run render` produced a 10 s 1080p H.264 video in about 11 s on this machine (Apple M1, headless Chrome already cached, FFmpeg 9.0.2). Telemetry turned off (`npx hyperframes telemetry enable` to restore). The optional HyperFrames AI skills were not installed (`npx hyperframes skills update` installs them from GitHub); optional extras not installed: local TTS (Kokoro), local music (MusicGen), Docker. Phase 3 (a template per style) can start.

- 2026-10-24: first real build with HyperFrames: "Let's make your website stand out" (`studio/gen_website_standout.py` generates `studio/index.html`; vertical 1080x1920, 14.5 s, 30 fps). Style mix: monochrome-beat-flip kinetic type (words, flips, row stack) plus hard beat cuts of the user's four website design videos in cards over a scrolling "STAND OUT" wall. Soundtrack: Mixkit "Let's Move" (EDM, free license), 15 s clip. Learned: (1) the clip has two pulse grids (build-up 0.455 + 0.5k, drop 0.215 + 0.5k in file time), so build-up events and drop events must be authored on different grids; HyperFrames `beats` follows the build-up grid. (2) Lint rules to respect: never time both a wrapper and the video inside it; put baseline `set()`s for any element tweened repeatedly with `fromTo`, or the last `from` leaks into earlier frames; full-bleed layers need explicit width/height. (3) My download cap measured the long side, so vertical sources came down at 360p; fixed to `[height<=1280][width<=1280]`. Draft render: 21 s.

- 2026-10-24: website-standout generalized: `PALETTE` (7 presets) and `TRACK` (per-track measurements in `studio/tracks.json`, produced by `studio/analyze_track.py`: drop hit, beat period, build-up pulse offset). `studio/render_matrix.sh "red electric" "836 412 445 190"` renders every combination. Verified on all 8 renders that the drop's bass hit lands within 30 ms of 6.5 s. Tempo-dependent choices: cut period = beat period, or two beats when faster than ~140 BPM (OVO at 174 BPM cuts every 0.69 s); number of design shots and the end-card start follow from it.

- 2026-10-24 (later still): three more YouTube Shorts and seven Pinterest videos added (25 -> 32 references). The seven Pinterest pieces are all voiceover-led vertical pieces, each its own new style (7 new styles, total 27); new niches: motivation-and-mindset, ai-and-automation, e-commerce-and-retail. Observation: voiceover-driven vertical pieces are now the bulk of the library, so the style choice for a user's script will often be decided by the transcript's tone (opinion hot take, product explainer, motivation quote, agency promo).

## Video creation flow (the `/video` skill)

`/video` runs the agency flow with five gates: interview (brief) -> script (accept, regenerate or edit) -> storyboard prompts (only if the script needs generated images) -> style choice from the library (one reference or a named blend) -> build, mix and render. Several styles of one video are rendered at the same time only when the client asks (`render_variants.py --variants`, concurrency capped by free memory).

Pieces (all in `scripts/` unless noted): `new_project.py` (a HyperFrames project plus spec files under `projects/<slug>/`), `project_state.py` (resumable stage), `script_check.py` (beat-table validator and asset needs), `storyboard_prompts.py` (writes prompts only when a beat needs `gen:` imagery), `rank_styles.py` (niche evidence, format, energy, tone, voiceover, duration; explains every score), `music_kit.py` (356 Mixkit tracks analysed for tempo and drop position), `sfx_kit.py` + `sfx/curated.json` (310 sound effects, role-tagged, with measured attack and peak times), `sfx_plan.py` (places each effect so its attack lands on the event frame; alternates files; layers), `mixdown.py` (one finished audio file: effects on exact samples, music ducked under strong hits and voiceover, levelled until edit-carrying effects clear the bed, two-pass loudness to -14 LUFS, limiter), `render_variants.py`, `verify_render.py` (sync by cross-correlation, loudness, peak, first frame, masked effects), `selftest_flow.py` (renders a small project and two parallel variants end to end).

Lessons recorded while building it: HyperFrames refuses to render a mix whose summed peak clips, and per-clip volumes cannot be made safe when clips overlap, hence the single mixdown file. Title-based sound classification picked foley (punches, sword hits) for "slams", hence the curated list. A transient detector cannot judge audibility on a loud mix; comparing the mix with and without each effect can. The renderer places the audio file with +0.0 ms error, so sync depends only on the planned times.

Sound design v2 (after client feedback that the effects were boring and robotic): catalog grew from 310 to 707 effects (more Mixkit categories; foley flagged with word-boundary matching), richer measurements (noisiness, low/high energy, pitch), `sfx/pools.json` of purpose-named pools, `sfx_plan.py` rewritten around layered recipes with no-repeat draws, per-hit pitch/level/pan variation and key-aware tuning (`music_key.py`), `mixdown.py` with pitch and pan and whole-event levelling. Measured on the Veyrox reel: 17 to 73 different files, slams from 2 to 27 files. Lesson: a title-based role list gives only a handful of usable "impact" files; layered body plus transient recipes multiply them. Lesson: substring matching of a foley word list excluded "notification" (contains "cat"); use word boundaries.

Reference audio (added with the 33rd reference): `scripts/extract_audio.py` extracts the soundtrack of every reference and classifies it (shared features in `audio_features.py`: tempo, key, brightness, bass weight, dynamics, build and drop; numpy only), estimates a music bed with the detected effects removed, and cuts out the sound effects it finds: a median-over-time estimate of the music is subtracted, events in the residual are clustered by spectrum, repeating series are collapsed, hits that land on a cut or motion burst are always kept. Each entry lists the closest licensed (Mixkit) tracks or effects. Catalogs are committed (`music/refs/catalog.json`, `sfx/refs/catalog.json`); the audio files are git-ignored because they are third-party. Verified against a synthetic ground-truth track (`selftest_audio.py`: 4 of 4 planted effects found with correct roles, 0 false positives). Known limits: videos with a voice need a separation model (not installed); in tightly rhythmic tracks the groove's bass hits can be listed as effects, so cut-synced entries are the reliable ones; the sound under an effect cannot always be subtracted cleanly (`quality: mixed`). Lessons: grid-timing alone cannot tell a designed sound that lands on a beat from a hi-hat; repetition across the track and sync with the picture can. Licensed music catalog now carries key, mode, brightness and bass weight (354 of 356 tracks).

Roadmap steps 1 and 2 done (reliability and leverage):
- Frame QA (`frame_qa.py`, tested by `selftest_qa.py` with one planted defect per check) found a real defect in the shipped Veyrox video that no earlier check or snapshot caught: the "won" badge was positioned 80 px below the frame, so it never appeared. It also showed that the step captions sat under the Reels interface. Both fixed in the kit build.
- `hfkit`: a Video core plus ten components ported from the hand-written Veyrox generator (hook, flip phrase, question word, grunge-paper beat, AI+CRM flow demo, benefit icons, coin growth, silhouette calm, CTA comment, end card), a declarative `storyboard.json`, `kit_build.py`. The port was verified before any fix was applied: 81 of 81 sound events identical and 38 compared frames visually near-identical (worst 0.44 percent of pixels). Golden frames of the fixed storyboard (`tests/golden/veyrox-kit`) now guard it; a different accent colour is shown to fail the comparison.
- Animatic gate (`animatic.py`): a self-contained page with real frames, concept, on-screen text, sound plan and per-beat comment boxes, approved before audio and render (Stage 4b of the video skill).
- Reliability: `doctor.py`, `requirements.txt` (+ lock), `Makefile`, `vendor_assets.py` (fonts and GSAP into the project, verified to render with fonts embedded locally), integrity guards on the sound and music catalog builds (a scrape that shrinks the catalog is kept merged, with `build_meta.json` recording listed vs analysed), accepted-warning mechanism in storyboards.
- Known limits: components are 9:16 only; flow_demo is the only process-demo pattern; the skill has still never been invoked through the real `/video` command; variants (several styles of one video) are untested beyond a colour swap; projects/veyrox-ai-ar is the shipped hand-written v5 (kept for reference), projects/veyrox-kit is the maintained v6.

Step 2b (variety, done after the user pointed out that a kit makes every video alike):
- Treatments: `styles/<id>/treatment.json` for all 28 styles, written by hand from the cards (`seed_treatments.py` shows the evidence per axis), eight axes, `hfkit/treatment.py` (`compose` mixes axes across styles with provenance and coherence notes), per-beat styles, `mix.py` (list, show, suggest, compose, apply, check), `mix_preview.py`, brand colours mapped onto the palette, a fingerprint (`hfkit/fingerprint.py`) that makes `kit_build` and `mix.py check` warn when a video is too close to an earlier one.
- Components: six treatment-native ones and two media ones (`media_window`: card, circle, arch or full-bleed frame with a slow push-in; `cutout_parallax`: subject in front of giant words) in 9:16, 1:1 and 16:9; `scripts/cutout.py` (GrabCut-based, 0.931 overlap against a known outline on clean input; real photos with busy backgrounds, hair or glass will be worse).
- Measured: all 28 styles build the sample video with 0 frame-QA errors; no two styles share more than 6 of 9 treatment features; six fictional briefs with six different story structures build as six videos with a closest-pair similarity of 0.49 (limit 0.55); the media selftest passes on six treatments including the HyperFrames lint.
- Bugs the tests found and that were fixed: mask entrances clipped descenders; stacked text overflowed in Arabic; a font weight a family does not have stopped a mix; transition overlays set a CSS transform that GSAP also animates (rejected by HyperFrames; the frame QA cannot see it, only `hyperframes check` and `lint` can); old-style numerals in a serif font made "40" read like "4O".
- Simulation: `projects/kiln-clay-drop` (a fictional ceramics studio; all answers and pictures are made up; the images are vector illustrations drawn by `tests/dummy_client/make_assets.py`) went through brief, script (two versions), style options with previews, animatic, music, sound design, mix, HyperFrames check, render and verification. Findings from running it are listed in `projects/kiln-clay-drop/delivery_note.md`.
- Known limits: the library is still mostly single-reference styles, so a treatment is one video's choices; the media components expect the client's own files (nothing is generated); the animatic and previews use placeholder copy until the real script exists; layouts are limited to center, left, stack, diagonal, top and bottom; the skill has still not been run through the real `/video` slash command.

Step 2c (motion vocabulary, from a review of a public motion-graphics skills repo, rewritten, nothing copied):
- Motion blur: HyperFrames has an internal sub-frame blur but documents no switch, so `scripts/motion_blur.py` renders at 4x frame rate and blends 2 of every 4 sub-frames (180 degree shutter). Measured on the Kiln & Clay video: 89 s render + 11 s blend for 22 s, edge energy on the fastest frames 0.86 of the sharp render (0.74 in the selftest), audio sync +0.0 ms, loudness unchanged.
- Springs (`SPRING(w, z)` as a GSAP ease and `track()` in the page prelude), three spring eases, `push` camera, `hud: viewfinder`, `carry` transition, `v.camera`, `v.icon`, 47 vendored Lucide icons, `typing_ui`, `signature_visual` (cubes, particles, blob), icon support in `list_reveal` and `ui_card`.
- Bugs found by the new tests and fixed: the CSS-transform conflict (HyperFrames rejects a CSS transform that GSAP also animates) also existed in `ui_card` and `compare_split`; the earlier tests could not see it because only `hyperframes check` does, so it is now part of `selftest_motion.py`, `selftest_media.py` and `selftest_treatments.py`. A cube field wider than its canvas was cropped; a first guess at an icon path in a test was wrong.
- Not done from that review at the time: the sound measurement upgrades (kick check, mono check, peak headroom on the MP4, five timestamps, CREDITS.txt) and the audition page (both done in step 2d); SAM 2 cut-outs and a motion-broll mode for client footage (both done in step 3).

Step 3 (seven ideas, built and tested; nothing committed until asked):
- Brand and wording from a URL (`site_probe.mjs`, `brand_from_url.py`, `selftest_brand.py`), before/after page (`compare_page.py`, in `selftest_output.py`), five explainer components (`selftest_explainers.py`: English, Arabic, 16:9, 1:1, eight refusals), `hero_journey` (`selftest_journey.py`: path numbers, four formats, refusals), footage mode (`broll_inspect.py`, `broll.py`, `selftest_broll.py` on a synthetic clip), SAM 2 (`cutout_sam.py`: click points and the fallback are tested, the model run is not), loop check, 60 fps, curved cursor, centred blur shutter (`selftest_motion.py`).
- Limits: no real interview was used for footage mode and faces cannot be found automatically with the installed OpenCV 5 (hand-given keep-clear box); SAM 2 has never been run; the journey has no loop or slow-motion launch; 60 fps costs about 8 times a 30 fps sharp render and platform support is unchecked.

Step 2d (sound measurement and delivery, from the same review):
- Added: kick-versus-grid check, mono-downmix loudness, peak after the AAC encode with a limiter loop and a per-project calibration against the real render, `sound_report.py` (SOUND.md, CREDITS.txt, five timestamps, proof pictures), the audition page with swaps and a never-use list, `licences.py` with a snapshot of the live Mixkit licence text.
- Measured on the first video run through it (Kiln & Clay): the delivered peak was -1.2 dBFS with the plain limiter, a plain local AAC encode predicted -2.3 (the renderer's encoder overshoots +1.1 dB more on some transients), and after one calibrated remix the delivered peak was -3.0 dBFS at -14.2 LUFS with the simulation within 0.1 dB.
- Bugs the ground-truth tests caught in my own first versions: the mono meter measured stereo (an output option applied after the filter; verify_render had the same bug); the beat period was quantised to the 2.9 ms analysis step, which drifts about 20 ms over 24 beats and was inflating the kick offset; the drop detector landed 40 ms early on a hard hit; a kick's envelope peak (not its onset) was being compared with a hit-anchored grid; the "wandering kicks" threshold was too lenient.
- Findings on shipped work, to review by ear (not changed): Veyrox's kicks start about 31 ms after its drop-anchored grid (spread 1.7 ms) and its storyboard grid period is 0.4992 s where the track measures 0.5000 s (about 20 ms of drift over the 26 beats after the drop); the Kiln & Clay stat-reveal chime sits only +0.5 dB over the music, the lowest margin in that video. Mono (-3 dB-law) worst-case peaks are above 0 dBFS on Veyrox (+1.3), so a mono phone speaker may clip its loudest hits.
- Licence facts read from mixkit.co/license on 2026-10-28: the music licence does NOT allow TV and radio broadcast, video games, or CDs and DVDs, and forbids remixing, claiming, or registering with a rights service; the sound-effects licence is broader (TV, games and films included) but forbids redistributing files on their own, as stock, in a tool or template, or with source files. Both point to User Terms that the tool does not read.
- Not done: SAM 2 cut-outs, a motion-broll mode, Veyrox's grid-period correction.

Step 2e (delivery folder): `output/<slug>/` per project, filled by `publish_output.py` (hooked into `render_variants.py`, `motion_blur.py`, `sound_report.py`; `new_project.py` creates the folder), with previous versions kept, `delivery.json`, and the doctor warning when a rendered project has no output folder. Publishing the three existing projects exposed a stale file: Kiln & Clay's blur version still carried the old mix (peak -1.0 against -3.0 dBFS), so it was re-rendered; the skill now says to re-render the blur version after any remix.
- A second look at the reviewed repo's `explainer-engaging`, `explainer-high-energy` and `motion-broll` (read in full after a first pass that skipped their later sections): not yet adopted are the one-take "hero travels through stations" video (physics path with parabolic hops landing on beats, squash and stretch, a slow-motion launch, a camera that blends following with fixed framings, a 3D-tilted pull-out reveal, a seamless-loop rule), 60 fps finals, and the "one shape that morphs, driven by a cursor" scene model.

## Status

- Phase 0: done except HyperFrames check and a real reference video (Gemini key verified) (see Open questions). Python deps live in `.venv` (system Python is 3.9, so config is JSON, not TOML).
- Phase 1: scripts written. download, measure, keyframes tested on synthetic clips; the Gemini call ran end to end on a synthetic clip (schema accepted, 13/13 sections). Without hints Gemini got duration, aspect, and cut times wrong while rating itself "high" confidence, so measured facts are now injected into the prompt as ground truth (verified: it then matched). Style-quality still untested on a real reference.
- Classification: two-axis registry built; first reference registered (style: grunge-paper-kinetic-type, niche: motion-design-templates, low confidence). Transcription via local faster-whisper (`scripts/transcribe.py`, base model) is wired in and runs only when the audio is audible; source metadata (`source_meta.json`) is saved for URLs.
- Phases 2-5: not started.

## Gemini models (free tier only)

Limits read from the user's AI Studio rate-limit page (2026-10-23). Only free text-out models are used; paid-only ones (2.5 Pro, 3.1 Pro, 4 Argon, Omni, 2 Flash) show 0/0/0 and are never called.

| Model | RPM | TPM | RPD |
|---|---|---|---|
| Gemini 3.8 Flash | 5 | 250K | 2 |
| Gemini 3.6 Flash | 5 | 250K | 20 (per user; screenshot RPD column was clipped) |
| Gemini 3 Flash | 5 | 250K | 2 |
| Gemini 3.5 Flash-Lite | 15 | 250K | 5 |
| Gemini 3.1 Flash-Lite | 15 | 250K | 5 |

The RPD column in the screenshots was clipped at the edge, so the true daily limits are likely higher than shown (user reports 20/day for 3.6 Flash); verify in AI Studio.

The daily request limit may still be the constraint (one reference = one request). `config.json` holds an ordered fallback chain, best first; when a model is out of daily quota or overloaded, the next is tried. About 16 references per day across the chain. 2.5-generation models are excluded. `raw/<id>/gemini_meta.json` records which model produced each analysis.

### Test findings (synthetic motion-graphics clip, gemini-3.6-flash)

- At 1 fps Gemini missed every animation (slide-in, wipe, pop, audio). The old fps rule keyed off cut rate, which is wrong for motion graphics. Now fps = min(8, token budget / duration).
- At 8 fps it caught the wipe (direction and ~0.375s duration) but still called text entrances "instant pop" and reported no audio. Static facts (text, colors, layout) were right.
- At 24 fps (API max; native rate, ~10K tokens for a 6s clip) via gemini-3-flash-preview: caught the HELLO slide-in from the left, the wipe (0.375s), and the word-by-word ONE/TWO/THREE reveal at the right times (4.58/5.0/5.42s vs true 4.6/5.0/5.4). Still missed the BIG overshoot pop and called the wipe's easing ease-out (true: linear).
- Gemini cannot skip sampling: video is always frames. Max fps is 24 (30 is rejected). Audio is processed at 1 kbps mono, so it cannot be trusted for SFX detail; measure audio ourselves.
- Audio measurement added (`measure.py`): sound-event timestamps with strength and pitch band, tempo with confidence, loudness per second, silences, and cut/sound sync. Tested on synthetic clips: 12/12 clicks at the right times, 120 BPM exact, a low 200 Hz tone correctly banded "low", a steady tone gives 0 events and no tempo. These facts are injected into the Gemini prompt; Gemini then named the sounds and matched them to visuals (it slightly over-claimed sync: the clicks are a fixed 120 BPM grid, only some coincide with text pops). Untested on real music or speech.
- Implication: Gemini is reliable for structure/look and partly for transitions, not for text easing or audio on its own. Plan to have Claude inspect dense frame strips around text events, and add audio onset timestamps to `measure.py`. Re-test on a real reference.

## Phases

### Phase 0: Prerequisites (small)
- Confirm HyperFrames is installed and renders a trivial composition.
- Install `ffmpeg`, `yt-dlp`, `scenedetect`, `google-genai`.
- Set `GEMINI_API_KEY` in the environment (never stored in the repo).
- Choose the Gemini model from the pricing page; put it in `config.json`.

### Phase 1: Ingestion pipeline (core)
1. `download.py`: fetch a link with yt-dlp, or accept a local file.
2. `measure.py`: cut timestamps, shot lengths, dominant colors, audio BPM, transcript. These are ground truth.
3. (Superseded, now opt-in) `analyze_video.py`: upload to the Files API, run the prompt with the JSON schema, temperature 0-0.3, default media resolution; custom fps (5-10) for fast-cut videos; retry/backoff on rate limits; cache output in `raw/<ref-id>/gemini.json`.
4. `keyframes.py`: one frame per cut plus a few mid-shot frames.
5. Claude reconciles Gemini against measurements (measurements win), views keyframes, and writes the style card.
6. Success test: run 1 reference and check the style card is detailed enough to reproduce.

### Phase 2: Clustering and the library
- On each new card, Claude compares against `index.json`: merge into an existing style (add the reference, refine the card) or create a new one; the user can override.
- Seed with 10-20 references covering distinct styles.
- `build_index.py` regenerates `index.json` from the cards.

### Phase 3: HyperFrames templates
- For each style, build a parametrized composition (text slots, asset slots, timing from pacing, easing from the card).
- First style is built by hand with Claude to establish the pattern; later styles reuse shared components (caption engine, transition set, color tokens).
- Validate by re-creating a short clip close to the reference and comparing side by side.

### Phase 4: `/video` skill
- **Intake:** probe footage (duration, transcript, topic) or ask about topic, audience, length, platform, tone, text density.
- **Select:** rank top 2-3 styles from `index.json` with reasons and thumbnails; the user confirms.
- **Edit flow:** cut plan from the style's pacing, then build from the template.
- **From-scratch flow:** list required assets as descriptive prompts from the style's asset needs; generate or accept them; build.
- **Output:** render, review a preview, iterate.

### Phase 5: `/add-style` skill and autonomy
- `/add-style <url|file>` runs the whole ingestion.
- Optional batch mode: process everything in `inbox/` (including a `links.txt`).
- Optional later: Gemini analysis of the user's own footage in the edit flow; a second verification pass (deliberately deferred).

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Gemini hallucinates details or timings | Require timestamps; allow "unclear"; ffmpeg measurements override; Claude spot-checks keyframes |
| Easing/motion only approximated | Template + side-by-side check; tune parameters per style |
| Free-tier quotas or model changes | Model name in config; cache every result; backoff/retry; paid fallback costs cents |
| Privacy of free-tier data | Use only public references through the free tier; verify the terms before sending the user's own footage |
| TikTok/IG/Pinterest download fragility and ToS | Prefer local files; yt-dlp best-effort; copy editing style only, never footage or music |
| Subjective style choice | Always show the top picks for confirmation |
| Style drift as the library grows | Index regenerated from cards; periodic re-cluster review |

## Open questions

1. HyperFrames installed? Which version/source?
2. Library location: `~/personal/video-styles` (assumed).
3. Seed reference videos or links to start with.
4. Target platforms and aspect ratios (9:16 only, or also 16:9/1:1)?
5. Image generation for the from-scratch flow: which tool should produce the assets?

## Definition of done (v1)

- `/add-style` turns a link or file into a style card, thumbs, and template.
- At least 5 distinct styles in the library.
- `/video` handles both flows end to end and renders a video using a recommended style.
