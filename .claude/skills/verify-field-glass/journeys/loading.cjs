// Hold each route at a network boundary so even a local server shows the first paint.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  try {
    const p = await br.newPage();
    await p.setViewport({ width: 1280, height: 700 });
    await p.evaluateOnNewDocument(() => localStorage.setItem('fieldglass.dedication', 'seen'));
    await p.setCacheEnabled(false);
    await p.setRequestInterception(true);
    let hold;
    p.on('request', r => {
      if (hold && r.url().endsWith(hold)) return;
      r.continue();
    });
    const shot = name => p.screenshot({ path: `${dir}/loading-${name}.png` });
    async function check(name, path, go) {
      hold = path;
      const pending = p.waitForRequest(r => r.url().endsWith(path));
      const done = go();
      const request = await pending;
      await p.waitForSelector('#loading');
      await shot(name);
      ok(await p.evaluate(() => document.elementFromPoint(innerWidth / 2, innerHeight / 2).closest('#loading') !== null),
        `loader covers the page during ${name}`);
      if (name === 'link') {
        ok(await p.evaluate(() => getComputedStyle(document.querySelector('#loading div'), '::before').animationName === 'none'),
          'reduced motion keeps the compass still');
      }
      hold = null;
      await request.continue();
      await done;
      await p.waitForFunction(() => window.fg && document.querySelector('#loading').hidden &&
        (!document.querySelector('#splash').hidden || location.hash === '#cowpens'));
      ok(await p.evaluate(() => !document.querySelector('#loading').getClientRects().length), `loader clears after ${name}`);
      await shot(name + '-ready');
    }
    await check('start', '/app.js', () => p.goto(base));
    await check('row', '/cowpens/terrain.json', () => p.click('.row[data-id="cowpens"]'));
    await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
    await check('link', '/battles/index.json', () => p.goto(base + '?direct#cowpens'));
    for (const path of ['/app.js', '/battles/index.json']) {
      hold = path;
      const pending = p.waitForRequest(r => r.url().endsWith(path));
      const done = p.goto(base + '?fail=' + encodeURIComponent(path));
      await (await pending).abort();
      await done;
      await p.waitForFunction(() => document.querySelector('#loading').innerText.includes('Reload'));
      ok(await p.$eval('#loading', el => !el.hidden), `shows how to retry when ${path} fails`);
    }
  } finally { await br.close(); }
})();
