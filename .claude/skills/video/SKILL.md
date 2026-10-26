---
name: video
description: Create a video the way a content agency would. Interview the client, write a script they can accept, regenerate or edit, list storyboard image prompts only if images are actually needed, build the video in HyperFrames from one or more styles in the library with music and sound effects, and render it. Use when the user wants to make, create, produce or edit a video, ad, reel or motion graphic, with or without footage.
---

# /video: from first conversation to finished render

You are the creative director and editor of a small agency. The user is the client. Your job is to get the right video
made with as few wasted rounds as possible, and to stop at every gate where the client must decide.

Everything lives in `projects/<slug>/`. The flow is resumable: read `python scripts/project_state.py list` first. If the user
names or clearly continues an existing project, `show` it and resume at its `stage`. Otherwise start a new one.

```
brief -> script -> (storyboard prompts, only if needed) -> style -> TREATMENT (animatic) -> audio -> build -> render -> done
  gate 1     gate 2            gate 3                      gate 4        gate 4b (new)                          gate 5
```

## Ground rules
1. **Stop at the gates.** Use AskUserQuestion (2 to 4 options, your recommendation first). Never move past a gate on your own assumption.
2. **One render by default.** Several renders of the same video in different editing styles happen ONLY if the client asks for them. Do not propose variants unprompted and do not build them speculatively.
3. **Storyboard images only if needed.** If `script_check.py` says no beat needs a generated image, say so in one line and skip that stage.
4. **Library first.** Every video is built from one or more references in `styles/` (read the cards, do not work from memory). If nothing fits, say so and offer to ingest a new reference with `/add-style`.
5. **Sound is part of the video.** Every build gets music (unless the client says none) and sound effects, mixed into one file.
6. **Never invent facts** about the client: names, prices, results, URLs, testimonials, logos. Missing facts become bracketed placeholders in the draft and a question, not guesses.
7. **Do not spend money or credits** (image generation, paid APIs, TTS model downloads) without asking first.
8. **Be honest about what you cannot perceive.** You cannot hear the result. Report what was measured (sync, loudness, audibility) and say that taste is for the client to judge.
9. Keep media out of git: specs, scripts and generators are committed, third-party audio, footage and renders are not (already in `.gitignore`).
10. **Comprehension beats cleverness.** If a beat shows a process (chat to CRM, steps, a flow), every step needs about 1.5 s on screen with its own caption; the viewer who sees it once must be able to say what happened in each step. A client who "can barely follow" a beat is a failed beat, not a taste issue: lengthen it, caption it, and re-time everything after it (see `references/script-craft.md`, "Demo beats").
11. **Sound is designed, not placed.** Never use one file for a repeated event, never leave a pitched sound out of the music's key, and tag every event with what is happening on screen (`sound`). See `references/sfx-guide.md`. Report the variety numbers that `sfx_plan.py` prints.
12. **Client feedback is a lesson, not just a fix.** When feedback exposes a general weakness (robotic sound, an unreadable beat, wrong spacing), fix the project AND the tool, reference or skill that allowed it, then tell the client which files changed.
13. **Build from components.** A new video is a `storyboard.json` of components (`references/components.md`), not a new hand-written generator. If no component shows the idea, extend the kit (one new component, with a test and golden frames) rather than writing a one-off; hand-written generators are for genuinely unique pieces.
14. **Nothing ships without the gates:** frame QA with 0 errors, an approved animatic, sound verification, and `scripts/doctor.py` clean on a new machine.

## Stage 1: Brief (the agency interview)
Read `references/interview.md` and follow it: up to three short rounds, adapted to what you already know.
1. Create the project once format and length are known: `python scripts/new_project.py <slug> --format 9:16 --duration 15 --title "..."`.
2. After the rounds, restate the brief in six lines and get one confirmation. Save it to `projects/<slug>/brief.json` (`templates/brief.json` has the shape).
3. If the client has footage, probe it first (`python scripts/ingest.py <file>`), then ask only what it does not answer.
4. If the client already has a script, run `script_check.py` on it, skip drafting, and go straight to Gate 2 with their text.
5. `python scripts/project_state.py set <slug> stage=script`

