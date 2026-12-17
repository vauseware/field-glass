// Run with fg.sh drive on a source checkout. Writes matched, paused stills
// in the run directory. The gallery supplies both the links and the times.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);

(async () => {
  const browser = await puppeteer.launch({ executablePath: exe, headless: 'shell' });
  try {
    const gallery = await browser.newPage(), page = await browser.newPage();
    for (const tab of [gallery, page]) tab.on('pageerror', e => ok(false, e.message));
    await gallery.goto(base + 'docs/map-studies/');
    const pairs = await gallery.evaluate(() => {
      const pairs = [];
      for (const war of document.querySelectorAll('nav a')) {
        history.replaceState(null, '', war.hash);
        render();
        for (const button of document.querySelectorAll('#moments button')) {
          button.click();
          render();
          pairs.push([...document.querySelectorAll('.links a:last-child')].map(link => link.href.replace(',play', ',warp')));
        }
      }
      return pairs;
    });
    ok(pairs.length === 15 && pairs.every(pair => pair.length === 2), 'three pairs for each war');
    await page.setViewport({ width: 1440, height: 900 });
    for (const pair of pairs) {
      const results = [];
      for (const link of pair) {
        const url = new URL(link), id = url.hash.slice(1).split('@')[0], v = url.searchParams.get('study');
        await page.goto('about:blank');
        await page.goto(link, { waitUntil: 'domcontentloaded' });
        await page.waitForFunction(() => window.fg && document.querySelector('output')?.value, { timeout: 10000 });
        await page.evaluate(() => document.querySelector('#top-close').click());
        const result = await page.evaluate(async () => {
          await document.fonts.ready;
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          const rect = s => document.querySelector(s).getBoundingClientRect();
          const state = fg.state(), cap = document.querySelector('#caption');
          const layout = rect('#clock-box').bottom <= rect('#kicker').top &&
            rect('#clock small').right < rect('.speed').left && rect('#title').bottom < rect('#caption').top &&
            cap.scrollHeight <= cap.clientHeight + 1 && rect('#caption').bottom <= rect('.sides').top;
          return { t: state.t, speed: state.speed, n: fg.rings().length, study: document.body.dataset.study, layout };
        });
        ok(result.n > 0 && result.layout, id + ' ' + result.study);
        results.push(result);
        await page.screenshot({ path: dir + '/' + id + '-' + v + '.webp', type: 'webp', quality: 92 });
      }
      const [a, b] = results;
      ok(a.t === b.t && a.speed === b.speed && a.n === b.n && a.study !== b.study, 'same time, rate and visible units');
    }
  } finally { await browser.close(); }
})().catch(e => { console.log('FAIL', e); process.exit(1); });
