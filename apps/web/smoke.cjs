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
  const out = await page.evaluate(() => ({
    zones: document.querySelectorAll('#zones tbody tr').length,
    gapZones: document.querySelectorAll('#gapzones tbody tr').length,
    knownGaps: document.querySelectorAll('#knowngaps tbody tr').length,
    assumptions: document.querySelectorAll('#assumptions tbody tr').length,
    chartLines: document.querySelectorAll('#chart svg polyline').length,
    tiles: document.querySelectorAll('#tiles > *').length,
    source: document.querySelector('#source').textContent,
    verify: document.querySelector('#verify').textContent,
  }));
  if (shot) await page.screenshot({ path: shot, fullPage: true });
  await browser.close();
  console.log(JSON.stringify({ errors, ...out }));
})().catch(e => { console.error(e); process.exit(1); });
