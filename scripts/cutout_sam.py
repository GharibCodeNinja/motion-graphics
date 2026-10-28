"""Cut a subject out of a picture with SAM 2 (Meta's Segment Anything 2): for photos GrabCut cannot do (busy backgrounds, hair, glass, a subject the colour of the wall).

    python scripts/cutout_sam.py <photo> <out.png> [--points "x,y,1;x,y,0"] [--model facebook/sam2.1-hiera-tiny] [--allow-download]
    python scripts/cutout.py <photo> <out.png> --engine sam|auto        (the same, from the usual tool; auto = SAM 2 if it can run, else GrabCut)

NOT TESTED ON THIS MACHINE when it was written: it needs PyTorch and transformers (`.venv/bin/pip install torch transformers`, several hundred MB) and a model download from Hugging Face
(156 MB tiny, 323 MB base-plus, 898 MB large). The method follows the single-frame use of `Sam2VideoModel` shown in the Barty-Bart/motion-graphics `object-separation` skill (a picture is a
one-frame video). What IS tested: the click-point choice, the fallback to GrabCut, the messages when torch or the model is missing (selftest_media). Look at the result, always.

Click points: --points "x,y,1;x,y,0" in picture pixels (1 = this is the subject, 0 = this is not). Without it, points come from a quick GrabCut pass: a positive point at the centre of the
subject's thickest part, one or two more inside it, and negative points on the background far from the subject. The model is never downloaded without --allow-download (the user decides).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

MODELS = {"cuda-large": "facebook/sam2.1-hiera-large", "base": "facebook/sam2.1-hiera-base-plus", "tiny": "facebook/sam2.1-hiera-tiny"}
SIZES = {"facebook/sam2.1-hiera-large": "898 MB", "facebook/sam2.1-hiera-base-plus": "323 MB", "facebook/sam2.1-hiera-tiny": "156 MB"}


class SamUnavailable(Exception):
    """SAM 2 cannot run here; the message says why and what to do."""


def pick_points(img: np.ndarray, mask: np.ndarray | None = None) -> tuple[list[list[int]], list[int]]:
    """Click points from a rough subject mask (GrabCut when none is given): positives inside the subject, negatives on background far from it."""
    if mask is None:
        from cutout import cutout
        mask = cutout(img, feather=0)[:, :, 3] > 127
    mask = mask.astype(np.uint8)
    h, w = mask.shape
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    y, x = np.unravel_index(int(np.argmax(dist)), dist.shape)
    pts, lbl = [[int(x), int(y)]], [1]
    for dy, dx in ((-0.5, 0), (0.5, 0)):                               # two more inside the subject, above and below the first, kept only if they fall inside it
        r = dist[y, x]
        px, py = int(x + dx * r), int(y + dy * r)
        if 0 <= py < h and 0 <= px < w and mask[py, px] and dist[py, px] > 0.4 * r:
            pts.append([px, py]); lbl.append(1)
    far = cv2.distanceTransform(1 - mask, cv2.DIST_L2, 5)
    for fx, fy in ((0.06, 0.06), (0.94, 0.06), (0.06, 0.94), (0.94, 0.94)):
        px, py = int(fx * w), int(fy * h)
        if not mask[py, px] and far[py, px] > 0.04 * min(h, w):
            pts.append([px, py]); lbl.append(0)
            if lbl.count(0) >= 2:
                break
    return pts, lbl


def parse_points(s: str) -> tuple[list[list[int]], list[int]]:
    pts, lbl = [], []
    for part in s.split(";"):
        v = [int(float(x)) for x in part.split(",")]
        if len(v) != 3 or v[2] not in (0, 1):
            raise SystemExit('--points must look like "x,y,1;x,y,0" (1 = subject, 0 = not the subject)')
        pts.append(v[:2]); lbl.append(v[2])
    if 1 not in lbl:
        raise SystemExit("--points needs at least one point on the subject (label 1)")
    return pts, lbl


def model_cached(model: str) -> bool:
    import os
    root = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub" / ("models--" + model.replace("/", "--"))
    return root.exists() and any(root.rglob("*.safetensors"))


def load_torch():
    try:
        import torch  # noqa: F401
        from transformers import Sam2VideoModel, Sam2VideoProcessor  # noqa: F401
    except ImportError as e:
        raise SamUnavailable(f"SAM 2 needs PyTorch and a recent transformers ({e.name} is missing): `.venv/bin/pip install torch transformers` (several hundred MB; your call)")
    except Exception as e:                                             # an old transformers without Sam2
        raise SamUnavailable(f"transformers cannot load SAM 2 ({type(e).__name__}: {str(e)[:120]}): update it with `.venv/bin/pip install -U transformers`")


def segment(img: np.ndarray, pts: list[list[int]], lbl: list[int], model_id: str | None = None, allow_download: bool = False, feather: float = 1.5) -> np.ndarray:
    load_torch()
    import torch
    from transformers import Sam2VideoModel, Sam2VideoProcessor
    if torch.cuda.is_available():
        gb = torch.cuda.get_device_properties(0).total_memory / 1e9
        dev, auto = "cuda", MODELS["cuda-large"] if gb >= 12 else MODELS["base"]
    elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        dev, auto = "mps", MODELS["base"]
    else:
        dev, auto = "cpu", MODELS["tiny"]
    model_id = model_id or auto
    if not model_cached(model_id) and not allow_download:
        raise SamUnavailable(f"the model {model_id} ({SIZES.get(model_id, 'a few hundred MB')}) is not downloaded yet; run again with --allow-download to fetch it from Hugging Face (or tell Claude to)")
    h, w = img.shape[:2]
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    model = Sam2VideoModel.from_pretrained(model_id).to(dev).eval()
    proc = Sam2VideoProcessor.from_pretrained(model_id)
    s = proc.init_video_session(video=[rgb], inference_device=dev, video_storage_device="cpu", inference_state_device="cpu", dtype=torch.float32)
    proc.add_inputs_to_inference_session(inference_session=s, frame_idx=0, obj_ids=1, input_points=[[pts]], input_labels=[[lbl]])
    with torch.inference_mode():
        model(inference_session=s, frame_idx=0)
        mask = None
        for o in model.propagate_in_video_iterator(s, start_frame_idx=0):
            m = proc.post_process_masks([o.pred_masks], original_sizes=[[h, w]], binarize=True)[0]
            mask = m.squeeze().cpu().numpy().astype(bool)
            break
    if mask is None:
        raise SamUnavailable("SAM 2 returned no mask")
    alpha = mask.astype(np.uint8) * 255
    if feather > 0:
        alpha = cv2.GaussianBlur(alpha, (0, 0), feather)
    out = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    out[:, :, 3] = alpha
    return out


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("out")
    ap.add_argument("--points")
    ap.add_argument("--model")
    ap.add_argument("--allow-download", action="store_true")
    a = ap.parse_args()
    img = cv2.imread(a.photo)
    if img is None:
        raise SystemExit(f"cannot read {a.photo}")
    pts, lbl = parse_points(a.points) if a.points else pick_points(img)
    print(f"[cutout-sam] click points {list(zip(map(tuple, pts), lbl))}")
    try:
        out = segment(img, pts, lbl, a.model, a.allow_download)
    except SamUnavailable as e:
        raise SystemExit(f"[cutout-sam] {e}")
    cv2.imwrite(a.out, out)
    print(f"[cutout-sam] {a.out}: subject covers {float((out[:, :, 3] > 127).mean()) * 100:.0f}% of the picture")


if __name__ == "__main__":
    main()
