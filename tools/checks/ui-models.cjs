// The modelled landmarks in the real app, both regions: each comes up in its landmark game as a mesh standing on the ground. Frames in $OUT.
//   python3 -m http.server 8077 &   then   REGION=nj NAMES="MetLife Stadium,Nassau Hall" node tools/checks/ui-models.cjs
const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const out = process.env.OUT || 'frames', region = process.env.REGION || 'nj'; fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }); const page = await b.newPage({ viewport: { width: 390, height: 780 } });
  const errs = []; page.on('pageerror', (e) => { errs.push(e.message); console.log('PAGEERR', e.message); }); page.on('console', (m) => m.type() === 'error' && !/Failed to load|ERR_|AJAX|Failed to fetch/.test(m.text()) && console.log('console:', m.text().slice(0, 200)));
  await page.goto(`http://localhost:8077/index.html?debug=1&region=${region === 'nj' ? 'nj' : 'manhattan'}`); await page.waitForSelector('#welcome [data-entry]');
  await page.click(`[data-entry=${region === 'nj' ? 'nj' : 'nyc'}]`); await page.waitForTimeout(2500);
  for (const name of (process.env.NAMES || 'MetLife Stadium').split(',')) {
    await page.evaluate(([n, nj]) => window.njtf.orbit.start({ header: () => '<div class="score"></div>', bindHeader: () => {}, ...(nj ? { only: ['landmark'], names: [n] } : {}), first: n, title: 'Models', icon: '', rounds: 1 }), [name, region === 'nj']);
    await page.waitForSelector('#sheet .choice, #qbody .choice', { timeout: 40000 }).catch(() => {});
    await page.waitForTimeout(+process.env.WAIT || 7000);
    await page.screenshot({ path: `${out}/app-${name.replace(/\W+/g, '-').toLowerCase()}.png` });
    console.log(name, 'layer:', await page.evaluate(() => { const m = window.njtf.map; return JSON.stringify({ mesh: !!m.getLayer('tower-meshes'), z: +m.getZoom().toFixed(1), slabs: m.querySourceFeatures('orb-target').length }); }));
  }
  console.log('errors', errs.length); await b.close(); if (errs.length) process.exit(1); })();