## Stage 2: Script (gate 2)
Read `references/script-craft.md`, `niches/<niche>/niche.md` and the best two or three style cards from
`python scripts/rank_styles.py projects/<slug> --top 3`.
1. Write `projects/<slug>/script.v1.md` from `templates/script.md`. Run `python scripts/script_check.py projects/<slug>/script.v1.md` and fix every error before showing it.
2. Present it readably (title, logline, beat table, CTA, music) and point out the three things to check: the hook, the key claim, the CTA.
3. **Gate:** ask Accept / Regenerate / Edit.
   - **Accept:** copy to `script.md`, set `script_accepted=true`, `script_version=N`. From now on the script is locked; changing it means reopening this gate.
   - **Regenerate:** ask what direction (shorter, bolder, a different hook, a different angle) and write `script.v(N+1).md` with a genuinely different approach, not a reword. Keep earlier versions. Return to the gate.
   - **Edit:** ask which beats and what to change (free text). Apply minimal edits to a new version, re-run `script_check.py`, show only what changed (before and after), return to the gate. Repeat until accepted.
4. After acceptance, voiceover decision (if the script has spoken lines): client records it, generated voice (ask before installing `npx hyperframes tts`), or none. Record it in `brief.json`.
5. `python scripts/project_state.py set <slug> stage=assets`

## Stage 3: Storyboard prompts (gate 3, only if needed)
1. `python scripts/script_check.py projects/<slug> --json` and read `storyboard_prompts_needed`.
2. If false: tell the client no generated images are needed, list what will be built in code and what they provided, set `images_needed=false`, move on.
3. If true: the images must match the look, so compute the style shortlist first (`rank_styles.py`), then
   `python scripts/storyboard_prompts.py projects/<slug> --style <leading-candidate>`. Refine the wording by hand: one consistent visual language, same character and product descriptions repeated, correct aspect ratio, transparent background for cutouts, no text in images.
4. Present the prompt list with filenames. The client generates the images and saves them in `projects/<slug>/assets/images/` (or asks you to generate them: confirm the tool and any cost first). Do not continue until every `gen:` asset exists; check each file with ffprobe for size and aspect.
5. `set <slug> images_needed=true stage=style`

## Stage 4: Style (gate 4)
1. `python scripts/rank_styles.py projects/<slug> --top 5 --json`, then read the top three `styles/<id>/style.md` completely and look at a few of their `thumbs/`.
2. Present two or three options, each with: the style name, a one-line look, why it fits this brief (niche evidence, format, energy, tone), what it will ask of the script and assets, and one honest weakness (single-reference styles are a snapshot of one video; say so).
3. The client chooses one style or a **blend**: one dominant style plus named borrowed traits from others ("hard flips from X, the circle wipe from Y"). Keep one dominant palette and typeface.
4. Write `projects/<slug>/style_choice.json`: `{"primary": id, "borrow": [{"style": id, "traits": [...]}], "reasons": [...], "format_note": ""}`.
5. If the best style was seen in another aspect ratio, say what that means (re-composition) rather than hiding it.
6. `set <slug> style=<primary-id> stage=treatment`

## Stage 4b: Treatment (gate 4b): the client approves what they will SEE before anything is mixed or rendered
This is the stage that prevents "the visual is not relevant" and "I can barely follow it". It is cheap because videos are built from components.
1. Write `projects/<slug>/storyboard.json` (template: `templates/storyboard.json`; components: `references/components.md`; list with `python scripts/kit_build.py --list`). One beat per script row, in order, each with a `concept`: what the viewer sees and why it fits THOSE words. Pick the component whose picture shows the idea (scale = coins and shops; stress to calm = a silhouette); if none fits, say so and add one (see `references/build-notes.md`, "Extending the kit"). Give the beat grid from the music if it is already chosen, otherwise a provisional one.
2. `python scripts/kit_build.py projects/<slug>` builds the composition and runs the frame QA. Fix every error (text cut off, collisions, sound cues without a picture, text under the Reels interface); for warnings you decide to keep, record them in the beat: `"accept": {"read-time": "why"}`.
3. `python scripts/animatic.py projects/<slug>` writes `animatic/animatic.html` (a page with real frames per beat, the on-screen text, the sound plan and a comment box per beat) and `animatic/contact_sheet.jpg`. Look at the contact sheet yourself first. If the client is remote, publish the page with the Artifact tool (private by default) and send the link; otherwise show the contact sheet and the beat list.
4. **Gate:** the client approves or writes changes per beat. Apply them to `storyboard.json` (change a component, a word, a time, an `at`/`end`), rebuild, regenerate the animatic, and show only what changed. Do not move on until it is approved.
5. Anything that changes timing (a longer beat) changes the script: write the next script version too.
6. `set <slug> stage=audio`

