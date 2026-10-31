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

## Demo beats (when the video shows how something works)
- Budget about 1.5 s per step, plus 1.5 s to hold the finished state. A four-step flow is a 7 to 8 s beat, not a 3 s beat. Count steps before assigning time.
- Give each step a short caption (2 to 4 words) that names what is happening ("customer asks", "AI replies instantly", "logged in the CRM", "followed up automatically"). The picture shows it, the caption makes it unmissable.
- Test: if the client watches once, can they say what happened at each step? If not, lengthen or simplify before adding anything else.
- If total length is fixed, cut a benefit beat before squeezing a demo; a rushed demo teaches nothing.
- When the client asks for a beat to be longer, treat it as a script edit: write the next version, show the new beat times, and move everything after it.

- A typed prompt (the `typing_ui` component) runs at about 22 characters per second; budget `characters / 22` seconds for the typing, 1.1 s for the click, 0.75 s per step and 1.3 s for the result, so a 25-character prompt with 3 steps is a 7 to 8 s beat. The component refuses a beat that is too short and says how long it needs.

## The visual concept column
Every beat needs a visual concept that names a picture tied to THOSE words (not a generic motif): "scale" shows coins piling and shops multiplying; "without the headache" shows a stressed figure relaxing. If the concept would fit under any heading it is decoration; rewrite it. The concept is what the client approves in the animatic (`SKILL.md`, Stage 4b), so write it for a non-designer in one sentence.

## Lessons from the first client review (the /video ad, 2026-10-31)
- **A typed prompt is the viewer's first look at what the product accepts.** Write it as a real request with the subject, the format and the length ("a 15s vertical ad for my coffee shop"), at least 25 characters and 5 words; "a 15s ad" told the viewer nothing. It is a generic example, say so in the notes. The typing time grows with its length: raise `cps` (30 to 40 is fast but readable) rather than starving the steps.
- **The call to action is an action.** Do not end on a text card in the hook's style. Show the thing being done: a card with a toggle and a button (`tilted_card`, with `footer` for the address in large type), a comment box (`cta_comment`), a typed command. Give the address its own large line; a toast is too small to read on a phone. The last line must hold 2 s (HyperFrames `check` warns `line_unread` otherwise): speed the sequence with `pace` before cutting the hold.
- **Plan each beat's style and its camera when you write the beat table.** Add them to the visual column ("Style: mono-beat-flip-kinetic-type"; "camera flies through rings") so the client sees the mix and the movement at the script gate, not in the first render.
- **Merge a claim into a step before making it a beat.** "You approve it, then it renders" became the second step of the demo, which freed 2 s for a call to action that could actually play.
