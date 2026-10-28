"""Render a project with real motion blur: capture several sub-frames per frame and blend them, like a camera shutter.

    python scripts/motion_blur.py <slug> [--samples 4] [--shutter 180] [--fps 30] [--out NAME] [--quality looks]

HyperFrames renders every frame as a sharp still, which makes fast motion (slams, wipes, camera pushes) look crisp and a little "digital". This renders the
composition at fps x samples, averages the sub-frames that fall inside the shutter opening (shutter 180 degrees = half of each frame interval; with 4 samples,
2 sub-frames, centred on the frame's time) and keeps one blended frame per output frame. `--fps 60` makes a 60 fps blurred video (a 240 fps capture, the renderer's maximum). The audio is the one HyperFrames rendered, copied untouched, so sync cannot
drift. Cost: about `samples` times the render time. Output: projects/<slug>/renders/<NAME>.mp4 (default <slug>-blur.mp4); the sharp render is left alone.

Why not blend at 30 fps? Blurring needs the in-between positions, and only a higher-rate render has them.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

from common import ROOT

HF = "hyperframes@0.8.189"


def render_blur(proj: Path, out: Path, samples: int = 4, shutter: float = 180.0, fps: int = 30, quality: str = "looks") -> dict:
    if not 1 < samples <= 8:
        raise SystemExit("--samples must be 2 to 8")
    if fps * samples > 240:
        raise SystemExit(f"fps x samples = {fps * samples}, but HyperFrames renders at most 240 fps: use --samples {240 // fps}")
    hi = out.with_name(out.stem + ".hi.mp4")
    t0 = time.time()
    r = subprocess.run(["npx", "-y", HF, "render", "-o", str(hi), "-f", str(fps * samples), "-q", quality, "-w", "auto"], cwd=proj, capture_output=True, text=True)
    if r.returncode != 0 or not hi.exists():
        raise SystemExit("high-rate render failed:\n" + (r.stdout + r.stderr)[-800:])
    t_render = time.time() - t0
    open_n = max(1, round(samples * shutter / 360.0))          # sub-frames inside the shutter opening
    t1 = time.time()
    # the shutter is CENTRED on the frame time: output frame n averages the sub-frames just before and at n x samples (the last `open_n` ones ending there), so a blurred
    # frame sits within half a sub-frame (about 4 ms at 30 fps) of its real time instead of leading it by half a shutter
    vf = f"tmix=frames={open_n}:weights='{' '.join(['1'] * open_n)}',select='eq(mod(n\\,{samples})\\,0)',setpts=N/({fps}*TB)"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(hi), "-vf", vf, "-r", str(fps), "-map", "0:v", "-map", "0:a?", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("blend failed:\n" + r.stderr[-800:])
    hi.unlink(missing_ok=True)
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration,r_frame_rate", "-of", "json", str(out)], capture_output=True, text=True)
    st = json.loads(p.stdout)["streams"]
    v = next(s for s in st if s["codec_type"] == "video")
    return {"out": str(out), "size": f"{v['width']}x{v['height']}", "fps": v["r_frame_rate"], "duration": round(float(v["duration"]), 2), "audio": any(s["codec_type"] == "audio" for s in st),
            "samples": samples, "shutter": shutter, "render_s": round(t_render, 1), "blend_s": round(time.time() - t1, 1), "mb": round(out.stat().st_size / 1e6, 1)}


def sharpness_ratio(sharp: Path, blurred: Path, fps: int = 30) -> tuple[float, int]:
    """Mean ratio of edge energy (blurred / sharp) over the frames where the picture moves most, and how many frames were compared. Below 1 means blur is present."""
    import cv2
    import numpy as np
    a, b = cv2.VideoCapture(str(sharp)), cv2.VideoCapture(str(blurred))
    prev, rows = None, []
    while True:
        ok1, f1 = a.read()
        ok2, f2 = b.read()
        if not (ok1 and ok2):
            break
        g1 = cv2.cvtColor(f1, cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(f2, cv2.COLOR_BGR2GRAY)
        move = float(np.abs(g1.astype(np.float32) - prev).mean()) if prev is not None else 0.0
        rows.append((move, float(cv2.Laplacian(g1, cv2.CV_64F).var()), float(cv2.Laplacian(g2, cv2.CV_64F).var())))
        prev = g1.astype(np.float32)
    rows.sort(reverse=True)
    top = [r for r in rows[: max(5, len(rows) // 10)] if r[1] > 1]
    return (float(np.mean([r[2] / r[1] for r in top])) if top else 1.0), len(top)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--shutter", type=float, default=180.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--out")
    ap.add_argument("--quality", default="looks")
    a = ap.parse_args()
    proj = ROOT / "projects" / a.slug
    out = proj / "renders" / f"{a.out or a.slug + '-blur'}.mp4"
    out.parent.mkdir(exist_ok=True)
    info = render_blur(proj, out, a.samples, a.shutter, a.fps, a.quality)
    print(f"[blur] {info['out']}: {info['size']} {info['fps']} fps {info['duration']}s audio={info['audio']} ({info['samples']} samples, {info['shutter']:g} degree shutter; "
          f"render {info['render_s']}s + blend {info['blend_s']}s, {info['mb']} MB)")
    sharp = proj / "renders" / f"{a.slug}.mp4"
    if sharp.exists():
        ratio, n = sharpness_ratio(sharp, out, a.fps)
        print(f"[blur] edge energy on the {n} fastest-moving frames: {ratio:.2f} of the sharp render (below 1.00 means the blur is doing something)")
    print(f"[blur] check it: python scripts/verify_render.py projects/{a.slug} {out}")
    if out.name == f"{a.slug}-blur.mp4":
        from publish_output import publish
        publish(a.slug)


if __name__ == "__main__":
    main()
