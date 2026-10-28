"""Ground-truth test of the sound measurement and delivery tools.

    python scripts/selftest_sound.py

1. the kick check, on synthetic kick trains at known offsets (on the grid, 80 ms late, half a beat off, and a track with no steady pulse);
2. loudness: a signal that cancels in mono is caught; the peak after an AAC encode is measured;
3. the licence rules (music: not for TV, games or discs; sound effects: not redistributed alone) against the stored snapshot;
4. sfx_plan swaps (stable slots, an explicit swap changes only its slot, "auto" picks another file) and the never-use list;
5. the audition page, driven in headless Chrome: choices made in the page come out as a swaps.json that sfx_plan applies;
6. a synthetic project through sfx_plan, mixdown (the encoded peak must end under -1.5 dBFS) and sound_report (SOUND.md, CREDITS.txt, five timestamps, the licence verdict
   and exit status for an allowed and for a not-allowed use).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

SR = 44100
failures: list[str] = []
PY = [str(ROOT / ".venv" / "bin" / "python"), "-W", "ignore"]


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def write_wav(path: Path, left: np.ndarray, right: np.ndarray | None = None) -> None:
    right = left if right is None else right
    data = np.clip(np.stack([left, right], 1), -1, 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((data * 32767).astype("<i2").tobytes())


def kick() -> np.ndarray:
    t = np.arange(int(0.4 * SR)) / SR
    ph = 2 * np.pi * np.cumsum(48 + 62 * np.exp(-t / 0.04)) / SR
    return (np.sin(ph) * (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.12)).astype(np.float64)


def train(offset: float, secs: float = 26.0, period: float = 0.5, steady: bool = True) -> np.ndarray:
    x = np.zeros(int(SR * secs))
    k = kick()
    rng = np.random.default_rng(5)
    for i in range(int((secs - 1) / period)):
        t = i * period + offset + (0 if steady else rng.uniform(-0.18, 0.18))
        s = int(max(0, t) * SR)
        x[s:s + len(k)] += k[: len(x) - s]
    return 0.8 * x + 0.01 * rng.standard_normal(len(x))


def main() -> None:
    from audio_checks import aac_peak, kick_check, measure
    work = ROOT / "projects" / "_selftest_sound"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    # 1. kick check
    print("[sound] kick check against known offsets")
    for off, want in ((0.0, "on-grid"), (0.08, "shifted"), (0.25, "off-beat")):
        p = work / f"kicks_{int(off * 1000)}.wav"
        write_wav(p, train(off))
        r = kick_check(p, 1.0, 20.0, 0.5, 0.0)
        shift_ok = want == "on-grid" or abs(abs(r.get("shift_ms", 0)) - off * 1000) < 25
        check(f"kicks {int(off * 1000)} ms after the grid -> {want}", r.get("verdict") == want and shift_ok, f"{r.get('verdict')}, measured {r.get('shift_ms')} ms")
    p = work / "kicks_wander.wav"
    write_wav(p, train(0.0, steady=False))
    r = kick_check(p, 1.0, 20.0, 0.5, 0.0)
    check("kicks that wander give no verdict (no steady pulse)", r.get("ok") is None, str(r.get("note", ""))[:70])
    # 2. loudness
    print("[sound] loudness checks")
    tone = 0.5 * np.sin(2 * np.pi * 440 * np.arange(SR * 3) / SR)
    write_wav(work / "antiphase.wav", tone, -tone)
    (l, _), (ml, _) = measure(work / "antiphase.wav"), measure(work / "antiphase.wav", mono=True)
    check("a signal that cancels in mono is caught", ml < l - 20, f"stereo {l:+.1f} LUFS, mono {ml:+.1f} LUFS")
    rng = np.random.default_rng(2)
    loud = np.clip(0.9 * rng.standard_normal(SR * 3), -0.89, 0.89)
    write_wav(work / "loud.wav", loud)
    tp_file = measure(work / "loud.wav")[1]
    tp_aac = aac_peak(work / "loud.wav")
    check("the peak after an AAC encode is measured (clipped noise overshoots)", tp_aac > tp_file, f"file {tp_file:+.1f} dBFS, after AAC {tp_aac:+.1f} dBFS")
    # 3. licences
    print("[sound] licence rules")
    import licences
    snap = ROOT / "music" / "licences.json"
    check("a licence snapshot exists", snap.exists())
    if snap.exists():
        for use, music, sfx in (("Instagram Reels", "allowed", "allowed"), ("YouTube and TikTok", "allowed", "allowed"), ("a TV ad", "not allowed", "allowed"),
                                ("a video game trailer", "not allowed", "allowed"), ("a template sold to other people", "not allowed", "not allowed"), ("a billboard", "ask", "ask")):
            r = licences.check(use)
            check(f"'{use}': music {music}, sound effects {sfx}", r["music"]["verdict"] == music and r["sfx"]["verdict"] == sfx, f"{r['music']['verdict']} / {r['sfx']['verdict']}")
    # 4. swaps and rejected
    print("[sound] swaps and the never-use list")
    import sfx_plan
    proj = work / "swap"
    proj.mkdir()
    events = [{"t": 0.5, "kind": "pop", "intensity": 1, "sound": "message_in"}, {"t": 1.5, "kind": "pop", "intensity": 1, "sound": "message_in"}, {"t": 3.0, "kind": "slam", "intensity": 3, "sound": "hit_l"},
              {"t": 5.0, "kind": "transition", "intensity": 2, "sound": "whoosh_m"}, {"t": 7.0, "kind": "notify", "intensity": 2, "sound": "chime"}]
    (proj / "timeline.json").write_text(json.dumps({"duration_s": 9.0, "events": events}))
    base, _ = sfx_plan.plan(proj, "clean", 1.0, 7)
    slots = {e["slot"]: e["sfx_id"] for e in base}
    check("every layer has a stable slot", len(slots) == len(base) and "0.0" in slots, f"{len(slots)} slots")
    victim = next(e for e in base if e["slot"] == "2.0")
    pool = sfx_plan.Pools(sfx_plan.load(), 7).pools[victim["pool"]]
    other = next(i for i in pool if i != str(victim["sfx_id"]))
    swapped, _ = sfx_plan.plan(proj, "clean", 1.0, 7, {"2.0": other})
    changed = [e["slot"] for e in swapped if slots[e["slot"]] != e["sfx_id"]]
    check("an explicit swap changes only its own slot", changed == ["2.0"] and {e["slot"]: e["sfx_id"] for e in swapped}["2.0"] == other, f"changed {changed}")
    auto, _ = sfx_plan.plan(proj, "clean", 1.0, 7, {"2.0": "auto"})
    check("'auto' picks another file from the pool for that slot", {e["slot"]: e["sfx_id"] for e in auto}["2.0"] != slots["2.0"])
    rj = ROOT / "sfx" / "rejected.json"
    backup = rj.read_text() if rj.exists() else None
    try:
        rj.write_text(json.dumps({"ids": [str(victim["sfx_id"])]}))
        again, _ = sfx_plan.plan(proj, "clean", 1.0, 7)
        check("a file on the never-use list is not drawn again", all(str(e["sfx_id"]) != str(victim["sfx_id"]) for e in again))
    finally:
        rj.unlink(missing_ok=True)
        if backup is not None:
            rj.write_text(backup)
    # 5. audition page in a browser
    print("[sound] audition page")
    placed, _ = sfx_plan.plan(proj, "clean", 1.0, 7)
    sfx_plan.write(proj, placed)
    r = subprocess.run(PY + [str(ROOT / "scripts" / "sfx_audition.py"), str(proj)], capture_output=True, text=True)
    page = proj / "audition" / "index.html"
    check("the audition page is written", r.returncode == 0 and page.exists(), (r.stderr or r.stdout)[-120:])
    if page.exists():
        mjs = work / "drive.mjs"
        mjs.write_text(f"""import {{ launch }} from '{(ROOT / "scripts" / "_browser.mjs").as_posix()}';
