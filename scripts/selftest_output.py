"""Test of the output folder: output/<slug>/ per project, versions kept, text tracked and media ignored by git.

    python scripts/selftest_output.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def make_video(path: Path, freq: int, color: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={color}:s=360x640:d=2:r=30", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)], check=True)


def main() -> None:
    from publish_output import publish
    slug = "_selftest-output"
    proj, out = ROOT / "projects" / slug, ROOT / "output" / slug
    for d in (proj, out):
        shutil.rmtree(d, ignore_errors=True)
    try:
        (proj / "sound").mkdir(parents=True)
        (proj / "project.json").write_text(json.dumps({"slug": slug, "title": "Output test", "format": "9:16", "script_version": 2, "stage": "render"}))
        (proj / "script.md").write_text("# script\n")
        (proj / "sound" / "SOUND.md").write_text("# sound\n")
        (proj / "sound" / "CREDITS.txt").write_text("credits\n")
        make_video(proj / "renders" / f"{slug}.mp4", 440, "red")
        make_video(proj / "renders" / f"{slug}-blur.mp4", 440, "red")
        make_video(proj / "renders" / "sharp.mp4", 440, "blue")                       # a test render that is not a deliverable
        publish(slug, quiet=True)
        check("the project has its own folder under output/", out.is_dir())
        names = {p.name for p in out.iterdir()}
        check("the final video, the blur version, poster, delivery.json and README are there", {f"{slug}.mp4", f"{slug}-blur.mp4", "poster.jpg", "delivery.json", "README.md"} <= names, str(sorted(names)))
        check("a render that is not a deliverable is left out", "sharp.mp4" not in names)
        check("supporting documents are copied", {"script.md", "SOUND.md", "CREDITS.txt"} <= names)
        meta = json.loads((out / "delivery.json").read_text())
        v = next(v for v in meta["videos"] if v["kind"] == "final")
        check("delivery.json records size, length and the loudness measured on the file", v["size"] == "360x640" and abs(v["duration_s"] - 2) < 0.2 and "lufs" in v and "true_peak_dbfs" in v, json.dumps(v)[:140])
        check("delivery.json records the script version and title", meta["script_version"] == 2 and meta["title"] == "Output test")
        # a changed render keeps the old one
        make_video(proj / "renders" / f"{slug}.mp4", 880, "green")
        publish(slug, quiet=True)
        prev = list((out / "previous").glob(f"{slug}.*.mp4"))
        check("a changed render moves the old file to previous/ with its date", len(prev) == 1, str([p.name for p in prev]))
        publish(slug, quiet=True)
        check("publishing again without changes adds nothing to previous/", len(list((out / "previous").glob("*.mp4"))) == 1)
        # the compare page: earlier version of the MAIN video against now (a stale blur render must not be picked)
        cmp_ = out / "compare.html"
        page = cmp_.read_text() if cmp_.exists() else ""
        check("a compare page is written when an earlier version exists", cmp_.exists() and "compare.html" in json.loads((out / "delivery.json").read_text())["documents"])
        check("it compares the earlier main version with the current one, in three views",
              f'src="previous/{prev[0].name}"' in page and f'src="{slug}.mp4"' in page and all(m in page for m in ('data-mode="side"', 'data-mode="stack"', 'data-mode="wipe"')))
        mjs = out / "drive.mjs"
        mjs.write_text(f"""import {{ launch }} from '{(ROOT / "scripts" / "_browser.mjs").as_posix()}';
const b = await launch(); const p = await b.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
await p.goto('file://{cmp_.as_posix()}'); await new Promise((r) => setTimeout(r, 1200));
await p.click('[data-mode=wipe]'); await p.click('[data-mode=stack]'); await p.click('[data-snd=b]');
console.log(JSON.stringify({{ errs, videos: (await p.$$('video')).length, pressed: await p.evaluate(() => document.querySelector('[data-snd=b]').getAttribute('aria-pressed')) }})); await b.close();""")
        r = subprocess.run(["node", str(mjs)], capture_output=True, text=True)
        mjs.unlink()
        try:
            res = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            res = {"errs": [r.stderr[-150:]], "videos": 0, "pressed": None}
        check("the page runs in a browser without errors, with four players and working controls", not res["errs"] and res["videos"] == 4 and res["pressed"] == "true", json.dumps(res)[:150])
        # git: media ignored, text tracked
        ign = lambda p: subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", p]).returncode == 0
        check("output videos are git-ignored", ign("output/some-project/some-project.mp4") and ign("output/some-project/poster.jpg"))
        check("the text files of a real project are not git-ignored", not ign("output/some-project/delivery.json") and not ign("output/some-project/README.md") and not ign("output/README.md"))
        check("test projects (a leading underscore) are ignored entirely", ign(f"output/{slug}/delivery.json"))
        # nothing rendered
        try:
            shutil.rmtree(proj / "renders")
            publish(slug, quiet=True)
            check("publishing a project with no render is refused with a message", False, "it published")
        except SystemExit as e:
            check("publishing a project with no render is refused with a message", "nothing to publish" in str(e))
    finally:
        for d in (proj, out):
            shutil.rmtree(d, ignore_errors=True)
    print(f"[output] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