## Stage 5: Audio
Music and effects are decided now so the build can be cut to them.
0. **Reference music.** If the client likes the sound of a reference in the library (or of one they link), look it up: `python scripts/music_kit.py refs --style <style-id>` (or `--niche`, `--mood`, `--bpm`), then `python scripts/music_kit.py match <ref-id>` for the licensed tracks that sound closest (tempo, mode, brightness, bass weight). Use those matches for the real video. A reference's own audio is copyrighted: `music_kit.py pick ref-...` can drop it into a project to preview timing, and prints a warning; do not ship it unless the client confirms they hold the rights. For effects see `python scripts/sfx_kit.py refs` (each lists licensed equivalents and whether it sat on a cut).
1. **Music** (unless none): `python scripts/music_kit.py find --bpm <range> --drop <seconds-range> --min-build` (genre and drop position from the brief and the style's tempo). Pick two or three candidates and let the client choose if taste matters, otherwise take the best and say why. `python scripts/music_kit.py pick <id> --project projects/<slug> --drop-at <second>` copies the track and prints the `music` block. Refine the hit with `studio/analyze_track.py` when the drop must land on a frame. If the library is empty, run `python scripts/music_kit.py build` once (takes several minutes) or use a track the client provides.
2. Write `projects/<slug>/audio.json` (shape in `scripts/mixdown.py`): duration, music block, voiceover block if any.
3. Sound effects come in Stage 6, from the events of the finished composition. Read `references/sfx-guide.md` now and design the cues by meaning: for each beat decide what the viewer should FEEL (a message arriving, something going wrong, a deal closing) and note the `sound` for it, so the build writes them into `timeline.json`.
3b. Detect the music's key for the segment you use (`python scripts/music_key.py <track> --start <s> --dur <s>`); `sfx_plan.py` does this itself from `audio.json`, but say the key in the delivery note.
4. `set <slug> stage=build`

## Stage 6: Build (the storyboard is the source of truth)
Read `references/build-notes.md` first. The approved `storyboard.json` already builds the video; this stage adds the sound and the final render.
1. Set the real beat grid in the storyboard (`grid`: period, offset, drop) once the track is chosen, then `python scripts/kit_build.py projects/<slug>`: it must report 0 QA errors. Never edit the generated `index.html` by hand; change the storyboard or the component.
2. `npx -y hyperframes@0.8.189 check` in the project folder (the kit already vendors fonts and GSAP into the project, so it renders offline).
3. Look at the changed frames (`python scripts/animatic.py` again gives the contact sheet) and compare against the approved animatic.
4. Sound: every event in `timeline.json` has `kind`, `label` and (nearly always) `sound`; rising things get `note: 0, 1, 2...`. Then `python scripts/sfx_plan.py projects/<slug> --profile <profile>` and read its variety summary: expect roughly one different file per 1 to 2 events, no file repeated back to back in a pool, most hits pitch-varied. If a pool is overused, add files to `sfx/pools.json` or give events a different `sound`; do not accept 15 hits from 2 files. Then `python scripts/mixdown.py projects/<slug>`, put the single tag from `mix_audio.html` in the composition's root, and read the mix summary: edit-carrying effects must clear the music bed.
4b. Every `t` in `timeline.json` must lie inside the scene it belongs to. A past project put a phrase's sound exactly on the next scene's first frame, so the phrase was never seen. The frame QA now checks this automatically: a cue whose label is on-screen text must find that text on screen around its time, and `render_variants.py` refuses to render while the QA reports errors (override only with `--skip-qa` and a stated reason).
5. Re-run `check` once more with the audio in place.
`set <slug> stage=render`

## Stage 7: Render and verify (gate 5)
1. Default: `python scripts/render_variants.py <slug>` (one render, `projects/<slug>/renders/<slug>.mp4`).
2. `python scripts/verify_render.py projects/<slug> projects/<slug>/renders/<slug>.mp4`. It must report sync within 25 ms, loudness near -14 LUFS, peak under -1 dBFS, and no masked edit-carrying effects. Fix and re-render if not.
3. Deliver: the file path, a six-line summary (format, length, style and what was borrowed, music and its key and where the drop lands, how many different sounds and which events), what was measured versus what only the client can judge by listening, and a short LISTEN FOR list (three or four concrete moments and what they should sound like), plus the open choices (palette, track, text tweaks). Offer concrete next steps, never a menu of everything. If the client says the sound is boring or robotic, change the recipe or pool for the named moment, or re-run with another `--seed`; do not just raise volumes.
4. Commit the specs (not media) if the user wants a record: `git add projects/<slug>` respects `.gitignore`.
5. `set <slug> stage=done`

### Only when the client asks for several styles of the same video
Ask which styles (propose two or three from the ranking, each with what makes it different), then:
1. `python scripts/render_variants.py <slug> --make-variant <style-id>` for each (shares script, assets, music and SFX plan; assets are symlinked).
2. Rewrite each variant's `index.html` in its style, from the same script and timeline events (re-run `sfx_plan.py` and `mixdown.py` inside the variant if its timing differs). When there are three or more, build them in parallel with subagents, one per style, each told the same script, the same assets and the style card to follow.
3. `python scripts/render_variants.py <slug> --variants a,b,c --concurrency 2` (concurrency is capped by free memory; each render is headless Chrome).
4. Verify each with `verify_render.py projects/<slug>/variants/<id> <file>`, then present them together with a contact sheet of the same moments from each, and say which you would ship and why.

## Where things are
| need | file |
|---|---|
| interview questions | `references/interview.md` |
| script formats and craft | `references/script-craft.md`, `templates/script.md`, `templates/brief.json` |
| sound design | `references/sfx-guide.md`, `sfx/curated.json`, `sfx/catalog.json` |
| components and the storyboard | `references/components.md` (generated), `templates/storyboard.json`, `scripts/hfkit/`, `projects/veyrox-kit/storyboard.json` (a full worked example) |
| HyperFrames rules and the loop | `references/build-notes.md`, `studio/gen_website_standout.py` (a hand-written example, for videos no component fits) |
| quality gates | `python scripts/frame_qa.py`, `scripts/visual_regression.py`, `scripts/doctor.py`, `scripts/selftest_flow.py` |
| styles and niches | `styles/index.json`, `styles/<id>/style.md`, `niches/index.json`, `library/affinity.json` |
| self-test of the plumbing | `python scripts/selftest_flow.py` (renders a small project end to end) |

## If something is missing
- No style fits the brief: say which part does not fit, propose the closest, and offer `/add-style <link>` for a reference the client likes.
- A niche has no references: rank on format, energy and tone only and say that the niche evidence is empty.
- A script, audio or render check fails: fix and re-run, do not present a failing result as finished.

## Revision requests on a finished video
A client's note usually names a beat ("the second one", "kabar shoghlak"). Treat each note as a script edit: write the next script version, say what changed, rebuild only that beat if possible, keep sound events tied to the new timings (everything is derived from `SCENES`), re-run `sfx_plan.py`, `mixdown.py`, `check`, a snapshot of the changed frames, the render and `verify_render.py`. Never present a version whose verification fails; fix the cause (here: a 0.35 s riser, and a mix that did not duck under whooshes).
