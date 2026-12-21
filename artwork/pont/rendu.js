const { chromium } = require('playwright');
(async () => {
  const [,, q, out, w, h] = process.argv;
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
  const p = await b.newPage({ viewport: { width: +w, height: +h } });
  p.on('console', m => { if (m.type() === 'error') console.log('console:', m.text()); }); p.on('pageerror', e => console.log('pageerror', e.message));
  await p.goto(`http://localhost:8765/scene.html?${q}&w=${w}&h=${h}`);
  await p.waitForFunction('window.__ready || window.__err', null, { timeout: 280000 });
  console.log(await p.evaluate('JSON.stringify([window.__err, window.__bbox])'));
  await p.locator('canvas').screenshot({ path: out });
  await b.close();
})();