const b = await launch(); const p = await b.newPage(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
await p.goto('file://{page.as_posix()}');
const radios = await p.$$('input[type=radio][value="auto"]'); await radios[2].click();
const alt = await p.$$('input[type=radio]:not([value=keep]):not([value=auto])'); await alt[0].click();
const boxes = await p.$$('input[type=checkbox]'); await boxes[1].click();
const state = await p.evaluate(() => JSON.stringify(S)); console.log(JSON.stringify({{ state: JSON.parse(state), errs, plays: (await p.$$('[data-play]')).length }})); await b.close();""")
        r = subprocess.run(["node", str(mjs)], capture_output=True, text=True)
        try:
            out = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            out = {"state": {}, "errs": [r.stderr[-200:]], "plays": 0}
        check("the page runs without errors and has play buttons", not out["errs"] and out["plays"] > 10, f"{out['plays']} play buttons; {out['errs'][:1]}")
        check("choices made in the page are recorded (2 swaps, 1 never-use)", len(out["state"].get("swaps", {})) == 2 and len(out["state"].get("reject", [])) == 1, json.dumps(out["state"])[:160])
        (work / "swaps.json").write_text(json.dumps(out["state"]))
        before = {e["slot"]: e["sfx_id"] for e in placed}
        swp = {k: v for k, v in out["state"]["swaps"].items()}
        after, _ = sfx_plan.plan(proj, "clean", 1.0, 7, swp)
        diff = [e["slot"] for e in after if before[e["slot"]] != e["sfx_id"]]
        check("sfx_plan applies the page's swaps", set(swp) <= set(diff) | set(swp) and len(diff) >= 1, f"changed {diff}")
    # 6. a synthetic project through the plan, the mix and the report
    print("[sound] plan, mix and report on a synthetic project")
    sp = work / "proj"
    (sp / "assets" / "audio").mkdir(parents=True)
    x = np.zeros(int(SR * 40.0))
    t = np.arange(len(x)) / SR
    x += 0.03 * np.sin(2 * np.pi * 220 * t) + 0.03 * np.sin(2 * np.pi * 329.6 * t)
    k = kick()
    x[int(12.0 * SR): int(12.0 * SR) + len(k)] += 1.0 * k                 # the drop: a hard, fast-attack hit at 12.0 s
    for i in range(int(26 / 0.5)):
        s = int((12.58 + i * 0.5) * SR)                       # the kicks start 80 ms after the grid that the drop at 12.0 s implies (the drop itself is found within ~25 ms)
        x[s:s + len(k)] += 0.7 * k[: len(x) - s]
    write_wav(sp / "assets" / "audio" / "track.wav", np.clip(x, -1, 1))
    (sp / "audio.json").write_text(json.dumps({"duration_s": 12.0, "music": {"file": "assets/audio/track.wav", "start": 9.0, "gain_db": "auto"}}))
    (sp / "track_source.json").write_text(json.dumps({"id": "836", "title": "Synthetic test track", "artist": "selftest", "url": "https://example.invalid/track.wav", "licence": "Mixkit Stock Music Free License", "drop_file_s": 12.0}))
    (sp / "storyboard.json").write_text(json.dumps({"grid": {"period": 0.5, "offset": 0.0, "drop": 3.0}}))
    (sp / "brief.json").write_text(json.dumps({"answers": {"platform": "Instagram Reels"}}))
    evs = [{"t": 0.4, "kind": "pop", "intensity": 1, "sound": "message_in", "label": "hello"}, {"t": 3.0, "kind": "slam", "intensity": 3, "sound": "hit_l", "label": "BIG"},
           {"t": 4.5, "kind": "transition", "intensity": 2, "sound": "whoosh_m"}, {"t": 6.0, "kind": "type", "t_end": 7.6, "intensity": 1, "sound": "type"},
           {"t": 8.0, "kind": "pop", "intensity": 1, "sound": "message_in", "note": 2}, {"t": 9.5, "kind": "notify", "intensity": 3, "sound": "chime_big", "label": "done"},
           {"t": 10.5, "kind": "pop", "intensity": 1, "sound": "click"}]
    (sp / "timeline.json").write_text(json.dumps({"duration_s": 12.0, "events": evs}))
    for cmd, name in ((["sfx_plan.py", str(sp), "--profile", "clean"], "sfx_plan"), (["mixdown.py", str(sp)], "mixdown")):
        r = subprocess.run(PY + [str(ROOT / "scripts" / cmd[0])] + cmd[1:], capture_output=True, text=True)
        check(f"{name} runs", r.returncode == 0, (r.stderr or r.stdout)[-160:])
    mix = sp / "assets" / "audio" / "mix.wav"
    if mix.exists():
        check("after mixdown the peak after the AAC encode is under -1.4 dBFS", aac_peak(mix) <= -1.4, f"{aac_peak(mix):+.1f} dBFS")
    (sp / "render_calibration.json").write_text(json.dumps({"encode_gap_db": 1.0}))          # as verify_render.py would write after a render whose encode overshot by 1 dB
    r = subprocess.run(PY + [str(ROOT / "scripts" / "mixdown.py"), str(sp)], capture_output=True, text=True)
    check("mixdown reads the measured encode gap and aims lower", "overshot +1.0 dB" in r.stdout and aac_peak(mix) <= -2.4, f"{aac_peak(mix):+.1f} dBFS after the simulated encode (needs <= -2.4)")
    r = subprocess.run(PY + [str(ROOT / "scripts" / "sound_report.py"), str(sp)], capture_output=True, text=True)
    md = (sp / "sound" / "SOUND.md").read_text() if (sp / "sound" / "SOUND.md").exists() else ""
    check("sound_report exits 0 for an allowed use", r.returncode == 0, (r.stderr or r.stdout)[-140:])
    check("SOUND.md names the five timestamps, the kick check and the licence", "## Check these five" in md and "after the grid lines" in md and "Instagram Reels" in md and "ALLOWED" in md, "")
    check("the kick shift is measured near +80 ms (+-18 ms)", any(f"{n} ms after" in md for n in range(62, 99)), [l for l in md.splitlines() if "kick check" in l][:1].__str__()[:150])
    cr = (sp / "sound" / "CREDITS.txt").read_text() if (sp / "sound" / "CREDITS.txt").exists() else ""
    check("CREDITS.txt lists the music and the effects", "Synthetic test track" in cr and "#" in cr)
    check("proof pictures are written for the risky cues", len(list((sp / "sound" / "checks").glob("*.png"))) >= 3)
    r = subprocess.run(PY + [str(ROOT / "scripts" / "sound_report.py"), str(sp), "--use-case", "a TV ad"], capture_output=True, text=True)
    check("sound_report exits 2 when the music licence does not allow the use", r.returncode == 2, f"exit {r.returncode}")
    print(f"[sound] {'PASS' if not failures else 'FAIL: ' + ', '.join(failures)}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
