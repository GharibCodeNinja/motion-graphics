"""Step 1: get the video into raw/<ref-id>/video.mp4 from a URL or a local file."""
from __future__ import annotations

import shutil
import subprocess
import sys

from common import make_ref_id, ref_dir, video_path, ROOT


def fetch(source: str) -> str:
    ref_id = make_ref_id(source)
    dest = video_path(ref_id)
    ref_dir(ref_id)
    if dest.exists():
        print(f"[download] already have {dest}")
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
    print(f"[download] saved {dest}")
    return ref_id


if __name__ == "__main__":
    print(fetch(sys.argv[1]))
