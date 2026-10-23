# video-styles

A library of video editing styles distilled from reference videos, used by Claude to edit or create motion-graphic videos in HyperFrames. See `PLAN.md` for the design.

## Setup

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
# Optional, only for `ingest.py --gemini`:
# export GEMINI_API_KEY=...   # from https://aistudio.google.com
```

Also needs `ffmpeg` on the PATH.

## Ingest a reference

```
.venv/bin/python scripts/ingest.py <url-or-file>
```

This downloads the video, measures it (cuts, colors, audio events), and builds frame sheets for Claude to view. Gemini analysis is off by default (`--gemini` to enable).

Or run `/add-style <url-or-file>` in Claude Code from this folder; it runs the pipeline and then writes the style card and files it into `styles/`.

## HyperFrames (rendering)

`studio/` is a HyperFrames project (HTML + GSAP compositions rendered to MP4 by the `hyperframes` CLI; needs Node 22+ and FFmpeg).

```
cd studio
npm run dev        # live preview in the browser
npm run check      # lint, runtime, layout, contrast
npm run render     # render index.html to MP4
```
