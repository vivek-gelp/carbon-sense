// Smoke test for the one screen: loads with no errors and shows the chart, the zone table and the gap register.
// Usage: node apps/web/smoke.cjs <base-url> [screenshot.png]
const { chromium } = require('playwright');
(async () => {
  const [url, shot] = process.argv.slice(2);
  const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
  const page = await browser.newPage({ viewport: { width: 1100, height: 900 } });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#zones tbody tr');
  let out = await page.evaluate(() => ({
    zones: document.querySelectorAll('#zones tbody tr').length,
    gapZones: document.querySelectorAll('#gapzones tbody tr').length,
    knownGaps: document.querySelectorAll('#knowngaps tbody tr').length,
    assumptions: document.querySelectorAll('#assumptions tbody tr').length,
    chartLines: document.querySelectorAll('#chart svg polyline').length,
    tiles: document.querySelectorAll('#tiles > *').length,
    source: document.querySelector('#source').textContent,
    verify: document.querySelector('#verify').textContent,
  }));
  // Try your own data: the example, then a real file, then a bad file
  await page.click('#sample');
  await page.waitForSelector('#owntiles[data-ready]');
  out.ownExample = await page.$$eval('#owntiles .tile b', (n) => n.map((x) => x.textContent));
  if (process.env.METER_FILE) {
    await page.evaluate(() => { delete document.querySelector('#owntiles').dataset.ready; });
    await page.setInputFiles('#file', process.env.METER_FILE);
    await page.waitForSelector('#owntiles[data-ready]');
    out.ownFile = await page.$$eval('#owntiles .tile b', (n) => n.map((x) => x.textContent));
    await page.setInputFiles('#file', { name: 'bad.csv', mimeType: 'text/csv', buffer: Buffer.from('time,kwh\n2026-11-01T00:00Z,abc\n') });
    await page.waitForSelector('#ownerror:not([hidden])');
    out.ownError = await page.textContent('#ownerror');
  }
  if (shot) await page.screenshot({ path: shot, fullPage: true });
  await browser.close();
  console.log(JSON.stringify({ errors, ...out }));
})().catch(e => { console.error(e); process.exit(1); });
