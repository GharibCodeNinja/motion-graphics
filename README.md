# video-styles

A library of video editing styles distilled from reference videos, used by Claude to edit or create motion-graphic videos in HyperFrames. See `PLAN.md` for the design.

## Setup

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export GEMINI_API_KEY=...        # from https://aistudio.google.com
```

Also needs `ffmpeg` on the PATH.

## Ingest a reference

```
.venv/bin/python scripts/ingest.py <url-or-file>
```

Or run `/add-style <url-or-file>` in Claude Code from this folder; it runs the pipeline and then writes the style card and files it into `styles/`.
