# The agency interview

Goal: understand the client well enough that the script is right on the first try. Behave like a good account
director: curious, specific, brief. Never ask something you can already see (a pasted link, files in the folder,
the niche card, an earlier project). Never ask more than 4 questions in one round; use AskUserQuestion with
2 to 4 concrete options per question and let "Other" carry free text. Offer your recommendation first and say
why in the option description. Three rounds is the normal maximum; two when the client already has a script or footage.

## Round 1: the business and the point

1. **What is this video for?** (options: sell a product or service / announce a launch or offer / build brand awareness / educate or explain / personal-brand content / something else). The answer sets the structure.
2. **Who is watching?** Ask for the person, not the demographic: who they are, what they already believe, where they see the video. If the client says "everyone", press once for the best single customer.
3. **Where will it run and how long?** Platform (Instagram Reels, TikTok, YouTube Shorts, YouTube, LinkedIn, website hero, ad) decides format: vertical 9:16 for the first three, 16:9 for YouTube and websites, 1:1 for feeds and LinkedIn. Suggest a length from the platform and goal (hook-led ads 10 to 20 s, explainers 30 to 60 s) and ask to confirm.
4. **What is the one thing they should do or remember after watching?** This becomes the CTA.

## Round 2: message and feel

5. **What is the offer or the key message, in the client's own words?** Include any numbers, names, prices, deadlines. Never invent these.
6. **Tone** (pick up to two): bold and loud / calm and premium / playful / warm and human / technical and precise / urgent. Convert to the brief's `tone` words and an `energy` from 1 to 10 (calm 3, premium 4, warm 5, playful 6, technical 5, bold 8, urgent 9).
7. **Voice:** voiceover recorded by the client, a generated voice (needs `npx hyperframes tts`, which downloads a local model), or no voice with on-screen words only. Default recommendation for short ads: no voice, on-screen words, strong music.
8. **Music:** none / pick for me / has a drop or build (say at which second if known). Explain that tracks come from a licensed library and that a drop is placed on the reveal.

## Round 3: material and constraints

9. **What do they already have?** Footage, screen recordings, photos, product shots, logo, brand colors and fonts, a website to capture. List what exists; everything else becomes a storyboard prompt later, only if the video needs it.
10. **References they like:** links or the library (show 3 style thumbnails from `styles/<id>/thumbs/` for the best two niche matches and ask which feels closest). Do not ask them to describe motion in words.
11. **Must include and must avoid:** legal lines, words the brand never uses, competitors, claims that cannot be made.
12. **Anything unusual:** a deadline, several formats, a series. Do NOT offer multiple style variants unless the client brings it up; if they do, note `variants_requested`.

## Existing footage

If the client brings footage, run `python scripts/ingest.py <file>` first (it makes a transcript, cut list and
frame sheets under raw/), read the transcript and look at the overview sheet, then ask only what that does
not answer: what the best moment is, what must be cut, what the video is meant to achieve.

## After the interview

Restate the brief back in six lines (goal, audience, platform and length, message, tone and energy, material)
and ask for one confirmation or correction. Save to `projects/<slug>/brief.json` (shape in
`templates/brief.json`). Infer the niche: map the client's business to `niches/index.json` ids, or write the
free-text topic so `rank_styles.py` can match keywords.

## Language and script (ask in round 1 whenever the video is not English)
- Language and dialect (Arabic: Egyptian, Gulf, Levantine or simple Modern Standard), direction (RTL), whether any Latin text stays (brand name, "AI", "CRM"), and who will proofread. Offer the simple option first.
- Typography: ask for a reference (as the Veyrox client did with a Pinterest pin) and map it to a font that supports the script; say which free font you will use.
- Ask who can read the final on-screen text before publishing; an unread Arabic or Hindi caption is a risk.

## After the first render
Ask the client to watch once WITHOUT explanation and tell you (a) the first thing they could not follow and (b) any sound that felt repetitive or out of place. These two questions found the biggest problems on the first real project. Offer to retime or re-draw sounds for those moments only.

## When the client writes Arabic in Latin letters ("mazhe2tsh?")
Clients often type Arabic phrases in transliteration (Arabizi, with digits for letters: 2 = ء/أ, 3 = ع, 5/7 = خ/ح). Convert to Arabic script yourself, restate the Arabic and its English meaning in your next message, and let the client correct it; never leave a guess unannounced. Example from the Veyrox project: "mazhe2tsh?" = «مزهقتش؟» (haven't you had enough?), "t3ala a'olk el hal" = «تعالى أقولك الحل» (come, I'll tell you the solution).
