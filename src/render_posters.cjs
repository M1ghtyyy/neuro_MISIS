const { chromium } = require('../../.work/browser/node_modules/playwright');
const path = require('path');
const fs = require('fs');
const { pathToFileURL } = require('url');

(async () => {
  const root = path.resolve(__dirname, '..');
  const rawDir = path.resolve(root, '../.work/posters');
  fs.mkdirSync(rawDir, { recursive: true });
  const browser = await chromium.launch({ channel: 'chromium', headless: true, args: ['--disable-gpu'] });
  const errors = [];
  for (const name of ['poster_01', 'poster_02', 'poster_03']) {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1130 }, deviceScaleFactor: 3.125 });
    page.on('pageerror', error => errors.push(`${name}: ${error.message}`));
    page.on('console', message => { if (message.type() === 'error') errors.push(`${name}: ${message.text()}`); });
    await page.goto(pathToFileURL(path.join(root, 'posters', `${name}.html`)).href, { waitUntil: 'load' });
    await page.waitForFunction(() => Array.from(document.images).every(image => image.complete && image.naturalWidth > 0));
    const poster = page.locator('.poster');
    const bounds = await poster.boundingBox();
    await poster.screenshot({ path: path.join(rawDir, `${name}_raw.png`), animations: 'disabled', timeout: 30000 });
    console.log(JSON.stringify({ name, cssWidth: bounds.width, cssHeight: bounds.height }));
    await page.close();
  }
  await browser.close();
  if (errors.length) throw new Error(errors.join('\n'));
})().catch(error => { console.error(error); process.exit(1); });
