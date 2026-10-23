// Records a live page scrolling along a directed path into a 30 fps mp4 (frame by frame, so speed is constant).
// usage: node tools/record_site.mjs <url> <out.mp4> [width] [height]
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { mkdirSync, rmSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const require = createRequire(import.meta.url);
// puppeteer-core ships inside the npx cache of the hyperframes CLI
const cacheRoot = join(homedir(), '.npm', '_npx');
const found = readdirSync(cacheRoot).map((d) => join(cacheRoot, d, 'node_modules', 'puppeteer-core')).find((p) => { try { require.resolve(p); return true; } catch { return false; } });
const puppeteer = require(found);
const chromeRoot = join(homedir(), '.cache', 'hyperframes', 'chrome', 'chrome-headless-shell');
const ver = readdirSync(chromeRoot)[0];
const executablePath = join(chromeRoot, ver, readdirSync(join(chromeRoot, ver))[0], 'chrome-headless-shell');

const [url, out, w = '1440', h = '900'] = process.argv.slice(2);
const W = Number(w), H = Number(h), FPS = 30;
const frames = join('/tmp', 'rec_frames');
rmSync(frames, { recursive: true, force: true });
mkdirSync(frames, { recursive: true });

const browser = await puppeteer.launch({ executablePath, headless: true, args: ['--hide-scrollbars'] });
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
await page.goto(url, { waitUntil: 'networkidle2', timeout: 90000 });
await new Promise((r) => setTimeout(r, 2500));
// dismiss promo popups the way a visitor would (close/hide buttons), so the footage shows the clean design
await page.evaluate(() => {
  for (const b of document.querySelectorAll('button')) {
    if (/hide offer|close|dismiss/i.test(b.getAttribute('aria-label') || '')) b.click();
  }
});
await new Promise((r) => setTimeout(r, 900));
const total = await page.evaluate(() => document.documentElement.scrollHeight);
const maxY = total - H;
console.log('page height', total, 'max scroll', maxY);

// directed path: [duration_s, target scroll as a fraction of the page]; target null = hold
const PATH = [
  [0.8, null],   // hold on the hero
  [0.9, 0.08],   // "the new standard of everyday wear"
  [0.3, null],
  [1.1, 0.53],   // new arrivals
  [0.3, null],
  [1.0, 0.84],   // principles (black section)
  [0.3, null],
  [0.9, 1.0],    // footer wordmark
  [0.4, null],
];
const ease = (t) => t * t * (3 - 2 * t);
let y = 0, n = 0;
for (const [dur, target] of PATH) {
  const count = Math.round(dur * FPS);
  const y0 = y, y1 = target === null ? y : Math.round(target * maxY);
  for (let i = 1; i <= count; i++) {
    const yy = Math.round(y0 + (y1 - y0) * ease(i / count));
    await page.evaluate((v) => window.scrollTo(0, v), yy);
    await new Promise((r) => setTimeout(r, 70));
    await page.screenshot({ path: join(frames, `f_${String(n++).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 88 });
  }
  y = y1;
}
await browser.close();
execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS), '-i', join(frames, 'f_%04d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '14', '-preset', 'medium', out]);
console.log('wrote', out, n, 'frames');
