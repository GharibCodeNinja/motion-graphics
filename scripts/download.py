"""Step 1: get the video into raw/<ref-id>/video.mp4 from a URL or a local file."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys

from common import make_ref_id, ref_dir, video_path, ROOT


META_FIELDS = ("title", "description", "uploader", "channel", "tags", "categories",
               "webpage_url", "duration", "upload_date", "extractor")


def save_source_meta(source: str, ref_id: str) -> None:
    """Title/description/tags from the source page: cheap topic evidence. Best effort."""
    out = ref_dir(ref_id) / "source_meta.json"
    if out.exists() or not source.startswith("http"):
        return
    ytdlp = ROOT / ".venv" / "bin" / "yt-dlp"
    try:
        raw = subprocess.run([str(ytdlp) if ytdlp.exists() else "yt-dlp", "--skip-download",
                              "--dump-single-json", source],
                             capture_output=True, text=True, check=True, timeout=120).stdout
        info = json.loads(raw)
        out.write_text(json.dumps({k: info.get(k) for k in META_FIELDS}, indent=2))
        print(f"[download] saved source metadata (title: {info.get('title')!r})")
    except Exception as e:  # metadata is optional
        print(f"[download] no source metadata ({str(e)[:80]})")


def fetch(source: str) -> str:
    ref_id = make_ref_id(source)
    dest = video_path(ref_id)
    ref_dir(ref_id)
    if dest.exists():
        print(f"[download] already have {dest}")
        save_source_meta(source, ref_id)
        return ref_id

    if source.startswith("http"):
        ytdlp = ROOT / ".venv" / "bin" / "yt-dlp"
        cmd = [str(ytdlp) if ytdlp.exists() else "yt-dlp",
               "-f", "bv*[height<=1080]+ba/b[height<=1080]/b",
               "--merge-output-format", "mp4", "-o", str(dest), source]
        subprocess.run(cmd, check=True)
    else:
        shutil.copy(source, dest)
    (ref_dir(ref_id) / "source.txt").write_text(source + "\n")
    save_source_meta(source, ref_id)
    print(f"[download] saved {dest}")
    return ref_id


if __name__ == "__main__":
    print(fetch(sys.argv[1]))
