// Shared: launch the headless Chrome that HyperFrames already downloaded, using the puppeteer-core in the npx cache.
import { createRequire } from 'node:module';
import { readdirSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

export async function launch() {
  const require = createRequire(import.meta.url);
  const cacheRoot = join(homedir(), '.npm', '_npx');
  const found = existsSync(cacheRoot)
    ? readdirSync(cacheRoot).map((d) => join(cacheRoot, d, 'node_modules', 'puppeteer-core')).find((p) => { try { require.resolve(p); return true; } catch { return false; } })
    : null;
  if (!found) throw new Error('puppeteer-core not found in the npx cache: run `npx -y hyperframes@0.8.189 check` in any project once');
  const puppeteer = require(found);
  const chromeRoot = join(homedir(), '.cache', 'hyperframes', 'chrome', 'chrome-headless-shell');
  if (!existsSync(chromeRoot)) throw new Error('HyperFrames Chrome is not downloaded yet: render or snapshot once');
  const ver = readdirSync(chromeRoot)[0];
  const executablePath = join(chromeRoot, ver, readdirSync(join(chromeRoot, ver))[0], 'chrome-headless-shell');
  return puppeteer.launch({ executablePath, headless: true });
}
