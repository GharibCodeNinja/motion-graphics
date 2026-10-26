---
name: "Dark glow glass UI voiceover promo"
summary: "Vertical product promo on a near-black field with teal glow: glass-edged UI cards (chat, forms, schedules, buttons) assemble and swap to the voiceover, with big kinetic keywords between demos and a light-bar sweep"
tags: ["dark-ui", "teal-glow", "glassmorphism", "voiceover-synced", "chat-bubbles", "kinetic-keywords", "light-sweep", "saas-promo", "vertical-short"]
best_for: ["AI, developer and SaaS product launches", "voice or chat product demos", "feature walkthroughs of 3 to 4 capabilities", "premium tech ads"]
worst_for: ["consumer lifestyle brands", "warm or playful moods", "story-driven content"]
mood: ["technical", "premium", "futuristic", "calm"]
pace: "medium: a new UI beat every 1 to 3 s"
energy: 5
aspect: ["9:16"]
duration_range_s: [20, 60]
---

# Dark glow glass UI voiceover promo

## Overview
An Apple-style product film for a voice-agent platform, in vertical. Everything is near-black with a teal glow; UI elements are thin-edged glass cards with cyan outlines and soft inner light. Demo beats (a form, a chat, a schedule list) alternate with short kinetic keywords ("VoIP", "SDKs", "Lowest latency", "Highest reliability"). A shifting orb and a faceted logo mark close it out.

## Structure (32.9 s, read from the overview and sheets 3 and 6)
Voiceover: "Build your first voice agent in less than five minutes. Deployed in platforms worldwide for real-time, human-like interactions with the lowest latency and the highest reliability. Sure, so your all-hands meeting is coming up at 4 p.m. Did you want to sync with your team first? Build smarter assistants, automate tasks and connect your tools and lightning speed with the most reliable voice agent's platform for developers."
- **0 to 5 s,** glass cards appear and swap in sequence: a "Work assistant" selector (1 s), an agent-creation form with fields (2 to 3 s), a chat panel with a first greeting bubble (4 s); a cursor clicks.
- **6 to 8 s,** a bright cyan light bar sweeps across and carries words "VoIP", then "SDKs" (6 to 7.5 s).
- **8 to 11 s,** a circular dial with a hand; a chat exchange: "Can you check my schedule for today?" and a glowing reply "Your first meeting is at 4 pm. Do you want to view your notes?" (9.2 to 10.7 s).
- **11 to 14 s,** "Lowest latency" in cyan sits inside concentric rounded outlines that ripple outward; it morphs to "Highest reliability" (12.7 to 13 s).
- **15 to 24 s,** a calendar UI at an angle; a spoken bubble about the 4 p.m. meeting; the orb avatar appears in a "Jonas - Agent" card (23 s); a "Schedule a meeting" action card slides up with a list of scheduled items scrolling behind (23.5 to 24.9 s).
- **24.9 to 28 s,** "CRM" and "Agent" chips join (25 to 26.4 s) and a line of code scrolls between them.
- **28 to 32.9 s,** a faceted glass logo mark with the tagline "AI Agents for businesses" under it, lit from white to blue.

## Pacing
Measured: 8 hard cuts, average shot 3.7 s; the story follows the voiceover (67 words). Music or ambience under it (tempo about 150 BPM at low confidence).

## Transitions
Cards fade and slide with a slight blur; light-bar sweep carries words; ripples expand behind keywords; a glow bloom brings in the logo.

## Typography
Light geometric sans (Satoshi/Inter-like) in white and cyan; keywords at 6 to 8 percent of frame height; tiny UI text in the cards; capitalization sentence case.

## Graphics and look
Black base with teal and blue radial glows (`#05151D`, `#163D59`, `#3AABCA`), 1 px cyan outlines, rounded rectangles, avatar orb (blue conic gradient), concentric outline ripples, faceted glass logo.

## Audio
English voiceover with a soft music or ambient bed.

## Motion language
Smooth and floaty: eases 0.3 to 0.6 s, cards overlap with soft blur, light sweeps in 0.2 s. Energy 5 of 10.

## Required assets
UI cards for the product's 3 to 4 key moments (selector, form, chat, schedule), an orb avatar, a logo mark, a teal glow background, a light-sweep sprite, a light sans font, a voiceover and a music bed.

## Top traits to copy
1. Near-black field with teal glow and cyan-outlined glass cards.
2. Chat bubbles that build in real time to match the voiceover.
3. Kinetic keywords on a light-bar sweep between demo beats.
4. Concentric ripple outlines behind key claims.
5. Faceted glass logo with a single tagline to close.

## HyperFrames implementation notes
Component: `flow_demo` (chat card to pipeline card with step captions), and `cta_comment` for a comment call to action. See projects/veyrox-kit/storyboard.json.

## Conflicts and uncertainty
Read from the overview and sheets 3 and 6 (9.2 to 13.3, 23.1 to 26.9 s); other stretches from the overview only. Closest existing style: glass-orb-3d-brand-film (blue-violet glass) but that one is wordless, 3D and 16:9; this is a vertical, UI-led, voiced promo. One reference.
