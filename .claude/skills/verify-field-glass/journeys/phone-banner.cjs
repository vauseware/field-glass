// The phone banner (issue #90, the one phone check ADR-0012 allows): at 390x844 it shows over the start screen and a
// battle, Continue anyway hides it and it stays hidden on reload; never under ,warp; never at 1536x830.
// Run: bash fg.sh drive <dir> journeys/phone-banner.cjs   (args from fg.sh: <chrome> <base url> <dir>)
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const p = await br.newPage();
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} }); // a fresh profile is a first visit; dedication.cjs owns the overlay
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const shot = n => p.screenshot({ path: `${dir}/phone-banner-${n}.png` });
  const banner = () => p.$eval('#phone', el => ({ hidden: el.hidden, shown: el.getBoundingClientRect().height > 0 && getComputedStyle(el).display !== 'none',
    text: el.querySelector('p').textContent, stored: (() => { try { return localStorage.getItem('phone-banner'); } catch { return 'blocked'; } })() }));
  const open = async hash => { await p.goto('about:blank'); await p.goto(`${base}${hash}`, { waitUntil: 'networkidle0' }); };
  const forget = () => p.evaluate(() => localStorage.removeItem('phone-banner'));
  const battleUp = id => p.waitForFunction(i => document.querySelector('#splash').hidden && location.hash.startsWith('#' + i) && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 }, id).then(() => true, () => false);

  await p.setViewport({ width: 390, height: 844 });
  await open('');
  let b = await banner(); await shot('1-phone-start');
  ok(b.shown && /made for a desktop or laptop/.test(b.text), `390x844 start screen shows the banner (shown ${b.shown}, stored ${b.stored})`);
  await p.click('#phone-ok'); b = await banner(); await shot('2-phone-continued');
  ok(!b.shown && b.stored === 'dismissed', `Continue anyway hides it and stores the choice (shown ${b.shown}, stored ${b.stored})`);
  await p.reload({ waitUntil: 'networkidle0' }); b = await banner();
  ok(!b.shown, `it stays hidden on reload (shown ${b.shown}, stored ${b.stored})`);

  await forget(); await open('#sidi-bou-zid');
  ok(await battleUp('sidi-bou-zid'), '#sidi-bou-zid opens the battle at 390x844');
  b = await banner(); await shot('3-phone-battle');
  ok(b.shown, `390x844 battle shows the banner (shown ${b.shown}, stored ${b.stored})`);
  await p.click('#phone-ok'); b = await banner();
  ok(!b.shown && b.stored === 'dismissed', `Continue anyway hides it over the battle (shown ${b.shown}, stored ${b.stored})`);

  await forget(); await open('#cowpens@07:30,play,warp');
  ok(await battleUp('cowpens'), '#cowpens@07:30,play,warp opens at 390x844');
  b = await banner();
  ok(!b.shown && b.stored === null, `a ,warp screenshot run never shows it (shown ${b.shown}, stored ${b.stored})`);

  await p.setViewport({ width: 1536, height: 830 });
  await forget(); await open(''); b = await banner(); await shot('4-desktop-start');
  ok(!b.shown && b.stored === null, `1536x830 start screen never shows it (shown ${b.shown}, stored ${b.stored})`);
  await open('#sidi-bou-zid');
  ok(await battleUp('sidi-bou-zid'), '#sidi-bou-zid opens the battle at 1536x830');
  b = await banner();
  ok(!b.shown, `1536x830 battle never shows it (shown ${b.shown}, stored ${b.stored})`);
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
