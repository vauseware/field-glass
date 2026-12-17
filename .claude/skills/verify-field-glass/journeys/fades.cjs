// Every take that plays to its end fades out (tailFade in sound.js; Dave, 2026-12-14): on the real page, with ?sound.
// Sidi Bou Zid, the briefing, plays its scripted sounds: each scripted take that plays once carries an end fade of a
// quarter of what is heard, at most 1.5 s, and pausing play stops a held scripted sound without a page error. Kasserine
// plays its Stuka strike: each aircraft pass carries that end fade, and the drone sweeps and the held layers set their
// own fades and carry none.
// Run: bash fg.sh drive <dir> journeys/fades.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const open = async link => {
    await p.goto('about:blank'); await p.goto(`${base}?sound#${link}`, { waitUntil: 'networkidle0', timeout: 60000 });
    await p.waitForFunction(() => window.fg && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.click('#play');
    await p.waitForFunction(() => fg.sound()?.loaded > 0, { timeout: 30000 });
  };
  // Sidi Bou Zid: the scripted sounds play as the narrator reads their cues.
  await open('sidi-bou-zid@1943-02-14T09:56');
  await p.waitForFunction(() => fg.sound().log.filter(e => e.layer === 'script').length >= 2, { timeout: 120000, polling: 500 }).catch(() => {});
  await p.screenshot({ path: `${dir}/fades.png` });
  const s = await p.evaluate(() => fg.sound());
  await p.click('#play'); // pause: held sounds stop
  await new Promise(r => setTimeout(r, 1500));
  const after = await p.evaluate(() => fg.sound());
  // Kasserine: the Stukas strike Combat Command B from 16:30 to 16:50.
  await open('kasserine@1943-02-21T16:31');
  await p.waitForFunction(() => { const l = fg.sound().log.filter(e => e.layer === 'air'); return l.some(e => e.tail > 0) && l.some(e => e.tail === 0); }, { timeout: 60000, polling: 250 }).catch(() => {});
  await p.screenshot({ path: `${dir}/fades-kasserine.png` });
  const k = await p.evaluate(() => fg.sound());

  const air = k.log.filter(e => e.layer === 'air'), script = s.log.filter(e => e.layer === 'script');
  const heldLayers = [...s.log, ...k.log].filter(e => ['hooves', 'transport', 'rumble'].includes(e.layer));
  for (const e of [...air, ...script, ...heldLayers]) console.log(`INFO ${e.layer} ${e.take} tail ${e.tail} s`);
  const passes = air.filter(e => e.tail > 0), sweeps = air.filter(e => e.tail === 0);
  ok(passes.length > 0 && sweeps.length > 0, `Kasserine's Stukas play (${air.length} voices: ${passes.length} passes, ${sweeps.length} drone sweeps)`);
  ok(passes.every(e => e.tail > 0 && e.tail <= 1.5), `each aircraft pass fades out at its end (${passes.map(e => e.tail).join(', ') || 'no passes'}), and the drone sweeps take no end fade`);
  const once = script.filter(e => e.tail > 0);
  ok(script.length >= 2 && once.length > 0, `Sidi Bou Zid's scripted takes play, and the ones played once carry an end fade (${once.length} of ${script.length})`);
  ok(once.every(e => e.tail <= 1.5), 'no end fade is over 1.5 s');
  ok(heldLayers.every(e => e.tail === 0), `the held layers keep their own crossfades and take no end fade (${heldLayers.length} voices)`);
  ok(after.holding === 0 && after.strikes === 0, `pausing stops the held scripted sounds (holding ${after.holding}, strikes ${after.strikes})`);
  ok(errs.length === 0, `no page errors${errs.length ? `: ${errs.join(' | ')}` : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL ${e.stack}`); process.exit(1); });
