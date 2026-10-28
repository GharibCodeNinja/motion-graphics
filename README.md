# video-styles

A library of video editing styles distilled from reference videos, used by Claude to edit or create motion-graphic videos in HyperFrames. See `PLAN.md` for the design.

## Setup

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
# Optional, only for `ingest.py --gemini`:
# export GEMINI_API_KEY=...   # from https://aistudio.google.com
```

Also needs `ffmpeg` on the PATH.

## Ingest a reference

```
.venv/bin/python scripts/ingest.py <url-or-file>
```

This downloads the video, measures it (cuts, colors, audio events), and builds frame sheets for Claude to view. Gemini analysis is off by default (`--gemini` to enable).

Or run `/add-style <url-or-file>` in Claude Code from this folder; it runs the pipeline and then writes the style card and files it into `styles/`.

## HyperFrames (rendering)

`studio/` is a HyperFrames project (HTML + GSAP compositions rendered to MP4 by the `hyperframes` CLI; needs Node 22+ and FFmpeg).

```
cd studio
npm run dev        # live preview in the browser
npm run check      # lint, runtime, layout, contrast
npm run render     # render index.html to MP4
```

## Making a video: `/video`

`/video` interviews you like an agency, writes a script you can accept, regenerate or edit, lists storyboard image prompts only if the script needs generated images, builds the video from one or more styles in the library with music and sound effects, and renders it. See `.claude/skills/video/SKILL.md`. Several styles of one video are rendered at once only if you ask.

One-time setup for sound: `python scripts/sfx_kit.py build` (about 310 effects) and `python scripts/music_kit.py build` (about 350 tracks, several minutes). Check everything works: `python scripts/selftest_flow.py`.

## Reference audio: music and sound effects

Every reference video's soundtrack is extracted and classified when it is ingested (`scripts/extract_audio.py`): tempo, key and mode, energy, mood tags, build and drop, plus the sound effects found on top of the music (role, timing, whether it lands on a cut or a motion burst). Browse with `python scripts/music_kit.py refs` and `python scripts/sfx_kit.py refs`; find licensed look-alikes with `python scripts/music_kit.py match <ref-id>`. These files come from other people's videos: they stay local (git-ignored) as reference material. Test the extractor against a synthetic track with known effects: `python scripts/selftest_audio.py`. A source-separation model (`pip install demucs`) would improve results on videos with a voice.

## Reliability and the component kit

- `make doctor` (`scripts/doctor.py`) checks the machine (Python, ffmpeg, Node, HyperFrames, network) and the integrity of the libraries. `make test` runs every self-test.
- `scripts/frame_qa.py` samples a composition 25 times a second and reports text cut off by the frame, colliding text, text under the Reels interface, text on screen too briefly, and sound cues with no matching picture. `render_variants.py` refuses to render while it reports errors.
- `scripts/vendor_assets.py` copies a project's web fonts and GSAP into the project so it renders offline.
- A video is a `storyboard.json` of components (`scripts/hfkit/`, reference in `.claude/skills/video/references/components.md`): `python scripts/kit_build.py projects/<slug>`. Then `python scripts/animatic.py projects/<slug>` produces a page the client approves before any audio or rendering. `projects/veyrox-kit` is a complete example.
- `scripts/visual_regression.py` compares a build against another project or against stored golden frames (`tests/golden/`), so a refactor cannot silently change the look.
- Styles as treatments and mixing: every style has `styles/<id>/treatment.json` (palette, type, motion, shape, depth, layout, transitions, texture), so any component can be drawn in any style and styles can be mixed axis by axis: `python scripts/mix.py suggest projects/<slug> --preview` proposes Faithful, Blend and Bold options for a brief (with contact sheets), `mix.py compose|apply|check` finish the job, `scripts/mix_preview.py` shows a mix on a sample video. A single beat can come from another style (`"style"` on the beat). See `.claude/skills/video/references/mixing-styles.md`.
- Treatment-native components (`statement`, `list_reveal`, `stat_reveal`, `ui_card`, `compare_split`, `quote_card`) and media components (`media_window`, `cutout_parallax`, plus `scripts/cutout.py` for cut-outs from plain-background photos) take their whole look from the treatment.
- `selftest_treatments.py` builds the sample video under every style, `selftest_variety.py` checks that six different briefs give six different videos, `selftest_media.py` covers the media components and the HyperFrames lint. `projects/kiln-clay-drop` is a fictional client taken through the whole `/video` flow as a simulation.
- Step 3 (seven ideas from the second review of Barty-Bart/motion-graphics): `brand_from_url.py` (palette, wording, logo and font check from the client's site, filling only empty brief answers), `compare_page.py` (before/after page, written with every output folder), five explainer components plus `hero_journey` (a one-take video through workflow stations), footage mode (`/broll`: `broll_inspect.py`, `broll.py`, transparent MOV panels over the client's footage timed to the transcript, a plan gate, `TIMING.md`), an opt-in SAM 2 cut-out (`cutout_sam.py`, untested here because it needs PyTorch), a loop check, a 60 fps option, a curved cursor and a centred blur shutter.
- Motion vocabulary (ideas from reading Barty-Bart/motion-graphics, rewritten for HyperFrames, see `NOTICE.md`): spring easings (`spring`, `spring-soft`, `spring-snappy`), a `push` camera, a viewfinder HUD, carried-shape transitions, Lucide icons, the `typing_ui` component (typed prompt, cursor click, ticking steps, result, camera moves) and `signature_visual` (cubes, particles or blob drawn on a canvas), and `scripts/motion_blur.py` (sub-frame blend, about 4x render time, audio untouched). `selftest_motion.py` covers all of it.
- Sound measurement and delivery: `studio/analyze_track.py` (drop snapped to its own onset, sub-millisecond beat period, a kick check of the grid against the sub-120 Hz kicks), `mixdown.py` (limits against the peak AFTER a simulated AAC encode and reads `render_calibration.json`), `verify_render.py` (mono downmix, real encoded peak, calibration), `sound_report.py` (licence verdict for the stated use, grid and cut-to-beat errors, loudness, five timestamps with proof pictures, `CREDITS.txt`), `sfx_audition.py` (play, swap, "let the model decide", never-use; `sfx_plan.py --swaps`, `sfx/rejected.json`), `licences.py` and `music/licences.json` (the Mixkit licence text as read from the live page on a stated date). `selftest_sound.py` covers it with planted ground truth.
- Finished videos: `output/<slug>/` is one folder per project (the final video, motion-blur and variant versions, poster, `delivery.json` with loudness and peak measured on each file, a README, and copies of the script, style choice, treatment, animatic, `SOUND.md`, `CREDITS.txt`, delivery note; earlier versions in `previous/`). `scripts/publish_output.py` fills it automatically after every render, blur render and sound report; a new project gets its folder when it is created. Videos stay out of git; the text files are committed. See `output/README.md`; `selftest_output.py` covers it.

