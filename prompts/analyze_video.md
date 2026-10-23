You are a senior motion designer and video editor reverse-engineering this video so another editor can recreate its editing style exactly, using different content. Ignore what the video is *about*; focus on HOW it is made.

RULES
- Every observation must include a timestamp (mm:ss.s) or range.
- Describe only what you can see or hear. If unsure, write "unclear". Never guess or fill in plausible details.
- Describe motion in reproducible terms: what moves, direction, duration in seconds, easing feel (linear, ease-out, snappy, overshoot/bounce, floaty), and scale/position change.
- Give numbers where possible (durations, font size relative to frame height, % of screen covered).
- Be exhaustive. Do not summarize repeated patterns; list the first 3 instances with timestamps, then state the rule and how often it repeats.
- Return JSON that matches the provided response schema. Use empty arrays for things that do not appear in the video.

ANALYZE:

1. OVERVIEW: duration, aspect ratio, content type, apparent platform, one-sentence summary of the editing style.

2. STRUCTURE: hook (first 3s: what happens, what grabs attention), sections/beats with time ranges, ending/CTA treatment, loop or not.

3. PACING: every cut or major change with timestamp; average and min/max shot length; how pacing changes over the video; whether cuts land on beats, words, or sounds.

4. TRANSITIONS: type of each (hard cut, whip pan, zoom, slide, wipe, glitch, morph, match cut, mask reveal...), timestamp, duration, easing.

5. CAMERA & FRAMING: shot types, punch-ins/zooms (scale from -> to, duration), shake, speed ramps, crops, split screens, picture-in-picture, framing of people/products.

6. TEXT & TYPOGRAPHY: every text style. Font category/look (serif, grotesque, handwritten, condensed...), weight, case, size relative to frame, color, outline/shadow/background box, position, how it enters, how it exits, animation per word/letter/line, emphasis technique (color highlight, scale pop, underline...), caption behavior vs. spoken words (sync, words per caption).

7. GRAPHICS & ELEMENTS: stickers, icons, shapes, arrows, progress bars, lower thirds, overlays, masks, 3D, UI mockups; style (flat, glossy, hand-drawn), entry/exit animation, timestamps.

8. COLOR & LOOK: dominant palette (hex estimates), contrast, grade (warm/cool/desaturated/high-contrast), filters, grain, vignette, glow, backgrounds (solid, gradient, blurred footage, textured).

9. FOOTAGE & ASSETS: types used (talking head, screen recording, b-roll, stock, illustration, AI image, product shots), how long each stays, how they're layered, any image/footage Ken Burns motion.

10. AUDIO: music genre/mood/tempo, energy curve, voiceover style and pace, SFX types (whoosh, pop, click, riser, impact) and what triggers them, ducking, silence/pauses, audio-visual sync.

11. MOTION LANGUAGE: the overall rules: dominant easing, typical animation duration, how much overlaps vs. sequential, energy level 1-10, polish level, what makes this style recognizable.

12. RECREATION NOTES: list the 10 most important traits to copy; the elements that are optional; what content works best and worst in this style; the assets a creator would need to supply (as descriptive image/footage prompts).

13. CONFIDENCE: list anything you were unsure about.
