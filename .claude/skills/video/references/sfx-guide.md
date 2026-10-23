# Sound design

Sound is placed by events, not by hand. While authoring the composition, write every moment that deserves a sound
into `timeline.json` (the same list that drives the animation, so they cannot drift), then run
`sfx_plan.py` and `mixdown.py`.

## Event kinds
| kind | use it for | notes |
|---|---|---|
| `slam` | a word or object landing hard (scale-in with overshoot), a hard cut that carries meaning | the main punctuation of fast type; do not use on every beat |
| `cut` | a light hit on an ordinary hard cut | thin out with `--density 0.5` in fast sequences |
| `transition` | a wipe, whip, slide or blur between scenes | the loudest part lands on the moment the new scene is fully there |
| `riser` | the build before a drop or reveal | give `t` (start) and `t_end` (the moment it resolves) |
| `drop` | the moment the music or the visuals release | one per video, at most two; leave a beat of silence or a riser before it |
| `bass` | a weighty hit without a drop | headline numbers, logo reveal |
| `pop` | small elements appearing (icons, badges, list items) | quick succession is fine |
| `click` | UI actions: cursor press, toggle, tab switch | keep quiet |
| `type` | text typing in | give `t` and `t_end` |
| `glitch` | digital stutter, RGB split, error beats | only in glitchy or tech styles |
| `shutter` | a photo or screenshot snapping in | |
| `notify` | confirmations, checkmarks, a price appearing, a success | one note, not a melody |

Intensity 1 to 3 scales the volume a little; do not use 3 on more than two events per video.

## Profiles (`sfx_plan.py --profile`)
- `punchy` for energy 7 to 10 type-led and beat-synced styles: bright, short tails.
- `clean` for product, UI and explainer styles (energy 4 to 6).
- `cinematic` for brand films and trailers: long tails, heavier lows.
- `glitchy` for tech, neon and glitch styles.
- `soft` for calm, premium or reflective pieces (energy 1 to 4).
Rule of thumb: pick by the style card's `energy` and mood; override when the client's tone asks for it.

## Mixing rules that are already automated
- One finished file: `mixdown.py` places every effect on an exact sample, ducks the music under strong hits and voiceover, normalises to about -14 LUFS and limits the peak. Use the single `mix_audio.html` tag in the composition. Never include `sfx_audio.html` as well and never also add the music as its own tag.
- Layering: when two events land within 60 ms the heavier one leads and the other plays 6 dB lower.
- Audibility check: `mix_report.json` shows how much each effect adds over the music; edit-carrying effects (slam, drop, bass, transition, riser) must clear their minimum, soft ones are advisory (a click on a kick adds nothing, which is fine).

## Taste
- Fewer, better: sound every meaningful change, not every pixel. In a 15 s piece 12 to 20 events is plenty.
- Vary: the planner alternates between the two best files for a kind, so repeated slams do not sound pasted.
- Leave air: a drop works because of the 0.3 to 0.6 s before it. Do not place clicks inside that gap.
- A voiceover always wins: effects under speech are 6 dB lower automatically; do not put hits on stressed words.
- You cannot hear the result. Say so when delivering, and describe the sync that was measured (`verify_render.py` reports it).
