# Building the composition in HyperFrames

Work inside `projects/<slug>/` (a HyperFrames project created by `new_project.py`). Read `CLAUDE.md` there once.
The CLI is pinned: `npx -y hyperframes@0.8.189 <command>`.

## Author through a generator
Write `projects/<slug>/build.py` that emits BOTH `index.html` and `timeline.json` from one list of beats and times.
Animation times and sound events then come from the same numbers. `studio/gen_website_standout.py` is the worked example
(beat grid, word slams, row stacks, ring zoom, cards with punch-ins, palette presets, track-derived timing).
Keep generators deterministic: no `Math.random()`, no `Date.now()`, no network at render time.

## Build from the style card, not from memory
Read the chosen card(s) completely: Overview, Structure (real timings), Transitions, Typography, Graphics and elements,
Color and look, Motion language, Required assets, Top traits to copy. Reproduce the traits, not the original footage or brand.
When blending references, name in `style_choice.json` which traits come from which card, and keep ONE dominant look
(palette, type, background) so the video does not read as a collage.

## Hard rules (each one was learned from a failed check)
- Every timed element: `data-start`, `data-duration`, `class="clip"` (except wrappers that contain a timed video).
- Never time both a wrapper and the `<video>` inside it: time the video, show and hide the wrapper with GSAP `set`.
- Any element tweened with several `fromTo` calls needs a baseline `tl.set(el, {...resting values}, 0)` first, or the last "from" leaks into earlier frames.
- Full-bleed layers need explicit `width` and `height` (`inset: 0` is not enough inside clips).
- Do not let two tweens on the same property overlap in time; keep pulses at least 0.14 s apart (`spaced()` in the worked example).
- Contrast: text must reach 3:1 against what is behind it at every sampled frame; set ink from the current background.
- Text on screen needs time to be read (about 0.5 s plus 0.3 s per word) unless the style is deliberately flash-cut; the final line holds at least 2 s.
- Frame 0 must show real content, not a blank background.
- Footage: crop with a positioned `<video>` inside an `overflow:hidden` card; vertical canvases from landscape sources need a deliberate crop box per source.
- Use the single mixed audio tag from `mix_audio.html`. Music with a drop needs the drop-aligned entry point from `music_kit.py pick` or `studio/analyze_track.py`; beat-driven builds can have a different pulse grid than the drop (measure both).

## Getting client web material
- Live site: `node studio/tools/record_site.mjs <url> <out.mp4> [width] [height]` records a directed scroll (frame by frame, constant speed) and dismisses promo popups. Edit the PATH list in the script to direct which sections show.
- Design tokens and screenshots: `npx hyperframes capture <url> -o capture-<name> --skip-vision`.
- Downloaded footage: `scripts/download.py` uses the system yt-dlp; vertical sources need the `[height<=1280][width<=1280]` cap (already set).

## The loop
1. `python build.py` 2. `npx -y hyperframes@0.8.189 check` (fix every error, read warnings) 3. `npx -y hyperframes@0.8.189 snapshot --at <key seconds>` and LOOK at the contact sheets: hook frame, each beat's middle, the drop, the end card 4. fix 5. sound (`sfx_plan.py`, `mixdown.py`) 6. render 7. `verify_render.py`.
A passing check does not show how it looks; the snapshots do.
