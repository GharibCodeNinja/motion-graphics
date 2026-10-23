# Writing the script

A script here is a beat table (see `templates/script.md`): for every beat the time range, what is said, the
on-screen text, what the viewer sees, the sound effect, and where the asset comes from. It must be specific
enough that a different editor could build the video from it, and short enough that a client can judge it in a minute.

## Read first
- `niches/<niche>/niche.md`: its "Script and pacing conventions" section is the evidence for how this kind of video is structured.
- The two or three best-ranked style cards (`python scripts/rank_styles.py <project> --top 3`): their "Structure" sections show real timings.
  A script written for a type-led style has few words and many beats; for a voiced explainer it follows sentences.
Write the script for the style that is most likely to win, but keep it style-neutral enough to survive a change.

## Structure by length (short-form)
- **8 to 15 s ad or teaser:** hook 0 to 2 s, promise or tension 2 to 6, proof or reveal 6 to 12, CTA last 2 to 3 s.
- **15 to 30 s:** hook 0 to 3, problem 3 to 8, solution 8 to 20, proof 20 to 26, CTA 26 to 30.
- **30 to 60 s explainer:** hook, problem, three benefits (one beat each, same shape each time), proof, CTA.
- Beat length: 0.5 to 2 s for fast type-led pieces, 2 to 4 s for voiced pieces. A beat longer than 6 s needs motion inside it.

## Hooks (the first 2 to 3 seconds)
Pick one and say which: a bold claim ("Your website is costing you customers"), a question the viewer answers in their head,
a number, a pattern interrupt (a word that slams in, a visual that does not belong), or a direct address ("Stop scrolling").
The first frame must already show something (it is the thumbnail). Never open on a logo.

## Words
- Voiceover pace: 2.2 to 3.0 words per second; `script_check.py` warns above 3.4.
- On-screen text: at most 3 to 6 words per beat in type-led pieces; a viewer needs about 0.5 s plus 0.3 s per word to read.
- Use the client's own terms and numbers; if a number or claim is missing, leave a visible placeholder in brackets and ask. Never invent prices, results, names, URLs or testimonials.
- One idea per beat. Cut any beat that does not move the viewer toward the CTA.

## CTA
Exact words and where it appears (end card, spoken, comment-for-resource). The last line holds at least 2 s.
Make it doable: "Comment WEBSITE", "Book a call", a URL that exists.

## Music and sound cues in the script
In the Music section say mood, tempo range and whether there is a drop (and the second it should land). In the sfx column write intent
("whoosh in", "slam", "riser to drop", "click"), not file names.

## Assets column
`html` for anything built in code (type, shapes, icons, charts, UI mockups), `user:<file>` for what the client provided,
`gen:<id>` only for imagery that cannot be built or supplied (photographic scenes, product renders, characters),
`stock:<id>` for footage to source. Prefer `html` and `user:` whenever the style allows: fewer generated images means a faster, more consistent video.

## Presenting the draft
Show the title, the logline, the beat table and the CTA, then the three decisions the client should check (the hook, the claim, the CTA).
Offer: accept, regenerate (a genuinely different angle, not a reword), or edit a few things.
