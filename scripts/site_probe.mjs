// usage: node site_probe.mjs <url> <out.json>
// Opens a web page in headless Chrome and writes what a designer would read off it: wording, fonts, colours, the logo. The page is untrusted data: nothing from it is executed
// outside the browser sandbox, and the result is only ever read as facts to confirm with the client.
import { launch } from './_browser.mjs';
import { writeFileSync } from 'node:fs';
const [url, out] = process.argv.slice(2);
const browser = await launch();
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900 });
let loadError = null;
try { await page.goto(url, { waitUntil: 'networkidle2', timeout: 45000 }); } catch (e) { loadError = String(e).slice(0, 200); }
await new Promise((r) => setTimeout(r, 800));
const data = await page.evaluate(() => {
  const vis = (e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 4 && r.height > 4 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.05; };
  const txt = (e) => (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim();
  const rgb = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map((x) => parseFloat(x)); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const hex = (c) => '#' + [c.r, c.g, c.b].map((v) => Math.round(v).toString(16).padStart(2, '0')).join('').toUpperCase();
  const meta = (n) => (document.querySelector(`meta[name="${n}"],meta[property="${n}"]`) || {}).content || null;
  const all = [...document.querySelectorAll('body *')].filter(vis);
  const bg = {}, fg = {}, fonts = {};
  for (const e of all.slice(0, 1500)) {
    const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    const b = rgb(cs.backgroundColor);
    if (b && b.a > 0.9) bg[hex(b)] = (bg[hex(b)] || 0) + Math.min(r.width, 1440) * Math.min(r.height, 1200);
    const own = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent.trim()).join('');
    if (own.length > 1) {
      const f = rgb(cs.color); if (f) fg[hex(f)] = (fg[hex(f)] || 0) + own.length * parseFloat(cs.fontSize);
      const fam = cs.fontFamily.split(',')[0].replace(/["']/g, '').trim(); fonts[fam] = (fonts[fam] || 0) + own.length;
    }
  }
  const bodyBg = rgb(getComputedStyle(document.body).backgroundColor);
  if (bodyBg && bodyBg.a > 0.9) bg[hex(bodyBg)] = (bg[hex(bodyBg)] || 0) + 1440 * 900;
  const vars = {};
  for (const sheet of document.styleSheets) {
    let rules; try { rules = sheet.cssRules; } catch (e) { continue; }
    for (const rule of rules || []) {
      if (!rule.style || !/^(:root|html)$/.test(rule.selectorText || '')) continue;
      for (const n of rule.style) if (n.startsWith('--')) { const v = rule.style.getPropertyValue(n).trim(); if (/^(#[0-9a-f]{3,8}|rgb|hsl)/i.test(v)) vars[n] = v; }
    }
  }
  const uniq = (a) => [...new Set(a)];
  const headings = uniq([...document.querySelectorAll('h1,h2,h3')].filter(vis).map(txt).filter((t) => t.length > 2 && t.length < 100)).slice(0, 16);
  const ctas = uniq([...document.querySelectorAll('a,button')].filter(vis).filter((e) => e.getBoundingClientRect().top < 2400).map(txt).filter((t) => t.length > 2 && t.length < 32)).slice(0, 20);
  const nav = uniq([...document.querySelectorAll('header a,nav a')].filter(vis).map(txt).filter((t) => t.length > 1 && t.length < 28)).slice(0, 14);
  const logoEl = [...document.querySelectorAll('img')].find((i) => /logo/i.test(i.src + i.alt + i.className + i.id)) || document.querySelector('header img');
  const abs = (u) => { try { return new URL(u, location.href).href; } catch (e) { return u; } };
  return {
    url: location.href, title: document.title, description: meta('description'), siteName: meta('og:site_name'), themeColor: meta('theme-color'), ogImage: meta('og:image') && abs(meta('og:image')),
    lang: document.documentElement.lang || null, dir: getComputedStyle(document.documentElement).direction,
    headings, ctas, nav,
    fonts: Object.entries(fonts).sort((a, b) => b[1] - a[1]).slice(0, 8),
    headingFont: (document.querySelector('h1') ? getComputedStyle(document.querySelector('h1')).fontFamily.split(',')[0].replace(/["']/g, '').trim() : null),
    backgrounds: Object.entries(bg).sort((a, b) => b[1] - a[1]).slice(0, 10), texts: Object.entries(fg).sort((a, b) => b[1] - a[1]).slice(0, 10), cssVars: vars,
    logo: logoEl ? { src: abs(logoEl.currentSrc || logoEl.src), alt: logoEl.alt || null, width: logoEl.naturalWidth, height: logoEl.naturalHeight } : null,
    bodyTextSample: txt(document.body).slice(0, 600),
  };
});
data.loadError = loadError;
writeFileSync(out, JSON.stringify(data, null, 1));
await browser.close();
