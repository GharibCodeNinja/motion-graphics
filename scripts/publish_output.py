"""Collect a project's finished deliverables into output/<slug>/, one folder per project.

    python scripts/publish_output.py <slug>

output/<slug>/
  <slug>.mp4                 the final render (and <slug>-blur.mp4 with motion blur, <slug>--<variant>.mp4 for variants the client asked for)
  poster.jpg                 a frame from the middle of the video, for a thumbnail
  delivery.json              what the delivery is: title, format, size, duration, treatment, music, and for every video its loudness and peak
  README.md                  a human index of the folder
  compare.html               a synced before/after player (earlier version against now, or sharp against motion blur), when there is something to compare
  script.md, style_choice.json, treatment.json, animatic.html, animatic_contact_sheet.jpg, SOUND.md, CREDITS.txt, delivery_note.md
                             the supporting documents, copied when they exist (the animatic and SOUND.md come from their own steps)
  previous/                  earlier versions of a video: when a render changes, the old file moves here with its date instead of being overwritten

It is idempotent and runs by itself after every render (render_variants.py), every motion-blur render, and the sound report, so output/ is always current. Videos are not
committed to git (output/**/*.mp4 is git-ignored, like every other render); the small text files are. Projects whose name starts with _ are test projects.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
DOCS = {"script.md": "script.md", "style_choice.json": "style_choice.json", "treatment.json": "treatment.json", "delivery_note.md": "delivery_note.md",
        "animatic/animatic.html": "animatic.html", "animatic/contact_sheet.jpg": "animatic_contact_sheet.jpg", "sound/SOUND.md": "SOUND.md", "sound/CREDITS.txt": "CREDITS.txt"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,duration", "-of", "json", str(path)], capture_output=True, text=True)
    st = json.loads(r.stdout or '{"streams": []}')["streams"]
    v = next((s for s in st if s["codec_type"] == "video"), {})
    num, den = (v.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
    return {"size": f"{v.get('width')}x{v.get('height')}", "fps": round(float(num) / max(float(den), 1), 2), "duration_s": round(float(v.get("duration", 0) or 0), 2), "audio": any(s["codec_type"] == "audio" for s in st)}


def deliverables(slug: str, renders: Path) -> list[tuple[Path, str]]:
    """The renders that are deliverables of this project: <slug>.mp4, <slug>-blur.mp4, <slug>--<variant>.mp4. (path, kind). Older numbered versions go to previous/."""
    out = []
    for p in sorted(renders.glob("*.mp4")):
        if p.name == f"{slug}.mp4":
            out.append((p, "final"))
        elif p.name == f"{slug}-blur.mp4":
            out.append((p, "motion blur"))
        elif re.fullmatch(re.escape(slug) + r"--[\w-]+\.mp4", p.name):
            out.append((p, "variant"))
    return out


def poster(video: Path, dest: Path) -> None:
    try:
        import cv2
        cap = cv2.VideoCapture(str(video))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * 0.4))
        ok, im = cap.read()
        if ok:
            cv2.imwrite(str(dest), im, [cv2.IMWRITE_JPEG_QUALITY, 88])
    except Exception:
        pass


def publish(slug: str, quiet: bool = False) -> Path:
    proj = ROOT / "projects" / slug
    if not proj.exists():
        raise SystemExit(f"no project {proj}")
    renders = proj / "renders"
    found = deliverables(slug, renders) if renders.exists() else []
    if not found:
        raise SystemExit(f"nothing to publish: {renders} has no {slug}.mp4 (render first: python scripts/render_variants.py {slug})")
    out = OUT / slug
    prev = out / "previous"
    out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT / "scripts"))
    from audio_checks import measure
    videos = []
    for src, kind in found:
        dst = out / src.name
        if dst.exists() and sha(dst) != sha(src):        # a changed render: keep the old one, with its date
            prev.mkdir(exist_ok=True)
            stamp = datetime.datetime.fromtimestamp(dst.stat().st_mtime).strftime("%Y%m%d-%H%M%S")
            shutil.move(str(dst), prev / f"{dst.stem}.{stamp}.mp4")
        if not dst.exists():
            shutil.copy2(src, dst)
        info = probe(dst)
        entry = {"file": dst.name, "kind": kind, "mb": round(dst.stat().st_size / 1e6, 1), "sha256_12": sha(dst)[:12], **info}
        if info["audio"]:
            lufs, tp = measure(dst)
            mlufs, mtp = measure(dst, mono=True)
            entry.update({"lufs": lufs, "true_peak_dbfs": tp, "mono_lufs": mlufs})
        videos.append(entry)
    for old in sorted(renders.glob(f"{slug}.v[0-9]*.mp4")):              # numbered older versions kept by hand
        prev.mkdir(exist_ok=True)
        if not (prev / old.name).exists():
            shutil.copy2(old, prev / old.name)
    main = out / f"{slug}.mp4"
    poster(main if main.exists() else out / found[0][0].name, out / "poster.jpg")
    docs = []
    for rel, name in DOCS.items():
        s = proj / rel
        if s.exists():
            shutil.copy2(s, out / name)
            docs.append(name)
        elif (out / name).exists() and rel.startswith(("animatic", "sound")):
            pass
    try:                                                   # a before/after page when there is an earlier version or a blur render
        from compare_page import write as write_compare
        write_compare(slug)
        docs.append("compare.html")
    except SystemExit:
        pass
    pj = json.loads((proj / "project.json").read_text()) if (proj / "project.json").exists() else {}
    tj = json.loads((proj / "treatment.json").read_text()) if (proj / "treatment.json").exists() else {}
    src_music = json.loads((proj / "track_source.json").read_text()) if (proj / "track_source.json").exists() else None
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip() or None
    meta = {"slug": slug, "title": pj.get("title", slug), "format": pj.get("format"), "script_version": pj.get("script_version"), "stage": pj.get("stage"),
            "treatment": {"id": tj.get("id"), "provenance": tj.get("provenance")} if tj else None,
            "music": ({k: src_music.get(k) for k in ("id", "title", "artist", "licence", "url")} if src_music else None),
            "videos": videos, "documents": docs, "previous_versions": sorted(p.name for p in prev.glob("*.mp4")) if prev.exists() else [],
            "updated": datetime.datetime.now().isoformat(timespec="seconds"), "repo_commit_when_published": commit}
    (out / "delivery.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    rows = "\n".join(f"| `{v['file']}` | {v['kind']} | {v['size']} | {v['duration_s']} s | {v['mb']} MB | " + (f"{v['lufs']:+.1f} LUFS, peak {v['true_peak_dbfs']:+.1f} dBFS" if "lufs" in v else "no audio") + " |" for v in videos)
    readme = (f"# {meta['title']}\n\nProject `{slug}` ({meta['format']}), published {meta['updated']}. The source project is `projects/{slug}/`; this folder holds what is delivered.\n\n"
              f"| video | kind | size | length | file | loudness |\n|---|---|---|---|---|---|\n{rows}\n\n"
              f"Supporting files: {', '.join(f'`{d}`' for d in docs) or 'none yet'}. `delivery.json` has the same facts for a program to read; `previous/` keeps earlier versions of a changed video.\n"
              + ("\nLoudness and peaks are measured on the video file itself. How it sounds is for a person to judge: see `SOUND.md` for the five moments to check.\n" if "SOUND.md" in docs else ""))
    (out / "README.md").write_text(readme)
    if not quiet:
        print(f"[output] output/{slug}/: {', '.join(v['file'] for v in videos)}" + (f" (+{len(meta['previous_versions'])} earlier version(s) in previous/)" if meta["previous_versions"] else "")
              + f"; {len(docs)} supporting file(s), poster.jpg, delivery.json, README.md")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    publish(ap.parse_args().slug)


if __name__ == "__main__":
    main()
