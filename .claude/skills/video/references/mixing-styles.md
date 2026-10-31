# Choosing and mixing styles

A style card describes one reference video. A **treatment** (`styles/<id>/treatment.json`) is that look as data, so any component can be drawn in it.
Mixing means taking some axes from one style and some from another. This is how two videos built from the same components end up looking and
moving differently, and how a brief that fits no single reference still gets a coherent look.

## The eight axes
| axis | what it decides | values |
|---|---|---|
| `palette` | the six colours | bg_dark, bg_light, ink, accent, accent2, white (a client's brand colours replace these through `colors` in the storyboard) |
| `type` | the typeface and how it is set | family (geo-sans, neo-grotesk, condensed, serif, serif-heavy, rounded, italic-heavy, script, mono), weight, case, tracking, scale, echo |
| `motion` | how things arrive and move | enter (slam, rise, blur, slide, mask, pop, scatter, stepped), exit, ease (snappy, smooth, elastic, bounce, stepped, linear, **spring, spring-soft, spring-snappy**), speed, hit, stagger, camera (static, drift, kick, **push**: a slow push-in on every scene and a real push onto the key line of a statement), energy 1 to 10 |
| `shape` | corners, outlines, decoration | language (sharp, round, pill, organic), radius, stroke, motif (none, underline, bar, bracket, circle, dots, brush) |
| `depth` | what surfaces are made of | flat, float (soft shadows), glass, paper, grain, neon |
| `layout` | where the text sits | center, left (reading-start edge), stack (poster, fills the width), diagonal, top, bottom (open space for footage or a figure) |
| `transitions` | how scenes change | cut, flash, wipe, slide, iris, tear, **carry** (a dot appears on the last scene's key element and grows into the next scene) **zoom** (the camera dives into the last key element until it swallows the frame, then the next scene flies in from small) (blur and morph fall back to flash and wipe) |
| `texture` | grain, vignette, HUD | grain and vignette 0 to 1; `hud` = none or **viewfinder** (corner brackets, SCENE nn / total, a label, REC and a running timecode) |

## The workflow (Stage 4)
1. `python scripts/mix.py suggest projects/<slug> --preview` ranks the library for the brief (niche evidence, format, energy, tone) and proposes three options:
   **Faithful** (the best-fitting style as it is), **Blend** (the same lead with one or two axes from other well-fitting styles) and **Bold** (the combination that differs most from Faithful while still fitting).
   `--preview` builds the same placeholder sample video under each option and writes a contact sheet (`projects/_mix_preview/<name>/contact_sheet.jpg`). Look at all three yourself before showing them.
2. Present the options to the client with the contact sheets: what each one feels like, which styles it comes from, and one honest weakness. The client may adjust ("Bold, but keep the calmer motion of option 1"): `python scripts/mix.py compose <primary> --borrow motion=<style> ...` shows the coherence notes, `mix_preview.py` shows the picture.
3. `python scripts/mix.py apply projects/<slug> <primary> --borrow axis=style ...` writes the choice into `storyboard.json`. Then write `style_choice.json` with the primary, the borrowed axes, and why (the provenance is also saved in `treatment.json` after a build).
4. **One beat from another style** when the story calls for a break (a quote, a reveal, a CTA): `"style": "<style-id>"` on the beat, or `"treatment": {"borrow": {"motion": "<style-id>"}}` to change one axis for that beat only. `python scripts/mix.py apply ... --beat cmp=grunge-paper-kinetic-type` does the same from the command line.
   `suggest` already steers away from looks that share 6 or more of the 9 fingerprint features with a video made before (every `projects/*/treatment.json`; folders starting with `_` are test fixtures and are skipped), and says which style it skipped and why. It cannot know the story structure yet, so run the check below after the first build.
5. After the first build: `python scripts/mix.py check projects/<slug>` compares the video with every earlier one. At 0.55 or more, change something that is not colour or font; at 0.70 or more, do not continue.

## How to choose well
- **Lead with one style, borrow at most two axes.** Three leads read as a template pack. The primary supplies type and palette; borrow motion, depth or layout.
- **Match energy, not only taste.** A calm brief with slam entrances feels loud. `suggest` keeps the mix's motion inside the brief's energy (a gap of 2 or less).
- **Read the card, not only the treatment.** The treatment is a summary; the card's Typography, Motion language, Graphics and Transitions sections say why it works. If a reference's idea is more than an axis (the paper tearing, the circle wipe, the ring text), it is a component or a beat, not a treatment: see "Extending the kit" in `build-notes.md`.
- **Single-reference styles are snapshots.** Their treatment is one video's choices; say so when presenting.
- **Coherence notes are advice.** `mix.py compose` lists combinations that tend to clash (glass on a light ground, stop-motion stepping with a smooth drift, soft shadows on sharp corners). Overrule them only after looking at the preview.
- **Brand colours win.** `mix.py suggest --preview` and `mix.py apply` read `brand.colors` from `brief.json` and map them onto the palette roles (darkest = dark and ink, lightest = light and white, the most saturated of the rest = accent and accent2); the previews are drawn in the client's colours and the storyboard gets `colors`. They also hold for a beat that comes from another style. Check the mapping and edit `colors` in the storyboard if a role is wrong; the treatment still decides everything else.

## Teaching the library
- A new style card (`/add-style`) also gets `styles/<id>/treatment.json`, written by hand from the card's sections with `"edited": true` so the seed script never overwrites it. `scripts/seed_treatments.py` shows the pattern and the evidence used for each axis.
- A refinement you make while building (a better ease, a corner radius that looked right) goes back into that treatment file, with `"edited": true`.
- `python scripts/doctor.py` checks that every style has a valid treatment and that no two styles share more than six of the nine fingerprint features.

## Mixing means a style per beat, and a reference means its traits
- **One lead style does not carry a whole video.** Choose the style for each beat from what that beat says: a hook in the style whose signature is the loudest (rings, kinetic type), a turn in a hard-flip style, a demo in a glass or card UI style, a call to action in a clean UI style. Set `"style"` on the beats. `direction_audit.py` asks for 2 style sources in an 8 to 12 s video and 3 beyond that.
- **Do not force one palette on all of them.** A storyboard `colors` block overrides every style's palette (`palette-flattened`); use it only for client brand colours. Cool-toned styles (neon, glass, clean grey) sit together well on their own palettes.
- **Read the traits, not only the axes.** The treatment axes (type, motion, shape, depth, layout, transitions, texture) are a summary; the card's "Top traits to copy" are what makes the reference recognisable. Before you say a video borrows from a style, tick each trait on screen. For `neon-text-ring-loop` the traits are rings of words the camera flies through, everything scaling together on the beat, alternating rotation: not a circle drawn round a word.
- **Camera is a trait.** If the card's summary or motion language says zoom, push, pan, fly or orbit, the treatment's camera is not static and the beats need camera paths (`"camera"` on the beat, see build-notes.md). `reference-moves` flags a card that describes motion where the treatment says static.
