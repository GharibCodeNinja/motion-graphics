---
name: broll
description: Add motion graphics to a client's own footage (a talking head, a screen recording, a product shot), timed to what is said, without touching the footage's sound. Plans the overlays from the transcript and the free space in the frame, gets the plan approved, renders transparent clips with the video kit, and delivers a preview, a before/after page and TIMING.md for an editor. Use when the client has footage and wants graphics on it rather than a video built from scratch.
---

# /broll: graphics over the client's footage

Use this instead of `/video` when the footage IS the video (an interview, a screen recording, a tutorial) and the client wants it enhanced. Everything lives in `projects/<slug>/broll/`. The ground rules of `/video` apply (never invent facts, no money without asking, say what you cannot perceive); the footage's sound is never touched.

## Flow
1. **Inspect.** `python scripts/broll_inspect.py <footage> --out projects/<slug>/broll --srt <subtitles>` (or `--transcribe` with faster-whisper). It writes `inspect.json`: size, fps, layout over time (full picture or black bars), keep-clear boxes (the speaker) and the words with timestamps. Look at the note it prints: with OpenCV 5 faces CANNOT be found automatically, so pass `--keep-clear x0,y0,x1,y1` after looking at a frame yourself (and say so to the client). Subtitle words are spread over their cue by letter count, so timing is approximate; whisper words carry their own timestamps.
2. **Plan.** Write `plan.json` (schema at the top of `scripts/broll.py`): which words get a graphic, what kind and why. `kind: "panel"` is drawn on a transparent page in a free region (`"region": "auto"` picks the largest free band outside the speaker, inside the Reels safe area); `kind: "full"` is a cutaway that replaces the picture while the sound goes on. Time a clip with `on_word` (it starts 0.1 s before the word) or `at`. Rules: one overlay at a time, panels 1.5 to 9 s, every figure or claim comes from the client or the footage, not from you. Pick components that carry a card of their own (`stat_reveal`, `ui_card`, `list_reveal`, `quote_card`, `chart_reveal`, `statement` for a cutaway); every panel sits on a plate of its own ground colour so it reads over any footage. If a component needs more room than the free band has, the frame QA refuses it at build time ("outside the region"): use a bigger region, a smaller component or a cutaway.
3. **Check and gate.** `python scripts/broll.py check projects/<slug>/broll` places the clips, lists problems and writes `plan_review.md` (when, where, what is said under it, why). Show it to the client (AskUserQuestion: approve / change). Only after approval set `"approved": true`; an unapproved plan builds only with `--draft`.
4. **Build.** `python scripts/broll.py build projects/<slug>/broll`: each clip is built with the kit (frame QA must report 0 errors), rendered (panels as ProRes 4444 MOV with alpha, cutaways as MP4), then composited over the footage into `preview.mp4`; `TIMING.md` lists in and out timecodes, the spoken words and the files for an editor.
5. **Show.** `python scripts/broll.py compare projects/<slug>/broll` writes `output/<slug>/compare-footage.html` (footage as shot against footage with graphics, synced). Report measurements only: where the graphics sit, that the speaker's box is untouched, that the audio is bit-identical; taste is the client's.

## Limits (say them)
- Faces are not found automatically on OpenCV 5 (the installed one); with OpenCV 4 a frontal-face detector works but misses profiles, masks and dark scenes. A hand-given box always works.
- The preview is a composite for review (ffmpeg, 30 fps); it is not a colour-graded master. A frame-exact result in an editor needs the MOV clips and TIMING.md.
- Tested only on a synthetic clip (a moving blob, a letterboxed stretch, a tone, an SRT); never on a real interview.
