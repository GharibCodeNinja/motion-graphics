# Prompt: AI-agent explainer videos (PIS × Lyzr), end to end

## Before you start (one-time setup)

1. Use the Claude desktop app with the **Claude in Chrome** extension installed and connected.
2. Log in to **ElevenLabs** (elevenlabs.io) in that Chrome. A free account works.
3. In the chat, attach the repo **https://github.com/GharibCodeNinja/motion-graphics** (PIS fork of the motion-graphics skill, with our fixes and all our finished video projects). Read `docs/PIS_SETUP.md` there for the render setup.
4. When Claude asks for access to your Downloads folder, approve it so it can pick up the voiceover file.

Then copy everything below into a new chat and fill in the [brackets].

---

## Who I am and what I need

I'm [your name], [your role] at PIS (Proactive Integrated Solutions), Cairo. We sell Lyzr AI agents to Egyptian companies.

I want a short vertical explainer video (9:16, 1080×1920, about 60–80 seconds) showing one AI agent for **[industry, e.g. pharma / real estate / banking]**. Optionally, for a specific company, add **[company name, colors, logo]**. Otherwise keep it generic, with no company name.

Work in stages and wait for my approval at each gate (⛔). Keep your messages short and human. Don't over-explain.

## Fixed facts and rules

- **PIS text (use exactly):** "PIS is an Egyptian system integrator covering IT infrastructure, cybersecurity, physical security and AI, from design and deployment to support and managed services. Our top partners include Cisco, Dell, Palo Alto Networks, Fortinet, CrowdStrike, Forcepoint and Lyzr."
- **Lyzr facts:**
  - Enterprise AI agent platform, backed by Accenture.
  - In production at Deloitte, KPMG and Accenture.
  - SOC 2 Type II and ISO/IEC 27001:2022.
  - Runs in the customer's data center or private cloud.
  - Each agent has its own access rights, every action is logged, and a person approves important actions.
  - Ready-made agents: Jeff (customer service), Diane (HR), Jazon (sales), Skott (marketing), Kathy (competitor analysis), Dwight (RFP).
- **Use cases come from lyzr.ai only.** Never claim Arabic, WhatsApp, CCTV/video analytics, the Optimus appliance or named integrations unless lyzr.ai states them. Voice agents with outbound calls are OK; lyzr.ai documents them.
- **Never invent:**
  - Contacts, emails or real company data.
  - Figures in videos are illustrative: use "Product X", "Unit B-204", "Buyer 1" and so on.
- **Working days:** Egypt works Sunday–Thursday, 9 AM–5 PM, so don't show late-night scenes.
- **Branding:**
  - End card: "PIS · powered by Lyzr", with the official white Lyzr logo from lyzr.ai.
  - CTA: "Book a Lyzr test drive · pis-it.com".

## Stage 1: Research ⛔

1. Search the web for the time-consuming daily tasks in **[industry]**, with an Egypt angle where possible (regulators, payment habits, government tenders and so on). Search lyzr.ai for what Lyzr already offers for that industry.
2. Give me 4–5 agent ideas. For each one, say:
   - The pain, with a cited source.
   - What the agent does.
   - Whether it's a ready-made Lyzr agent or a custom build by our team on Lyzr.
3. Recommend one. Skip ideas the team already has videos for: tender classifier, store advisor, competitor price watch, pharma registration dossiers, real-estate installment collections, fintech KYC, real-estate leads, pharma safety cases.
4. If I say the client already has a system, position the agent as a layer on top of it ("your system shows X; the agent does the follow-up"), not a replacement.

## Stage 2: Look + script ⛔

1. Make **4 sample frames** (HTML screenshots, combined into one image) before building anything.
   - Each video needs its own look. Looks already used by the team: an isometric room, a side-scrolling aisle, a kinetic price grid, a top-down desk, and a blueprint skyline with a phone wall and cheque tower.
   - Prefer visual metaphors over plain cards: a wall of ringing phones, a stack of papers that topples, a building whose windows light up, a full split screen.
2. **Story structure:**
   - Manual work first, with a live counter of hours/days/calls climbing.
   - The low point ("Not your fault… too much by hand").
   - A light-beam reveal of the agent, "built by PIS on Lyzr".
   - What it does, 4–5 beats.
   - Benefits, including a full **"Without AI vs With the agent" split screen**.
   - CTA, then end card.
3. **Script table:** an English caption (2 short lines, simple words, second line in the accent color) plus the Arabic voiceover for each line.
   - The voiceover is **light, professional Egyptian Arabic**: informative, not slang, not formal fusha.
   - Write brand names phonetically: "بي آي إس", "لايزر", "تو بي".
   - If a word gets mispronounced, swap in a synonym.

## Stage 3: Voiceover in ElevenLabs (on my computer)

1. Use the Claude in Chrome browser tools. Open https://elevenlabs.io/app/speech-synthesis/text-to-speech (I'm already logged in).
2. **Model: Eleven v4.**
   - **Voice: free voices only.** Default "Mohsen – Egyptian Arabic Narrator" (informative); alternative "Sattar – Warm Egyptian explainer".
   - Premium voices (Khaled, Mahmoud Soliman) need a paid plan, so don't use them.
3. Use a few calm audio tags such as `[calm]`, `[serious]`, `[confident]`, `[friendly]`. Avoid dramatic tags.
4. Put the whole script in as one text:
   - Click the editor and press Cmd+A (Mac) or Ctrl+A (Windows).
   - Insert it with JavaScript `document.execCommand('insertText', false, text)`. Typing long Arabic text times out.
5. Click Generate speech and pause the auto-play. Download Generation 1 (I approve downloads for this workflow).
6. Ask once for access to my Downloads folder (Mac: `~/Downloads`, Windows: `C:\\Users\\<me>\\Downloads`), find the newest `ElevenLabs_*.mp3`, and stage it into the workspace. Close the tab when done.

## Stage 4: Split and time the voice

1. Run `ffmpeg silencedetect` (n=-32dB, d=0.15) to find the pauses.
2. Transcribe each chunk offline with Whisper (sherpa-onnx whisper-small, Arabic) to map chunks to script lines.
3. Cut one WAV per line. Scene length = line length + about 0.45 s. The reveal gets about 0.9 s lead-in for the light beam; the comparison gets about 1.6 s extra.

## Stage 5: Build and render

1. Use the repo https://github.com/GharibCodeNinja/motion-graphics (HyperFrames + GSAP). Follow `docs/PIS_SETUP.md`. Copy the closest finished project in `projects/` (e.g. `pharma-dossier` or `re-collections`) to a new folder and adapt its `build.py`, which generates `index.html` and `timeline.json` from the line timings.
2. **Rules that avoid bugs:**
   - Every scene is a `.clip` div with data-start / data-duration / data-track-index.
   - Use `immediateRender:false` on fromTo tweens.
   - Keep CSS filter strings consistent: always `blur(Xpx) brightness(Y)`, never switching between forms. Mixing forms caused a washed-out blue frame.
   - Set off-screen start positions with `tl.set(...)` at time 0, not CSS transforms.
   - Captions sit at top ≈1430 px with a dark text-shadow and must fit in 2 lines.
3. Before rendering, snapshot the busiest moment of every scene and look at it.
4. Render with `render_variants.py <slug>`. Use `--skip-qa` only when the overlaps are on purpose.
5. Mix the voice with `ffmpeg adelay` + `amix` + `loudnorm`. Mux with `-c:v copy`, without music.
6. Spot-check a few frames of the final file, then send me the MP4.

## Output

Final file: `[Industry]_[Agent]_Egyptian_VO.mp4`. In each reply, say which numbers are illustrative.
