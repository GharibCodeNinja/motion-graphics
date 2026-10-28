"""Self-test of footage mode (scripts/broll_inspect.py, scripts/broll.py) on a synthetic 9:16 clip: a moving 'speaker' blob, a letterboxed stretch, a tone and a subtitle file.

    python scripts/selftest_broll.py

Checks: the inspector finds the layout change, the words and their timing; the planner places clips on the words, puts a panel where the speaker is not, and refuses a panel on the
speaker, overlapping clips, a word that is not said and an unapproved build; a built preview has the graphic where the plan says and leaves everything else (before the clip, the speaker's
box during it) as shot; the footage's audio is carried over unchanged; the panel clip is a MOV with a transparent background; TIMING.md lists the clips. Faces on real people are NOT tested here:
there is no face footage in the repository, only the hand-given keep-clear box.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
import broll  # noqa: E402
import broll_inspect  # noqa: E402

failures: list[str] = []
P = ROOT / "projects" / "_selftest_broll"
B = P / "broll"
W, H, FPS, DUR = 720, 1280, 30, 12.0
SPEAKER = [210, 700, 510, 1130]          # x0, y0, x1, y1 of the blob in the source


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def make_source() -> Path:
    raw = P / "raw.mp4"
    vw = cv2.VideoWriter(str(raw), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    rng = np.random.default_rng(3)
    for i in range(int(DUR * FPS)):
        t = i / FPS
        fr = np.full((H, W, 3), (70, 55, 40), np.uint8)
        fr[:] = (fr + rng.integers(0, 14, fr.shape, dtype=np.uint8)).clip(0, 255)
        cv2.rectangle(fr, (0, 820), (W, H), (40, 60, 90), -1)
        cx, cy = (SPEAKER[0] + SPEAKER[2]) // 2 + int(6 * np.sin(t * 2)), (SPEAKER[1] + SPEAKER[3]) // 2
        cv2.ellipse(fr, (cx, cy), ((SPEAKER[2] - SPEAKER[0]) // 2 - 10, (SPEAKER[3] - SPEAKER[1]) // 2 - 10), 0, 0, 360, (150, 170, 220), -1)
        if 6 <= t < 9:                           # a letterboxed stretch
            fr[:260] = 0
            fr[H - 260:] = 0
        vw.write(fr)
    vw.release()
    src = P / "footage.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-f", "lavfi", "-i", f"sine=frequency=220:duration={DUR}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)
    raw.unlink()
    (P / "footage.srt").write_text("1\n00:00:00,500 --> 00:00:03,500\nWe grew two hundred percent this year\n\n2\n00:00:04,000 --> 00:00:07,000\nand it all started with one workshop\n\n3\n00:00:08,000 --> 00:00:11,500\nbook yours before the end of the month\n")
    return src


def frame(video: Path, t: float) -> np.ndarray:
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000 + 5)
    ok, fr = cap.read()
    cap.release()
    return fr


def diff(a: np.ndarray, b: np.ndarray, box: list[int] | None = None) -> float:
    if box:
        a, b = a[box[1]:box[3], box[0]:box[2]], b[box[1]:box[3], box[0]:box[2]]
    return float(np.abs(a.astype(int) - b.astype(int)).mean())


def audio_md5(p: Path) -> str:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:a", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True)
    return r.stdout.strip()


def main() -> None:
    shutil.rmtree(P, ignore_errors=True)
    B.mkdir(parents=True)
    src = make_source()
    # --- inspect
    ins = broll_inspect.inspect(src, SPEAKER, P / "footage.srt")
    check("inspect: size, fps, duration and audio", (ins["w"], ins["h"], round(ins["fps"]), round(ins["duration"])) == (W, H, FPS, 12) and ins["has_audio"])
    lay = [(s["layout"], s["t0"], s["t1"]) for s in ins["sections"]]
    check("inspect: finds the letterboxed stretch (6 to 9 s)", [l[0] for l in lay] == ["full", "bars", "full"] and abs(lay[1][1] - 6) <= 1 and abs(lay[1][2] - 9) <= 1, str(lay))
    pw = next(w for w in ins["words"] if w["w"] == "percent")
    check("inspect: the word 'percent' is inside its cue, late in it", 0.5 < pw["t0"] < 3.5 and pw["t0"] > 2.0, f"{pw['t0']:.2f} s")
    nf = broll_inspect.inspect(src, None, None)
    check("inspect without a given box says honestly whether faces can be searched for", isinstance(nf["keep_clear"], list) and ("Haar" in nf["notes"][0] or "cannot find faces" in nf["notes"][0]) and nf["speaker_known"] == (not "cannot find" in nf["notes"][0]), nf["notes"][0][:90])
    _, e0 = broll.place({"clips": [{"id": "x", "at": 1, "dur": 3, "kind": "panel", "component": "statement"}]}, {**nf, "words": ins["words"]})
    check("plan: with the speaker unknown, 'auto' is refused", nf["speaker_known"] or any("position is unknown" in x for x in e0), "; ".join(e0)[:100])
    (B / "inspect.json").write_text(json.dumps(ins))
    # --- plan
    good = {"source": str(src), "language": "en", "direction": "ltr", "treatment": {"primary": "dark-glow-glass-ui-voiceover-promo"}, "approved": False,
            "clips": [{"id": "stat", "on_word": "percent", "dur": 3.0, "kind": "panel", "component": "stat_reveal", "bg": "dark", "params": {"value": "200%", "label": "test figure"}, "region": "auto",
                       "why": "the speaker says the number"},
                      {"id": "cta", "on_word": "yours", "lead": 0.2, "dur": 2.6, "kind": "full", "component": "statement", "bg": "dark", "params": {"lines": ["Book", "yours"]}, "why": "the call to action"}]}
    (B / "plan.json").write_text(json.dumps(good))
    clips, errs = broll.place(good, ins)
    check("plan: valid plan has no problems", not errs, "; ".join(errs))
    st = next(c for c in clips if c["id"] == "stat")
    check("plan: the clip starts just before the word", abs(st["at"] - (pw["t0"] - 0.1)) < 1e-3, f"{st['at']:.2f}")
    r = st["region"]
    check("plan: the auto region is clear of the speaker", r[3] <= SPEAKER[1] or r[1] >= SPEAKER[3], f"{r} against {SPEAKER}")
    check("plan: the region is inside the Reels safe area", r[1] >= H * 0.13 and r[3] <= H * 0.78, str(r))

    def bad(mut, needle, name):
        p = json.loads(json.dumps(good))
        mut(p)
        _, e = broll.place(p, ins)
        check(name, any(needle in x for x in e), "; ".join(e)[:140])
    bad(lambda p: p["clips"][0].update(region=[100, 800, 600, 1000]), "covers the speaker", "plan: a panel on the speaker is refused")
    bad(lambda p: p["clips"][1].update(on_word="percent", lead=0.0), "overlap", "plan: overlapping clips are refused")
    bad(lambda p: p["clips"][0].update(on_word="banana"), "not in the transcript", "plan: a word that is not said is refused")
    bad(lambda p: p["clips"][0].update(dur=0.8), "a panel lasts", "plan: a panel that is too short is refused")
    bad(lambda p: p["clips"][1].update(at=11.5, on_word=None) or p["clips"][1].pop("on_word"), "footage is", "plan: a clip past the end of the footage is refused")
    bad(lambda p: p["clips"][1].update(id="stat"), "used twice", "plan: duplicate ids are refused")
    check("check: writes plan_review.md with the spoken words", broll.cmd_check(B) == 0 and "percent" in (B / "plan_review.md").read_text().lower())
    check("build: an unapproved plan is not built", broll.cmd_build(B, False) == 1 and not (B / "preview.mp4").exists())
    # --- build (draft), then approved
    check("build --draft renders", broll.cmd_build(B, True) == 0 and (B / "preview.draft.mp4").exists())
    mov = B / "clips" / "stat.mov"
    pf = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt,codec_name", "-of", "csv=p=0", str(mov)], capture_output=True, text=True).stdout.strip()
    check("the panel clip is a MOV with an alpha channel", "prores" in pf and ("a" in pf.split(",")[-1][3:] or "yuva" in pf or "argb" in pf), pf)
    ap = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.2", "-i", str(mov), "-frames:v", "1", "-vf", "format=rgba,alphaextract", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    alpha = np.frombuffer(ap.stdout, np.uint8)
    check("the panel clip is transparent outside the graphic (alpha 0 for most pixels)", len(alpha) > 0 and (alpha < 8).mean() > 0.5, f"{(alpha < 8).mean():.2f} of pixels")
    pv = B / "preview.draft.mp4"
    t_in, t_out = st["at"], st["end"]
    check("preview: before the clip the picture is as shot", diff(frame(pv, 0.6), frame(src, 0.6)) < 4.0, f"{diff(frame(pv, 0.6), frame(src, 0.6)):.2f}")
    mid = (t_in + t_out) / 2 + 0.3
    inside = diff(frame(pv, mid), frame(src, mid), [r[0], r[1], r[2], r[3]])
    check("preview: the graphic is in its region during the clip", inside > 12.0, f"{inside:.1f}")
    keep = diff(frame(pv, mid), frame(src, mid), SPEAKER)
    check("preview: the speaker's box is untouched during the clip", keep < 4.0, f"{keep:.2f}")
    check("preview: the footage's audio is carried over bit for bit", audio_md5(pv) == audio_md5(src))
    full = next(c for c in clips if c["id"] == "cta")
    fm = (full["at"] + full["end"]) / 2
    check("preview: a cutaway replaces the whole picture", diff(frame(pv, fm), frame(src, fm)) > 15.0, f"{diff(frame(pv, fm), frame(src, fm)):.1f}")
    # approved build
    good["approved"] = True
    (B / "plan.json").write_text(json.dumps(good))
    check("build (approved) renders the final preview", broll.cmd_build(B, False) == 0 and (B / "preview.mp4").exists())
    tm = (B / "TIMING.md").read_text()
    check("TIMING.md lists both clips with files and timecodes", "stat.mov" in tm and "cta.mp4" in tm and "00:0" in tm)
    # a region too small for the component is caught by the frame QA before anything is rendered
    tiny = dict(good["clips"][0], id="tiny", region=[100, 200, 620, 330])
    ci, _ = broll.place({**good, "clips": [tiny]}, ins)
    try:
        broll.render_clip(B, good, ins, ci[0], 30)
        check("a region too small for the component is refused by the frame QA", False, "it rendered")
    except SystemExit as e:
        check("a region too small for the component is refused by the frame QA", "outside the region" in str(e), str(e)[:100])
    # the before/after page
    shutil.rmtree(ROOT / "output" / "_selftest_broll", ignore_errors=True)
    check("compare: writes a before/after page", broll.cmd_compare(B) == 0 and (ROOT / "output" / "_selftest_broll" / "compare-footage.html").exists())
    shutil.rmtree(ROOT / "output" / "_selftest_broll", ignore_errors=True)
    print(f"[broll] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
