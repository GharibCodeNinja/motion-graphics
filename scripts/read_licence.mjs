// usage: node read_licence.mjs <musicFree|sfxFree>   -> prints the text of a Mixkit licence modal.
// The licence page loads each licence into a modal with JavaScript, so a plain fetch only sees an index: this opens the page in headless Chrome and clicks the card.
import { launch } from './_browser.mjs';
const key = process.argv[2] || 'musicFree';
const browser = await launch();
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 1800 });
await page.goto('https://mixkit.co/license/', { waitUntil: 'networkidle0', timeout: 60000 });
const card = await page.$(`[data-license="${key}"]`);
if (!card) { console.error(`no licence card '${key}' on the page`); process.exit(2); }
await card.scrollIntoView();
await card.click();
await new Promise((r) => setTimeout(r, 4000));
const text = await page.evaluate(() => (document.querySelector('.license-modal__wrapper') || {}).innerText || '');
if (!text.trim()) { console.error('the licence text did not load'); process.exit(3); }
console.log(text.replace(/\n\s*\n+/g, '\n').trim());
await browser.close();
