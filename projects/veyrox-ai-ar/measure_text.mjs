// usage: node measure_text.mjs '<json array of texts>'  -> prints {text: width_px_at_100px_weight800}
import { createRequire } from 'node:module'; import { readdirSync } from 'node:fs'; import { homedir } from 'node:os'; import { join } from 'node:path';
const require = createRequire(import.meta.url);
const cacheRoot = join(homedir(), '.npm', '_npx');
const found = readdirSync(cacheRoot).map((d) => join(cacheRoot, d, 'node_modules', 'puppeteer-core')).find((p) => { try { require.resolve(p); return true; } catch { return false; } });
const puppeteer = require(found);
const chromeRoot = join(homedir(), '.cache', 'hyperframes', 'chrome', 'chrome-headless-shell'); const ver = readdirSync(chromeRoot)[0];
const executablePath = join(chromeRoot, ver, readdirSync(join(chromeRoot, ver))[0], 'chrome-headless-shell');
const texts = JSON.parse(process.argv[2]);
const FAM = process.argv[3] || 'Alexandria'; const WT = process.argv[4] || '800';
const b = await puppeteer.launch({ executablePath, headless: true });
const p = await b.newPage();
import { writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os';
const page = join(tmpdir(), 'measure_text.html');
writeFileSync(page, `<html lang="ar" dir="rtl"><head><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=${FAM.replace(/ /g,'+')}:wght@${WT}&display=block"></head><body style="font-family:'${FAM}';font-weight:${WT};font-size:100px;white-space:nowrap"><span>${texts.join(' ')}</span></body></html>`);
await p.goto('file://' + page, { waitUntil: 'networkidle0', timeout: 90000 });
await p.evaluate(async (ts, wt, fam) => { await document.fonts.load(wt + ' 100px "' + fam + '"', ts.join(' ')); await document.fonts.ready; }, texts, WT, FAM);
const ok = await p.evaluate((fam) => [...document.fonts].some((f) => f.family.includes(fam) && f.status === 'loaded'), FAM);
if (!ok) { console.error(FAM + ' did not load'); process.exit(2); }
const out = await p.evaluate((ts) => Object.fromEntries(ts.map((t) => { const s = document.createElement('span'); s.textContent = t; document.body.appendChild(s); const w = s.getBoundingClientRect().width; s.remove(); return [t, Math.round(w * 10) / 10]; })), texts);
console.log(JSON.stringify(out)); await b.close();
