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
