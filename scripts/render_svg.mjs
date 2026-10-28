// usage: node render_svg.mjs <in.svg> <out.png> <width> <height> [transparent]
import { launch } from './_browser.mjs';
import { readFileSync } from 'node:fs';
const [inp, out, w, h, transparent] = process.argv.slice(2);
const browser = await launch();
const page = await browser.newPage();
await page.setViewport({ width: +w, height: +h, deviceScaleFactor: 1 });
await page.setContent(`<html><body style="margin:0;background:${transparent ? 'transparent' : '#fff'}">${readFileSync(inp, 'utf8')}</body></html>`);
await page.screenshot({ path: out, omitBackground: !!transparent });
await browser.close();
