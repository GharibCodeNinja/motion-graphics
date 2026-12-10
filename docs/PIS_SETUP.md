# PIS setup notes

This fork of [KarimElrafei01/motion-graphics](https://github.com/KarimElrafei01/motion-graphics) holds the PIS × Lyzr AI-agent explainer videos and a few fixes that make rendering work in a locked-down cloud workspace. The prompt for making new videos is in `docs/PIS_AI_Agent_Video_Prompt.md`.

## Finished video projects (`projects/`)

| Project | Video |
|---|---|
| `2b-tender-story` | 2B Tender Classifier (isometric office) |
| `2b-store-rush` | 2B Store Advisor (isometric store) |
| `2b-store-aisle` | 2B Store Advisor (side-scrolling aisle) |
| `2b-price-watch` | 2B competitor Price Watch (kinetic price grid) |
| `pharma-dossier` | Pharma EDA registration dossier agent (top-down desk) |
| `re-collections` | Real-estate installment collections agent (phone wall, cheque tower, skyline, split screen) |
| `lyzr-fintech-kyc`, `lyzr-pharma-safety`, `lyzr-realestate-leads` | Earlier industry videos |

Each project has a `build.py`. Run it to regenerate `index.html` and `timeline.json`. Renders (MP4s) and the voiceover audio are not committed.

## Fixes in this fork

- `scripts/local_fonts.py`: fonts come from the `@fontsource` npm packages when Google Fonts is blocked.
- `scripts/vendor_assets.py`, `scripts/hfkit/core.py`, `scripts/hfkit/measure_text.mjs`: these use the local fonts.
- `scripts/mix_preview.py`: previews are built with vendored GSAP.
- `scripts/hfkit/components/native.py`: fixed the ui_card cue timing, which now uses the speed-scaled row time.

## Rendering in a cloud workspace

If HyperFrames can't download its own Chrome, point it at the system Chrome through a small wrapper. The wrapper runs `google-chrome --no-sandbox "$@"`.

```bash
export HYPERFRAMES_BROWSER_PATH=/path/to/chrome-wrapper
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_NO_UPDATE_CHECK=1
python3 projects/<slug>/build.py        # run inside the project folder
python3 -W ignore scripts/render_variants.py <slug>            # add --skip-qa only if overlaps are intentional
```

Then add the voiceover. Use one WAV per script line, placed at each line's start time from `timeline.json` (`vo`):

```bash
ffmpeg -i renders/<slug>.mp4 -i l1.wav -i l2.wav ... \
  -filter_complex "[1:a]adelay=150|150[a1];[2:a]adelay=3970|3970[a2];...;[a1][a2]...amix=inputs=N:normalize=0,loudnorm=I=-16:TP=-1.5,apad[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest out.mp4
```

## Gotchas we hit

- Keep CSS `filter` strings in the same form across tweens, for example always `blur(0px) brightness(x)`. Switching forms produced a washed-out frame.
- Set off-screen start positions with `tl.set(...)` at time 0, not with CSS transforms.
- When seeking a timeline from a script, end the call with `; 0`, for example `window.__timelines.main.seek(t); 0`. Returning the timeline object hangs.
