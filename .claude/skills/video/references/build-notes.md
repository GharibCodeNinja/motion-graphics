# Building the composition in HyperFrames

**Default path: the component kit.** A video is `projects/<slug>/storyboard.json` (beat grid, variables, ordered components with parameters). `python scripts/kit_build.py projects/<slug>` writes `index.html` and `timeline.json`, vendors fonts and GSAP into the project, and runs the frame QA. Components live in `scripts/hfkit/components/`; the generated reference is `references/components.md`; `projects/veyrox-kit/storyboard.json` is a complete example (15 beats, 27 s, Arabic, five library styles).

## Extending the kit (when no component shows the idea)
1. Add `scripts/hfkit/components/<name>.py` with `@component("<name>")` and `fn(v, uid, at, end, bg, *, params...)`. Build the HTML with `v.scene(uid, at, end, bg, html)`, styles with `v.css(key, scoped(uid, css))`, animation with `v.js(code)`, text with `v.wd(...)` (it fits real browser widths), and sound with `v.ev(t, kind, intensity, label=..., sound=..., note=...)`.
2. Prefix every id with `uid` so the component can be used twice; scope CSS to the scene (`scoped(uid, css)`); animate Arabic per word only; keep readable text out of the top 12 % and bottom 22 % (Reels zones) and at least 28 px.
3. Register it in `components/__init__.py`, add an example to `EXAMPLES` in `scripts/selftest_kit.py`, run `python scripts/selftest_kit.py` and `python scripts/kit_build.py --docs`, and add the style card's "HyperFrames implementation notes".
4. A change to a component that alters an existing video must update that video's golden frames on purpose: `python scripts/visual_regression.py <project> --golden tests/golden/<name> --update` after looking at the diff.
5. Known limit: components are written for 9:16 (1080x1920). Other formats need layout variants (roadmap).

The rest of this file describes the hand-written path (still valid for one-off pieces).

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

## Pacing and comprehension (learned from client feedback)
- Process demos (message to CRM, setup flows, before/after) need about 1.5 s per step and ONE caption per step, with progress dots (the Veyrox reveal went from 3.5 s to 8 s after the client said they could barely follow it). Fade the previous step to about 45 percent opacity so the eye goes to the new one.
- Show the cause before the effect: the input (customer message) must be on screen for at least a beat before the result (AI reply), and a typing indicator makes the wait readable.
- Hold the final state of a demo for 1.5 s with its summary line; the hook and the demo are what the client judges first.
- `check` warns `line_unread` when text is on screen under 0.5 s plus 0.3 s a word; fix it by retiming, not by ignoring it.
- Generators should derive every scene boundary and every sound event from the same variables (`d(k)`, `S[scene][1]`), never from copied numbers. Offsets are in seconds relative to a scene start, not in beats, unless the code says so; a doubled offset once pushed a phrase onto the next scene.
- When a section is lengthened, shift everything after it with one variable (`SH`) so the end card, CTA and audio duration follow; keep `audio.json` duration in sync (the generator can write it).

## Arabic and other right-to-left scripts
- Set `lang="ar" dir="rtl"` on the root and use a font that really supports Arabic (Alexandria for a wide rounded display look, Cairo or Tajawal as alternatives). Declare it with a Google Fonts link so `check` can resolve it; a font named only in CSS fails the `font_family_without_font_face` rule.
- Animate Arabic per WORD, never per letter, per character or with letter-spacing: the letters join and splitting them breaks the word. Typing effects use a clip-path reveal of the whole word.
- Fit every word to the frame with a REAL measurement, not an estimate: `projects/veyrox-ai-ar/measure_text.mjs` measures text width in headless Chrome (and fails loudly if the font did not load; an earlier version measured a fallback font and every word overflowed). Copy the `width100()` and `fit()` helpers from that project's `build.py`, keep text at most about 920 px wide on a 1080 canvas and leave room for the slam's overshoot scale.
- Mixed text such as "الـ AI" or "+ CRM": Latin runs keep their own direction; put standalone Latin chips in their own element with `direction:ltr`.
- Mirror echo under a word (a reference's signature) is a flipped, masked copy marked `data-layout-ignore`, so the overlap check ignores it.
- Have a native speaker read all on-screen Arabic and name the dialect in the brief (Egyptian, Gulf, Levantine, or simple Modern Standard).
- Columns and flows run right to left: a lead moving "forward" in a pipeline moves LEFT.

## Style-break beats (borrowing a different library style for one beat)
- A beat can use a completely different style from the rest when the client asks for it or the story needs a break (a "solution" beat in paper and brush after dark UI beats; a benefit beat in a flat yellow infographic). Read the donor card's Transitions, Typography, Graphics and Color sections, pick its palette and its signature moves, and give the beat its own scene with its own background colour set by the BG list.
- Return to the main look with a deliberate transition (an ink circle that grows to cover the page, a hard flip) so the break feels designed.
- Donor styles built for Latin letters use per-letter effects; translate them to per-word moves for Arabic (see the Arabic section). Choose an Arabic face that matches the donor's mood: Rakkas for hand-brushed, Amiri or Noto Naskh for editorial serif, Alexandria for geometric.
- Relevance first: an icon or picture must show the idea in the words (scale = shops multiplying and coins piling up; "without hassle" = a stressed figure relaxing). If it could sit under any heading, it is decoration; redraw it.
- Illustration in code: figures and props can be drawn as SVG and animated as a pure function of scene time (`render5(tt)` in the Veyrox project), which stays exact under seeks and lets jitter run at a low frame rate. No image assets are needed for flat or silhouette styles; say so to the client, and offer image prompts only if they prefer photographic or 3D art.
- Rows of repeated shapes (coins, shops) read faster when they build in a rising rhythm of 0.03 to 0.15 s between items, with a sound note climbing the scale per column.
