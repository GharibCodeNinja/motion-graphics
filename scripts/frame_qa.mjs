// Sample a HyperFrames composition at many moments and report where every piece of text is.
// usage: node frame_qa.mjs <index.html> <fps> <out.json>
import { launch } from './_browser.mjs';
import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const [file, fpsArg, out] = process.argv.slice(2);
const fps = Number(fpsArg || 25);
const browser = await launch();
const page = await browser.newPage();
await page.setViewport({ width: 1080, height: 1920 });
page.on('pageerror', (e) => console.error('pageerror:', e.message));
await page.goto('file://' + resolve(file), { waitUntil: 'networkidle0', timeout: 120000 });
await page.evaluate(() => document.fonts.ready);
const info = await page.evaluate(() => {
  const root = document.querySelector('[data-composition-id]');
  const key = Object.keys(window.__timelines || {})[0];
  return { w: +root.dataset.width, h: +root.dataset.height, dur: +root.dataset.duration, comp: key, hasTl: !!key };
});
if (!info.hasTl) { console.error('no window.__timelines entry'); process.exit(2); }
await page.setViewport({ width: info.w, height: info.h });
const n = Math.round(info.dur * fps);
const samples = [];
for (let i = 0; i <= n; i++) {
  const t = Math.min(info.dur - 1e-3, i / fps);
  const items = await page.evaluate((t, comp) => {
    const tl = window.__timelines[comp];
    tl.pause();
    tl.seek(t, false);                                    // false: also run onUpdate callbacks, which some components use
    // emulate the player: only clips whose window contains t are shown
    document.querySelectorAll('.clip[data-start]').forEach((el) => {
      if (el.dataset.qaDisplay === undefined) el.dataset.qaDisplay = el.style.display || '';
      const st = +el.dataset.start, du = +el.dataset.duration;
      el.style.display = (t >= st - 1e-6 && t < st + du - 1e-6) ? el.dataset.qaDisplay : 'none';
    });
    const res = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const text = node.nodeValue.replace(/\s+/g, ' ').trim();
      if (!text) continue;
      const el = node.parentElement;
      if (!el || el.closest('script,style,audio,svg,[data-layout-ignore],[data-qa-ignore]')) continue;
      let op = 1, ok = true;
      for (let a = el; a && a !== document.documentElement; a = a.parentElement) {
        const cs = getComputedStyle(a);
        if (cs.display === 'none' || cs.visibility === 'hidden') { ok = false; break; }
        op *= parseFloat(cs.opacity);
      }
      if (!ok || op < 0.02) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      const r = range.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) continue;
      const clip = el.closest('.clip');
      res.push({ text, id: (el.closest('[id]') || {}).id || '', clip: clip ? clip.id : '', x: r.left, y: r.top, w: r.width, h: r.height, op, fs: parseFloat(getComputedStyle(el).fontSize), bleed: !!el.closest('[data-qa-bleed]') });
    }
    const scenes = [...document.querySelectorAll('.clip[data-start]')].filter((c) => c.style.display !== 'none').map((c) => c.id);
    return { items: res, scenes };
  }, t, info.comp);
  samples.push({ t: Math.round(t * 1000) / 1000, ...items });
}
const scenes = await page.evaluate(() => [...document.querySelectorAll('.clip[data-start]')].map((c) => ({ id: c.id, start: +c.dataset.start, dur: +c.dataset.duration })));
writeFileSync(out, JSON.stringify({ info, fps, scenes, samples }));
console.log(`sampled ${samples.length} moments`);
await browser.close();
