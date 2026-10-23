"""Shared paths, config and helpers for the ingestion scripts."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
STYLES = ROOT / "styles"
PROMPT = ROOT / "prompts" / "analyze_video.md"
SCHEMA = ROOT / "schemas" / "video_analysis.schema.json"


def load_config() -> dict:
    return json.loads((ROOT / "config.json").read_text())


def make_ref_id(source: str) -> str:
    """Stable id from a URL or filename, e.g. 'my-clip-1a2b3c'."""
    name = Path(source).stem if not source.startswith("http") else "ref"
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "ref"
    return f"{slug}-{hashlib.sha1(source.encode()).hexdigest()[:6]}"


def ref_dir(ref_id: str) -> Path:
    d = RAW / ref_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def video_path(ref_id: str) -> Path:
    return RAW / ref_id / "video.mp4"
