"""The sound record of a delivery: what was measured, what a person should listen to, and where every file came from.

    python scripts/sound_report.py <project-dir> [--video renders/<slug>.mp4] [--use-case "Instagram Reels"] [--refresh-licences]

Writes projects/<slug>/sound/:
  SOUND.md      licence check for the stated use, the music and its key, the beat-grid check against the kick drums, cut-to-beat errors in ms, loudness in stereo and mono and the
                peak after the AAC encode, every cue (time, sound, file, margin over the music), and the FIVE riskiest timestamps for a person to check with headphones
  CREDITS.txt   a paste-ready list of the music and every sound effect used, with licence and source (credit is not required by these licences; the list proves the source)
  checks/       one picture per risky cue: the video frame before and after it and the mix's waveform around it

Claude cannot hear: nothing here says "it sounds good". Exit status 2 when the stated use is not allowed by a licence.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import licences  # noqa: E402
from audio_checks import aac_peak, analyze, measure  # noqa: E402
from common import ROOT  # noqa: E402

HARD = ("cut", "slam", "transition", "drop")


def jload(p: Path, default=None):
    return json.loads(p.read_text()) if p.exists() else default


def waveform_png(wav: Path, t: float, out: Path, frames: list[np.ndarray], marks: list[float], lines: list[str] | None = None) -> None:
    from audio_checks import load_mono
    x = load_mono(wav, max(0.0, t - 0.6), 1.5, 22050)
    w, h = 960, 170
    img = np.full((h, w, 3), 24, np.uint8)
    if len(x):
        cols = np.array_split(np.abs(x), w)
        peak = max(float(np.abs(x).max()), 1e-6)
        for i, c in enumerate(cols):
            v = int(min(1.0, (float(c.max()) if len(c) else 0.0) / peak) * (h / 2 - 6))
            cv2.line(img, (i, h // 2 - v), (i, h // 2 + v), (120, 190, 255), 1)
    x0 = max(0.0, t - 0.6)
    for m in marks:
        px = int((m - x0) / 1.5 * w)
        if 0 <= px < w:
            cv2.line(img, (px, 0), (px, h), (80, 200, 120), 1)
    cv2.line(img, (int((t - x0) / 1.5 * w), 0), (int((t - x0) / 1.5 * w), h), (60, 60, 255), 2)
    cv2.putText(img, f"{t:.2f}s (red = the cue, green = other cues; window -0.6 s to +0.9 s)", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (230, 230, 230), 1)
    top = np.hstack([cv2.resize(f, (int(f.shape[1] * 300 / f.shape[0]), 300)) for f in frames]) if frames else None
    if top is not None:
        pad = w - top.shape[1]
        top = np.hstack([top, np.zeros((300, max(0, pad), 3), np.uint8)])[:, :w]
        for j, ln in enumerate((lines or [])[:9]):         # the cue's description fills the space beside the frames
            cv2.putText(top, ln[:46], (min(top.shape[1] - 10, int(top.shape[1] - pad) + 20) if pad > 300 else 20, 40 + 30 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 230, 230), 1)
        img = np.vstack([top, img])
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), img)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--video")
    ap.add_argument("--use-case")
    ap.add_argument("--refresh-licences", action="store_true")
    a = ap.parse_args()
    proj = Path(a.project)
    audio = jload(proj / "audio.json", {})
    music = audio.get("music")
    src = jload(proj / "track_source.json")
    tl = jload(proj / "timeline.json", {"events": [], "duration_s": 0})
    plan = jload(proj / "sfx_plan.json", {"effects": []})["effects"]
    mixrep = jload(proj / "mix_report.json", {"effects": []})["effects"]
    sb = jload(proj / "storyboard.json", {})
    brief = jload(proj / "brief.json", {}).get("answers", {})
    dur = float(tl.get("duration_s") or audio.get("duration_s") or 0)
    use = a.use_case or brief.get("platform") or ""
    out = proj / "sound"
    (out / "checks").mkdir(parents=True, exist_ok=True)
    mix = proj / "assets" / "audio" / "mix.wav"
    video = Path(a.video) if a.video else None
    notes: list[str] = []
    status = "ok"

    # 1. licences
    if a.refresh_licences:
        licences.refresh()
    lic = licences.check(use)
    lic_lines = []
    for kind, r in lic.items():
        stale = f" (the licence text was read {r['read']}, {r['age_days']} days ago: refresh before an important delivery)" if r.get("age_days", 0) > 30 else ""
        lic_lines.append(f"- **{kind}**: {r['verdict'].upper()}: " + "; ".join(r["why"]) + (f". Licence text read {r['read']}" if r.get("read") else "") + stale)
        if r["verdict"] == "not allowed":
            status = "blocked"
        elif r["verdict"] == "ask" and status == "ok":
            status = "unconfirmed"
    if music and not src:
        lic_lines.append("- **music source unknown**: no `track_source.json` (music_kit.py pick writes it). LICENCE NOT CONFIRMED until you say where the track came from.")
        status = "blocked" if status == "blocked" else "unconfirmed"

    # 2. music, key, grid and kick check
    grid_lines, hard_err = [], []
    key = jload(proj / "sfx_report.json", {}).get("key")
    grid = None
    if music:
        tpath = proj / music["file"]
        start = float(music.get("start", 0))
        coarse = (src or {}).get("drop_file_s") or (start + float(sb.get("grid", {}).get("drop") or 0) if sb.get("grid", {}).get("drop") else None)
        if coarse and tpath.exists():
            try:
                grid = analyze(tpath, float(coarse))
            except Exception as e:      # a drop beyond the first 80 s, or an unreadable file
                grid_lines.append(f"- beat grid not analysed: {type(e).__name__}: {e}")
        else:
            grid_lines.append("- beat grid not analysed: no drop time recorded (track_source.json or the storyboard's grid.drop)")
    if grid:
        kc = grid["kick_check"]
        grid_lines.append(f"- tempo {grid['bpm']} BPM (period {grid['period_s']} s); the pulse after the drop is {grid['pulse_strength_vs_median']}x the median onset energy"
                          + (" (a steady pulse)" if grid["pulse_strength_vs_median"] >= 2 else " (no steady pulse: an ambient or free-time track)"))
        verdict = kc.get("verdict")
        grid_lines.append(f"- kick check (sub-120 Hz onsets against the grid, {kc.get('kicks', 0)} kicks): " + (kc.get("note") or "") + (f" (spread {kc['spread_ms']} ms)" if "spread_ms" in kc else ""))
        if verdict in ("shifted", "off-beat"):
            notes.append(f"the beat grid is {verdict} against the kicks ({kc['shift_ms']:+.0f} ms): picture or sound locked to the grid will sit {abs(kc['shift_ms']):.0f} ms {'early' if kc['shift_ms'] > 0 else 'late'} against what the ear takes as the beat")
        if grid["pulse_strength_vs_median"] >= 2:
            st = float(music.get("start", 0))
            per = grid["period_s"]
            drop_v = grid["drop_file_s"] - st
            kp = kc.get("kick_period_s") or per
            # after the drop: the kicks' own line (fitted through their onsets); before it: the build-up's pulse
            post = np.array([drop_v + (kc.get("offset_at_anchor_ms", 0) or 0) / 1000 + k * kp for k in range(-2, 140)])
            pre_off = grid.get("pre_pulse_file_s")
            pre_lines = np.array([(pre_off - st) + k * per for k in range(-40, 80)]) if pre_off is not None else post
            for e in tl["events"]:
                if e.get("kind") in HARD:
                    lines = post if e["t"] >= drop_v - 0.05 else pre_lines
                    err = float(np.min(np.abs(lines - e["t"]))) * 1000
                    hard_err.append((e["t"], e["kind"], min(err, per * 500)))
            if hard_err:
                errs = [x[2] for x in hard_err]
                grid_lines.append(f"- cut-to-beat error of {len(hard_err)} hard cuts (cut, slam, transition, drop): median {np.median(errs):.0f} ms, worst {max(errs):.0f} ms at {max(hard_err, key=lambda x: x[2])[0]:.2f} s")
        else:
            grid_lines.append("- cut-to-beat errors not reported: with no steady pulse the effects follow the picture, not a beat grid")

    # 3. loudness
    target = video if video and video.exists() else mix
    loud_lines = []
    if target.exists():
        l, tp = measure(target)
        ml, mtp = measure(target, mono=True)
        loud_lines.append(f"- {target.name}: {l:+.1f} LUFS integrated, true peak {tp:+.1f} dBFS; mono downmix {ml:+.1f} LUFS ({ml - l:+.1f} against stereo), true peak {mtp:+.1f} dBFS")
        if mix.exists():
            ap_ = aac_peak(mix)
            loud_lines.append(f"- true peak of the mix file after an AAC encode at the renderer's 192 kbit/s: {ap_:+.1f} dBFS (the file alone: {measure(mix)[1]:+.1f})")
            if ap_ > -1.0:
                notes.append(f"the peak after encoding is {ap_:+.1f} dBFS: re-run mixdown.py (it lowers its limiter until the encoded peak has headroom)")
        if ml - l < -3.0:
            notes.append(f"the mono downmix is {l - ml:.1f} LU quieter than stereo: check for out-of-phase material")
    else:
        loud_lines.append("- no rendered video or mix file to measure")

    # 4. cues and risk
    by_event: dict = {}
    for e in plan:
        by_event.setdefault(e["event"] if "event" in e else (round(e["t"], 3), e["kind"]), []).append(e)     # plans from before slots existed are grouped by time and kind
    margin = {(round(r["t"], 3), r["kind"]): r["added_db"] - r["needed_db"] for r in mixrep if not r.get("layer")}
    herr = {round(t, 3): err for t, _, err in hard_err}
    rows = []
    for ei, layers in sorted(by_event.items(), key=lambda kv: min(x["t"] for x in kv[1])):
        m = layers[0]
        t = float(m["t"])
        ev = next((e for e in tl["events"] if abs(e["t"] - t) < 1e-6 and e.get("kind") == m["kind"]), {})
        risk, why = 0.0, []
        if round(t, 3) in herr and herr[round(t, 3)] > 15:
            risk += min(1.5, herr[round(t, 3)] / 40)
            why.append(f"beat sync ({herr[round(t, 3)]:.0f} ms)")
        if m["kind"] in ("type", "riser") or (m.get("t_end") and m["t_end"] - t > 1.0):
            risk += 0.6
            why.append("long sound")
        if m["kind"] in ("drop", "slam") and int(ev.get("intensity", 2)) >= 3 or m.get("sound") in ("hit_l", "chime_big", "drop"):
            risk += 0.3
            why.append("the biggest moment")
        mg = margin.get((round(t, 3), m["kind"]))
        if mg is not None and mg < 1.5:
            risk += 0.6
            why.append(f"only {mg:+.1f} dB over the music")
        if ev.get("note") is not None:
            risk += 0.2
            why.append("pitched to the key")
        rows.append({"t": t, "kind": m["kind"], "label": m.get("label") or "", "sound": m.get("sound", ""), "files": [f"{x['title']} (#{x['sfx_id']})" for x in layers],
                     "margin": mg, "risk": risk, "why": why})
    top: list[dict] = []
    for r in sorted(rows, key=lambda r: -r["risk"]):
        if r["risk"] > 0 and all(abs(r["t"] - o["t"]) >= 0.6 for o in top):
            top.append(r)
        if len(top) == 5:
            break
    for r in rows:                                  # fill up to five with the loudest moments if fewer than five are risky
        if len(top) < 5 and all(abs(r["t"] - o["t"]) >= 0.6 for o in top) and r["kind"] in ("slam", "drop", "notify", "transition"):
            top.append({**r, "why": r["why"] or ["a key moment"]})
    top.sort(key=lambda r: r["t"])
    cap = cv2.VideoCapture(str(video)) if video and video.exists() else None
    fps = cap.get(cv2.CAP_PROP_FPS) if cap else 0
    marks = [r["t"] for r in rows]
    proofs = []
    for i, r in enumerate(top, 1):
        frames = []
        if cap:
            for tt in (r["t"] - 0.1, r["t"] + 0.25):
                cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(round(tt * fps))))
                ok, im = cap.read()
                if ok:
                    frames.append(im)
        p = out / "checks" / f"cue-{i:02d}-{r['t']:.2f}s.png"
        if mix.exists():
            waveform_png(mix, r["t"], p, frames, marks, [f"{r['t']:.2f}s  {r['kind']}", f"on screen: {str(r['label'])[:30]}", f"sound: {r['sound']}", *[f"- {f}" for f in r["files"][:4]],
                                                       *( [f"margin over music: {r['margin']:+.1f} dB"] if r["margin"] is not None else []), f"why: {', '.join(r['why'])[:40]}"])
            proofs.append(p.name)

    # 5. write
    key_txt = key or "not measured (run sfx_plan.py)"
    md = [f"# SOUND.md: {proj.name}", "", "Generated by `scripts/sound_report.py`. Claude cannot hear, so everything below is measured; the five timestamps at the end are for a person with headphones.", "",
          "## Licence check", f"Stated use: **{use or 'not stated'}**" + ("" if use else " (pass --use-case, or set platform in the brief)"), ""] + lic_lines + [
          "", "Licence limits are read from `music/licences.json` (the text of mixkit.co/license as read on the date shown). Mixkit's User Terms add limits that are not read here.", "",
          "## Music", (f"- {src['title']} by {src['artist']} (Mixkit track #{src['id']}), {src['licence']}: {src['url']}" if src else "- (no music, or its source is not recorded)"),
          f"- key of the segment used: {key_txt}", "", "## Beat grid and cut-to-beat"] + (grid_lines or ["- no music"]) + ["", "## Loudness"] + loud_lines + ["", "## Cues", "| time | kind | on screen | sound | files | margin over music |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['t']:.2f}s | {r['kind']} | {str(r['label'])[:28]} | {r['sound']} | {'; '.join(r['files'])[:70]} | {'' if r['margin'] is None else format(r['margin'], '+.1f') + ' dB'} |")
    md += ["", "## Check these five with headphones", ""]
    for i, r in enumerate(top, 1):
        md.append(f"{i}. **{r['t']:.2f}s** ({r['kind']}{', ' + str(r['label'])[:24] if r['label'] else ''}): {', '.join(r['why']) or 'a key moment'}" + (f" (picture: checks/{proofs[i - 1]})" if i - 1 < len(proofs) else ""))
    if notes:
        md += ["", "## Open notes"] + [f"- {n}" for n in notes]
    (out / "SOUND.md").write_text("\n".join(md) + "\n")
    used = {}
    for e in plan:
        used[str(e["sfx_id"])] = e["title"]
    cr = ["CREDITS (generated by scripts/sound_report.py)", "These licences do not require credit; this list records where every file came from.", ""]
    cr.append("Music: " + (f"\"{src['title']}\" by {src['artist']}, {src['licence']}, {src['url']}" if src else "source not recorded"))
    cr += ["", "Sound effects (Mixkit Sound Effects Free License, https://mixkit.co/free-sound-effects/):"] + [f"  - #{i}: {t}" for i, t in sorted(used.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0)]
    (out / "CREDITS.txt").write_text("\n".join(cr) + "\n")
    print(f"[sound] {out / 'SOUND.md'} ({len(rows)} cues, {len(proofs)} proof pictures) and CREDITS.txt ({len(used)} effects)")
    try:                                              # the report joins the delivery folder if the project has been rendered
        from publish_output import publish
        publish(proj.name, quiet=True)
    except SystemExit:
        pass
    for l in lic_lines:
        print("   " + l.replace("**", ""))
    for r in top:
        print(f"   check {r['t']:.2f}s {r['kind']:10} {', '.join(r['why']) or 'a key moment'}")
    for n in notes:
        print("   NOTE:", n)
    sys.exit(2 if status == "blocked" else 0)


if __name__ == "__main__":
    main()
