# Sound design

Sound is placed by events, not by hand. While authoring the composition, write every moment that deserves a sound
into `timeline.json` (the same list that drives the animation, so they cannot drift), then run `sfx_plan.py` and `mixdown.py`.

## What makes sound feel robotic (and what the tools do about it)
| cause | fix built into the tools |
|---|---|
| the same two files for every hit | sounds come from curated **pools** (`sfx/pools.json`), no file repeats within its last 3 draws, least-used file first |
| one sound per event, dry and flat | an event is a **recipe** of layers: a transient, a sub body, an air whoosh that starts 0.15 to 0.3 s BEFORE the hit, a sparkle tail |
| identical level and pitch on each hit | every layer gets random pitch (±3 semitones), level (±1.4 dB) and, for movement sounds, stereo position, from a seed |
| sound effects clashing with the music | pitched sounds are tuned into the music's key (`music_key.py`); `note: n` plays step n of the key's pentatonic scale, so repeated UI sounds become a melody |
| generic sounds for every beat | `sound` names what is happening on screen: `message_in`, `wrong`, `paper`, `clock`, `card_in`, `stage_move`, `won`, `send`, `snap_shut`, `logo`... each has its own recipe |
| everything sounding at full weight | hits scale with importance (hit_s, hit_m, hit_l): a hook builds light, light, medium, heavy |

## Event fields
`{"t": 8.5, "kind": "notify", "intensity": 2, "sound": "ai_reply", "label": "...", "note": 3, "t_end": 9.0}`
- `kind` decides ducking and audibility rules: slam, cut, transition, drop, riser, pop, click, type, glitch, shutter, notify, bass.
- `sound` (optional but strongly preferred) picks the recipe; see `RECIPES` in `scripts/sfx_plan.py`. Without it the kind and intensity pick a generic one.
- `note` (optional) is the scale step for tuned sounds (0 to 9). Use rising notes for things that build (checks, nodes, typing dots), a falling or flat one for something that fails.
- Give every event a `label`; the plan and reports are readable by them.

## Choosing what sounds where
- Match the sound to the **meaning**, not to the animation type: a message arriving = a soft pop with a hint of air; a forgotten customer = a dull wrong-answer buzz; files = paper; repetition = a ticking clock; a deal closed = a win chime with a coin.
- Build tension with weight: light hits first, one heavier, then the drop. Do not give every word the same slam.
- Silence is a sound: leave 0.3 to 0.6 s before a drop; do not fill every beat; 40 to 60 events in 25 s is plenty and a one-second pause now and then reads as designed.
- Transitions: put the whoosh's peak on the moment the new scene is fully there; the recipe handles the lead-in.
- A voiceover always wins: effects under speech are 6 dB lower; do not put hits on stressed words.

## Tools
1. `python scripts/music_kit.py ...` or the client's track, then `audio.json` (`music.file`, `start`, `gain_db: "auto"`, `duration_s`).
2. `python scripts/sfx_plan.py projects/<slug> --profile punchy --seed 7` places layers and prints variety statistics (different files, longest repeat, pitch-varied, panned). Change `--seed` for a different set of choices with the same design.
3. `python scripts/mixdown.py projects/<slug>` writes ONE `assets/audio/mix.wav` (effects on exact samples, music ducked under strong hits, whole events raised until their main layer clears the bed, two-pass loudness to -14 LUFS, limiter). Use the single tag in `mix_audio.html`.
4. `python scripts/verify_render.py` after rendering: sync, loudness, peak, masked edit-carrying effects.

Profiles: `punchy` energy 7 to 10, `clean` product and UI at 4 to 6, `cinematic` brand films, `glitchy` tech and neon, `soft` calm and premium.

## Library
`python scripts/sfx_kit.py build` (about 700 Mixkit effects, measured: attack, tail, brightness, noisiness, low and high energy, pitch) and `sfx/pools.json` (hand-curated). Foley (swords, punches, balls, animals, doors) is flagged and never used. Add or reorder pool entries freely; check candidates with `python scripts/sfx_kit.py list <role>`.

## What you cannot judge
You cannot hear the result. Report what was measured (sync, loudness, which effects clear the music, how many different files) and ask the client to listen, with a concrete list of what to listen for.

## Measuring, auditioning and delivering (all numbers, no "sounds good")
- **Beat grid:** `studio/analyze_track.py` reports the drop (snapped to the hit's own low-frequency onset), the period (sub-millisecond), the pulse strength and a kick check: the grid against the sub-120 Hz kick onsets, with a verdict (on-grid within 25 ms, shifted up to a quarter beat, off-beat, or no steady kick). Detector bias on clean synthetic kicks is about 2 ms; the drop that anchors the grid is found to within a few ms on a hard hit and worse on a soft swell.
- **Loudness:** `mixdown.py` normalises to -14 LUFS and limits, then encodes the mix to AAC at the renderer's 192 kbit/s, measures the true peak AFTER that encode (it adds about +1 dB on a limited mix) and lowers the limiter until it is under -1.5 dBFS. The renderer's own encoder can overshoot more than a plain ffmpeg encode on some transients (+1.1 dB on the first test video), so `verify_render.py` records the real gap in `render_calibration.json` and `mixdown.py` aims lower by it on the next run. `verify_render.py` measures the real video, in stereo and in mono (a phone speaker), and fails above -1.0 dBFS.
- **Audition:** `sfx_audition.py` writes a page to play every effect, swap it, hand it back to the model or mark it never-use; the choices come out as `swaps.json` for `sfx_plan.py --swaps`. Slots are `<event>.<layer>` and stay stable while the timeline's events do. `sfx/rejected.json` is taste memory shared by every project.
- **Delivery record:** `sound_report.py` writes `sound/SOUND.md` (licence verdict for the stated use, key, grid check, cut-to-beat errors when there is a steady pulse, loudness, every cue with its margin over the music, the five riskiest timestamps), `CREDITS.txt` and a proof picture per risky cue.
- **Licences:** `music/licences.json` holds the text of the Mixkit music and sound-effects licences as read from mixkit.co on a stated date (`scripts/licences.py refresh`). Music: allowed on social media, YouTube, online ads, podcasts, education; not allowed on TV or radio, in video games or on CDs and DVDs; no remixing, claiming or registering with a rights service. Sound effects: broader (including TV, games and films) but never redistributed on their own, as stock, in a tool or template, or with source files. The User Terms the licence page points to are not read by the tool.

