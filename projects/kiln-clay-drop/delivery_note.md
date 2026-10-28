# Kiln & Clay: the autumn drop (SIMULATED CLIENT)

Kiln & Clay is a fictional ceramics studio invented to test the `/video` flow end to end. The brief, the copy and the "client" decisions were made up by the assistant playing both sides; the pictures are vector illustrations drawn by `tests/dummy_client/make_assets.py`. Nothing here is a real client's content. The date is a placeholder (`[date to confirm]`), as the flow requires for missing facts.

## What was delivered
`renders/kiln-clay-drop.mp4`: 9:16, 1080x1920, 22.0 s, 30 fps, with music and sound effects (version 3). Earlier version kept as `renders/kiln-clay-drop.v2.mp4`.
Structure: teaser / reveal (hook, two making scenes, the reveal, the three glazes, the number, the date).
Look: grunge-paper-kinetic-type as the lead, with the calmer blur-and-drift motion of dark-glow-glass-ui-voiceover-promo, in the client's brand colours; the shelf beat comes from product-cutout-circle-wipe-ad (circle frame, iris reveal) as the one pattern-breaking beat.
Music: Mixkit "Finding Myself" (id 993, ambient, 92 BPM, C major), entering at 18.646 s so its soft peak (file time 25.446 s) lands on the reveal at 6.8 s.

## Measured (what can be stated without hearing it)
- Frame QA: 0 errors, 0 warnings. `hyperframes check`: passed (0 errors; 9 of 9 text checks meet WCAG AA contrast; structural warnings about scene grouping are normal for kit builds).
- Render verification: PASS. Loudness -14.0 LUFS, true peak -1.0 dBFS, rendered audio +0.0 ms from the mix file.
- Sound design: 26 events became 38 layers from 27 different files; no file repeated back to back in a pool; 37 of 38 layers pitch-varied, 23 panned; all pitched sounds tuned to C major (key measured on the segment used: C major, confidence 0.89); all 26 effects clear the music bed.
- Similarity to earlier videos: 0.00 (no earlier video shares its look or structure).
- Not judged: how the sound and the picture feel. That is for a person to decide.

## What the simulation found (all fixed in the tools, with tests)
1. Style options ignored the client's colours: previews are now drawn in the brand colours mapped from the brief (`mix.py suggest --preview`, `mix.py apply`).
2. The Blend option was louder than the brief (energy 7 for a calm brief): the energy tolerance is now 2.
3. A new style option can lose the brand colours on a beat that comes from another style: overrides now hold for every beat.
4. The first frame was empty (the thumbnail): an entrance at t = 0 now starts visible.
5. Old-style numerals made "40" read like "4O" in a serif face: numbers use a lining-figure face for those styles.
6. The cut-out scene let the subject cover the words and the caption: its layout is now worked out from the safe area (words on top, subject overlapping the last word by a set fraction, caption under it).
7. Transition overlays set a CSS transform that GSAP also animated: HyperFrames rejects that. The frame QA could not see it; `hyperframes check` did. Fixed, and the check is now part of the media selftest.
8. HyperFrames flagged "Drop" as hidden under the mug: deliberate layering is now declared with `data-layout-allow-occlusion` on the words.
9. Two read-time warnings (the number's note and the call to action) were fixed by script v2 (re-timed beats); a third (a media caption entering late) was a kit problem and was fixed for every treatment.
10. Style suggestions did not know about earlier videos, so two different briefs could get the same lead style (the variety test dropped from 0.49 to 0.69 similarity): `mix.py suggest` now skips looks close to any earlier video and says why.
11. `project_state.py` rejected the `treatment` stage that the skill tells you to set; `music_kit.py find` ranked by drop strength, the wrong order for a calm brief (`--soft` added).
12. The first-frame fix made a slide entrance start 187 px off-screen on one style: the frame QA caught it in the all-styles test; entrances on frame 0 now use a short offset.

## Revision round (simulated client note after v2)
"The reveal comes too late, and the date should read more clearly." Script v3: the reveal moves from 8.6 s to 6.8 s, the call to action holds 4.8 s and the date is its own line; the music entry moved from 16.846 s to 18.646 s so the soft peak follows the reveal. Frame QA, sound plan, mix, check, render and verification were all re-run.

## Limits to know
- The pictures are illustrations, not photographs: the media components were not tested on a real photo, and `scripts/cutout.py` was measured only against a known clean outline (overlap 0.931).
- The track has almost no rhythmic pulse after its peak, so effects are placed by meaning on the picture, not locked to beats.
- The skill was followed by hand, not through the `/video` slash command.
