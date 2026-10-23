---
name: "Monochrome beat-flip kinetic type"
summary: "Black-and-white kinetic typography: one word or phrase per beat, hard flips between black and white backgrounds, blur whips, echo stacks and tracking animations"
tags: ["kinetic-typography", "monochrome", "black-white-flip", "beat-sync", "whip-blur", "tracking", "typed-text", "minimal"]
best_for: ["product teasers and launch announcements", "typography trailers", "tutorial or channel intros", "slogan reels"]
worst_for: ["image-led storytelling", "soft or emotional moods", "content needing detailed visuals"]
mood: ["bold", "crisp", "rhythmic"]
pace: "fast: one beat every 0.5 to 2 s"
energy: 7
aspect: ["16:9"]
duration_range_s: [10, 45]
---

# Monochrome beat-flip kinetic type

## Overview
Nothing on screen but type, in black and white. The background flips between near-black (`#0D0D0D`) and off-white (`#F8F8F8`) on the beat, with a single phrase centered; each word enters with a different small effect (motion-blur whip, tracking in, echo stack, typed letters, outline-to-fill, letter morph). Two references share this recipe, one with bold large type for a product teaser and one with small type and stock-clip inserts.

## Structure
**Reference A, iPhone SE teaser (13.9 s):** "INTRODUCING" whips in from the left with horizontal blur (0.1 to 0.4 s), "the NEW" pops, then "iPHONE SE" scales down and an echo stack of the title fades up and down (2.0 to 2.7 s); flip to black: "iPHONE SE / packed with the latest" with a line that draws underneath (3.0 to 5.0 s); "A15" lands large, "BIONIC" slides in with blur and tightens next to it, "and more" tucks beneath (5.6 to 7.2 s); a vertical wipe to white (7.27 s): "Compact" then outlined "form", "Mega" in outline and "Powerhouse" in fill (8.2 to 9.4 s), whip out; black: a "C" spins and shrinks into "Coming soon" with a colored dot that cycles in "soon" (9.5 to 12 s); flip to white: an Apple logo scales in with blur (12.2 to 13.9 s).
**Reference B, "Don't Blink" (43 s):** an ink-splat logo sting on red (0 to 7 s), then small centered text on alternating black and off-white: "fine good? ok great!", "Welcome back to", "and strong", "with well organised text.", "Rhythm!", "Wait! Do you have a", "here we go!"; stock clips of particles and DNA interleaved (26 to 33 s); "Blink now :)", "Subscribe", and a closing logo with wide letter-spacing.

## Pacing
Reference A: 4 hard cuts, average shot 2.8 s; Reference B: 15 cuts, average 2.7 s. Both are music-driven (tempos about 140 and 117 BPM, music only); flips land on beats.

## Transitions
- **Hard flip** between black and white backgrounds on the beat.
- **Whip blur**: horizontal motion blur on entry or exit (about 0.1 to 0.3 s).
- **Vertical wipe** to white (0.2 s).
- Per-word effects: tracking in, typed letters, echo stack, outline to fill, letter spin-and-shrink, a line drawing under.

## Typography
Reference A: bold geometric sans (Futura/Avenir-like), huge for the key word, small subline; mixed weights, one outline style. Reference B: small neutral grotesque, letter-spaced, mostly one line at a time. Both stay centered.

## Graphics and look
No graphics beyond type; a thin line, a colored dot, the Apple logo (A) and a logo splat (B). Pure monochrome with at most one color accent.

## Audio
Music beds, no speech. Cuts are meant to land on beats (not separately verified).

## Motion language
Snappy: 0.1 to 0.3 s transitions, quick holds; blur used as the main transition tool. Energy 7 of 10.

## Required assets
A bold geometric sans plus a neutral grotesque; a beat-matched track with clear hits; a logo or product mark for the last beat.

## Top traits to copy
1. One phrase per beat, centered, nothing else on screen.
2. Black and white flip on the beat.
3. Horizontal whip blur on entries and exits.
4. Echo stack and outline-to-fill as emphasis effects.
5. A closing logo beat with blur scale.

## HyperFrames implementation notes
To be filled in during Phase 3. Mostly achievable with CSS and GSAP; blur whips need filter or canvas.

## Conflicts and uncertainty
Reference A read from three sheets (13.9 s, fully covered); reference B from the overview and three of its eight sheets (0 to 6.4, 16.3 to 21.5, 31.7 to 36.1 s), so the 6.8 to 16 s, 21.8 to 31.5 s and 36 to 43 s stretches come from the overview only. Reference B is a self-referential demo (a video about typography), so its text content says little about niche. Beat alignment is assumed from the tempo estimate, not verified.
