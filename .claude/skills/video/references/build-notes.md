# Building the composition in HyperFrames

**Default path: the component kit.** A video is `projects/<slug>/storyboard.json` (beat grid, variables, ordered components with parameters). `python scripts/kit_build.py projects/<slug>` writes `index.html` and `timeline.json`, vendors fonts and GSAP into the project, and runs the frame QA. Components live in `scripts/hfkit/components/`; the generated reference is `references/components.md`; `projects/veyrox-kit/storyboard.json` is a complete example (15 beats, 27 s, Arabic, five library styles).

## Extending the kit (when no component shows the idea)
1. Add `scripts/hfkit/components/<name>.py` with `@component("<name>")` and `fn(v, uid, at, end, bg, *, params...)`. Build the HTML with `v.scene(uid, at, end, bg, html)`, styles with `v.css(key, scoped(uid, css))`, animation with `v.js(code)`, text with `v.wd(...)` (it fits real browser widths), and sound with `v.ev(t, kind, intensity, label=..., sound=..., note=...)`.
2. Prefix every id with `uid` so the component can be used twice; scope CSS to the scene (`scoped(uid, css)`); animate Arabic per word only; keep readable text out of the top 12 % and bottom 22 % (Reels zones) and at least 28 px.
3. Register it in `components/__init__.py`, add an example to `EXAMPLES` in `scripts/selftest_kit.py`, run `python scripts/selftest_kit.py` and `python scripts/kit_build.py --docs`, and add the style card's "HyperFrames implementation notes".
4. A change to a component that alters an existing video must update that video's golden frames on purpose: `python scripts/visual_regression.py <project> --golden tests/golden/<name> --update` after looking at the diff.
5. **Write new components treatment-native** (see `components/native.py` and `components/media.py`): read `v.t` (the treatment), never hard-code a colour, font, easing or corner radius. Use `v.enter(sel, t)` / `v.leave` for entrances, `v.sp(seconds)` for durations (speed), `v.ease()`, `v.surface(bg)` for card surfaces (flat, float, glass, paper, neon), `v.safe()` for the text area, `v.fit` / `v.text_w` for real text widths, `v.depth_layers` and `v.drift` for the scene. Keep readable text out of the Reels zones, give every id the `uid` prefix, draw non-text decoration (quote marks, motifs) as SVG so the QA does not read it as text, and mark text that changes every frame (a counter) `data-qa-ignore`.
6. Formats: native and media components work in 9:16, 1:1 and 16:9 (the selftests build all three); the older fixed-look components (hook_stack, flip_phrase, ...) are 9:16 only.
7. Never set a CSS `transform` on an element that GSAP also animates (HyperFrames rejects it); set the start position with `tl.set` or `tl.fromTo`. Run `npx -y hyperframes@0.8.189 check` after a change: it is a separate gate from the frame QA.

## Motion vocabulary (treatment-native)
- **Springs:** `v.ease()` returns a JavaScript expression for a GSAP `ease:` value; a treatment can choose `spring`, `spring-soft` or `spring-snappy`, which are closed-form damped springs (`SPRING(w, z)` in the page prelude, pure functions of time, so seek-safe). `spring(t, w, z)` and `track(v0, [[time, value, w, z], ...])` (one spring per change of target) are in the prelude for cursors and cameras.
- **Camera:** the scene wrapper `#in_<uid>` is the camera. `v.camera(uid, at, [{"t":..., "scale":..., "focus":(x, y), "dur":...}])` brings the focus point to the centre of the frame at that scale; keep text that is readable during a move inside the frame at that scale (the frame QA reports text cut off). The treatment's idle camera (`drift`, `push`) comes from `v.drift`; a component that moves the camera itself passes `idle=False` to `_finish`.
- **Icons:** `v.icon(name, size, colour, stroke)` draws a vendored Lucide icon (ISC, `hfkit/icons/lucide.json`, pinned release; add names in `hfkit/icons/fetch_icons.py`).
- **HUD:** a treatment with `texture.hud = "viewfinder"` gets the frame from `_scene`; `kit_build` sets `v.scene_no`, `v.scene_total` and `v.scene_label`.
- **Carried transition:** components set `v.focus = (x, y)` to the key element; the `carry` transition grows a dot from there into the next scene.
- **Canvas visuals:** draw on a `<canvas>` from `onUpdate` of a tween over the scene (`signature_visual` is the model): every frame a pure function of time, randomness from a seeded generator, nothing carried between frames.
- **Zoom-through transition and the ring tunnel:** `zoom` (in a treatment's transitions) scales the ending scene about `v.focus` and flies the next one in from 0.42 with a small overshoot; each scene is wrapped in `#zm_<id>` for this (a component's own camera stays on `#in_<id>` inside it), and the frame QA is told that text may leave the frame during the dive. `statement` takes `rings="phrase"` (concentric SVG text rings turning in alternate directions while the layer zooms; `rings_zoom=[from, to]`): the neon-text-ring-loop look is a camera flying through these, not a circle drawn round a word. Use the `circle` motif on one beat at most; `motif_kind: "none"` turns it off. Before 2026-10-31 `zoom` silently fell back to a flash.
- **Free camera on a beat:** `"camera": [{"t": 0, "scale": 1.3, "focus": [330, 700], "rot": -4}, {"t": 0.7, "scale": 1.08, "focus": [640, 1010], "rot": 2}, ...]` on any beat (`Video.camera_path`): the scene travels through the keyframes, panning right and left, tilting up and down, rolling a little and zooming in and out, with sine eases so it never stops dead; `t` is seconds from the scene start, `focus` is the point brought to the centre at that scale. It works on a wrapper (`#cm_<id>`) outside the component's own camera, so `typing_ui`, `statement push` and the zoom-through all keep working. The frame QA still checks every word stays in view unless the beat sets `"camera": {"keys": [...], "bleed": true}`; keep words smaller than the frame (size 150 for statements) so a 1.2x push does not crop them. A still camera is a defect in a style whose reference moves: read the card's Motion language and give the beats a path. `tilted_card` takes `pace` (0.75 = a quarter faster) and `footer` (the address in big type under the card).
- **Contrast:** `v.surface(bg)` returns card colours that read on the scene it sits on (frosted white glass with dark text on a light scene, a dark chip for neon, and so on); `_pop(v, bg)` picks the accent that reads on the ground (3.2:1, 3.8:1 on grainy or paper treatments, because grain lightens the real background). Never put white text on a translucent card over a light scene. Content under a covering transition (wipe, slide, tear, iris, carry) fades out before the shape reaches it, so it is never measured under the shape.
- **Never set a CSS `transform` on an element that GSAP also tweens**, including a start state such as `transform:scaleX(0)`: use `tl.set` at time 0 or `tl.fromTo`. `selftest_motion.py` and `selftest_media.py` run `hyperframes check` for this reason: the frame QA cannot see it.

