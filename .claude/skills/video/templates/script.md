---
title: "Working title"
format: 9:16
duration_s: 15
voiceover: none            # none | user | tts
language: en
version: 1
---

# Working title

## Logline
One sentence: who this is for, what they should feel or do.

## Beats

| # | time | voiceover | on-screen text | visual | sfx | asset |
|---|------|-----------|----------------|--------|-----|-------|
| 1 | 0.0-2.0 | (what is said) | HOOK TEXT | what the viewer sees | whoosh in | html |
| 2 | 2.0-6.5 | ... | ... | ... | riser | user:hero.mp4 |
| 3 | 6.5-12.5 | ... | ... | ... | impact on cut | gen:product-hero |
| 4 | 12.5-15.0 | ... | CALL TO ACTION | end card | hit | html |

`asset` is one of: `html` (built in code: type, shapes, icons), `user:<file>` (provided by the client),
`gen:<id>` (an image that has to be generated; gets a storyboard prompt), `stock:<id>` (royalty-free footage to source).
Times are seconds, contiguous, from 0 to duration_s.

## CTA
The exact call to action and where it appears.

## Music
Mood, tempo range, and whether a drop or build is wanted (and at which second).

## Notes
Anything the editor must keep in mind (brand colors, words to avoid, legal lines).
