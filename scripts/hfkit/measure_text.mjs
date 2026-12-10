// usage: node measure_text.mjs '<json array of texts>' [font] [weight]  -> prints {text: width_px_at_100px}
import { launch } from '../_browser.mjs';
import { writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const texts = JSON.parse(process.argv[2]);
const FAM = process.argv[3] || 'Alexandria';
const WT = process.argv[4] || '800';
const browser = await launch();
const page = await browser.newPage();
const file = join(tmpdir(), `measure_${process.pid}.html`);
writeFileSync(file, `<html lang="und" dir="ltr"><head><meta charset="utf-8"><link rel="stylesheet" href="file://${process.env.LOCAL_FONT_CSS_DIR || '/home/claude/fontcache/css'}/${FAM.toLowerCase().replace(/ /g, '-')}.css"></head><body style="font-family:'${FAM}';font-weight:${WT};font-size:100px;white-space:nowrap"><span dir="auto" style="unicode-bidi:isolate">${texts.join(' ')}</span></body></html>`);
await page.goto('file://' + file, { waitUntil: 'networkidle0', timeout: 90000 });
await page.evaluate(async (ts, wt, fam) => { await document.fonts.load(wt + ' 100px "' + fam + '"', ts.join(' ')); await document.fonts.ready; }, texts, WT, FAM);
const ok = await page.evaluate((fam) => [...document.fonts].some((f) => f.family.includes(fam) && f.status === 'loaded'), FAM);
if (!ok) { console.error(FAM + ' did not load'); process.exit(2); }
const out = await page.evaluate((ts) => Object.fromEntries(ts.map((t) => { const s = document.createElement('span'); s.setAttribute('dir', 'auto'); s.style.unicodeBidi = 'isolate'; s.textContent = t; document.body.appendChild(s); const w = s.getBoundingClientRect().width; s.remove(); return [t, Math.round(w * 10) / 10]; })), texts);
console.log(JSON.stringify(out));
await browser.close();
