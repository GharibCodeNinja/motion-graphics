"""Step 4: extract still frames at shot starts and mid-shot, capped at max_keyframes."""
from __future__ import annotations

import json
import subprocess
import sys

from common import load_config, ref_dir, video_path


def pick_times(m: dict, cap: int) -> list:
    bounds = [0.0] + m["cuts"] + [m["duration_s"]]
    times = []
    for a, b in zip(bounds, bounds[1:]):
        times.append(a + min(0.15, (b - a) / 4))
        if b - a > 1.0:
            times.append((a + b) / 2)
    times = [round(t, 2) for t in times if t < m["duration_s"]]
    if len(times) > cap:
        step = len(times) / cap
        times = [times[int(i * step)] for i in range(cap)]
    return times


def keyframes(ref_id: str) -> list:
    cfg = load_config()
    d = ref_dir(ref_id)
    m = json.loads((d / "measurements.json").read_text())
    out_dir = d / "keyframes"
    out_dir.mkdir(exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        old.unlink()
    files = []
    for i, t in enumerate(pick_times(m, cfg["max_keyframes"]), 1):
        out = out_dir / f"kf_{i:02d}_t{t:06.2f}.jpg"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(video_path(ref_id)),
             "-frames:v", "1", "-vf", "scale=-2:720", "-q:v", "3", str(out)], check=True)
        files.append(out.name)
    print(f"[keyframes] wrote {len(files)} frames to {out_dir}")
    return files


if __name__ == "__main__":
    keyframes(sys.argv[1])