## Finishing: motion blur
`python scripts/motion_blur.py <slug>` renders the composition at 4 times the frame rate and averages the sub-frames inside a 180-degree shutter, then copies the audio untouched (no drift). It needs only the composition, so it works for every project. About 4x the render time. HyperFrames has a motion-blur mechanism of its own inside the renderer, but 0.8.189 documents no way to switch it on, so this blend is the supported route.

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

## Footage mode, transparent pages and the journey (step 3)
- `storyboard.json` accepts `"transparent": true` (the page has no background, no depth layers and no HUD; the beat sits on a plate of its own ground colour so it reads over any footage) and `"region": [x0, y0, x1, y1]` (the only part of the frame the beat may use; `v.safe()` returns it, and the frame QA reports text outside it as `outside-region`). `scripts/broll.py` uses both; `hyperframes render --format mov` gives ProRes 4444 with alpha.
- `hero_journey`: the path is computed in Python (`hfkit/journey_path.py`: constant gravity of 2600 px/s2, parabolic hops from station to station, squash on landing, a camera spring of w = 7.5 that looks a quarter of a second ahead) and baked at 60 samples a second; the page only reads the arrays. Test the numbers, not the look: the hero stays in the middle two thirds of the frame while followed, the camera's change of speed stays under 25 screen px per frame, contacts are in order. What it does NOT do: loop, slow-motion launch, or text overlays other than the stations' own labels. The pull-out is a map-like overview: on a tall course text in it is small by design.
- Seamless loop: `"loop": true` makes `kit_build.py` compare the last frame with the first (`scripts/loop_check.py`) and warn when they differ by more than the threshold.
- A stat or a figure on screen is the client's number, with its source; `chart_reveal` refuses non-numbers and negatives so nothing is made up.

## Style-break beats (borrowing a different library style for one beat)
- A beat can use a completely different style from the rest when the client asks for it or the story needs a break (a "solution" beat in paper and brush after dark UI beats; a benefit beat in a flat yellow infographic). Read the donor card's Transitions, Typography, Graphics and Color sections, pick its palette and its signature moves, and give the beat its own scene with its own background colour set by the BG list.
- Return to the main look with a deliberate transition (an ink circle that grows to cover the page, a hard flip) so the break feels designed.
- Donor styles built for Latin letters use per-letter effects; translate them to per-word moves for Arabic (see the Arabic section). Choose an Arabic face that matches the donor's mood: Rakkas for hand-brushed, Amiri or Noto Naskh for editorial serif, Alexandria for geometric.
- Relevance first: an icon or picture must show the idea in the words (scale = shops multiplying and coins piling up; "without hassle" = a stressed figure relaxing). If it could sit under any heading, it is decoration; redraw it.
- Illustration in code: figures and props can be drawn as SVG and animated as a pure function of scene time (`render5(tt)` in the Veyrox project), which stays exact under seeks and lets jitter run at a low frame rate. No image assets are needed for flat or silhouette styles; say so to the client, and offer image prompts only if they prefer photographic or 3D art.
- Rows of repeated shapes (coins, shops) read faster when they build in a rising rhythm of 0.03 to 0.15 s between items, with a sound note climbing the scale per column.
