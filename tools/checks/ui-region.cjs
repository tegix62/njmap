// The NJ | NYC switch, both ways and from each start: the map asked for must be the one that opens, and stay after a reload.
// Usage: serve the repo (python3 -m http.server 8077), then node tools/checks/ui-region.cjs   (BASE=https://... to test a site)
const { chromium, devices } = require('playwright');
const BASE = process.env.BASE || 'http://localhost:8077/';
(async () => {
  const b = await chromium.launch(); let bad = 0;
  await Promise.all([['nj', 'manhattan', 'New Jersey'], ['nyc', 'nj', 'New York City'], ['trees', 'manhattan', null]].map(async ([entry, to]) => {
    const c = await b.newContext({ ...devices['iPhone 13'], serviceWorkers: 'block' }); const p = await c.newPage();
    const is = (id) => p.waitForFunction((r) => document.body.dataset.region === r && document.title.length && !document.body.classList.contains('welcoming'), id, { timeout: 20000 }).then(() => true, () => false);
    await p.goto(BASE); await p.locator(`#welcome [data-entry=${entry}]`).tap();
    let ok = await is(entry === 'nyc' ? 'manhattan' : 'nj'); await p.waitForTimeout(2500);
    const sw = () => p.evaluate((r) => document.querySelector(`#regionTog button[data-region=${r}]`).click(), to);
    await sw(); await p.waitForTimeout(4000); ok = await is(to) && ok; await p.reload(); ok = await is(to) && ok;
    if (!ok) bad++;
    console.log(`${ok ? 'ok  ' : 'BAD '} start ${entry}, switch to ${to}: now ${await p.evaluate(() => document.body.dataset.region)}`); await c.close();
  }));
  await b.close(); console.log(bad ? `region ${bad} bad` : 'region ok'); process.exit(bad ? 1 : 0);
})();
