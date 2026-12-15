// What flies in immersive mode's tilted view (ADR-0031): an aircraft keeps its shape over relief while its shadow lies
// on the ground, and the men and gliders that have come down lie on the ground too. Stills of an air strike past
// Mount Suribachi, a biplane strike at Saint-Mihiel, a glider landing and a parachute drop at Arnhem and a night drop at
// Sainte-Mère-Église, each flat, part tilted and tilted, with the aircraft held at the same moments of their pass. Needs the GPU; look at the stills.
// Run: bash fg.sh drive <dir> journeys/immersive-air.cjs [tag]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, tag = 'air'] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 };
// [link, the map point to bring to the middle (metres), wheel notches in, the real seconds of the aircraft's pass to hold]
const STILLS = [
  ['iwo-jima@1945-02-21T07:50', [-1500, -1100], 2, [2.8, 3.1, 3.9, 4.3]],
  ['saint-mihiel@1918-09-12T15:01', [-6500, -200], 3, [2.2, 2.8, 3.4]],
  ['arnhem@1944-09-17T13:20', null, 0, [2, 6]],
  ['arnhem@1944-09-17T13:52', [-4300, 1000], 3, [2, 6]],
  ['sainte-mere-eglise@1944-06-06T01:47', null, 0, [2]],
];

(async () => {
  const animated = await require('./animated.cjs')(base);
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  const tilted = v => p.waitForFunction(v => fg.three().tilt === v, { timeout: 15000 }, v).then(() => true, () => false);
  const fps = () => p.evaluate(() => new Promise(done => { let n = 0; const a = performance.now(); const f = () => { n++; performance.now() - a < 2000 ? requestAnimationFrame(f) : done(n / 2); }; requestAnimationFrame(f); }));

  for (const [at, mid, notches, clocks] of STILLS) {
    const name = at.split('@')[0] + '-' + at.slice(-5).replace(':', '');
    await p.goto('about:blank'); await p.goto(animated(at+',play,warp'), { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready);
    await p.evaluate(() => document.querySelector('#play').click()); // pause: the aircraft hold where fg.air puts them
    if (mid) { // wheel in on the point, then drag it to the middle of the window
      const at0 = await p.evaluate(([x, y]) => { const c = fg.state().cam; return [(x - c.x) * c.zoom + innerWidth / 2, (c.y - y) * c.zoom + innerHeight / 2]; }, mid);
      await p.mouse.move(at0[0], at0[1]);
      for (let i = 0; i < notches; i++) { await p.mouse.wheel({ deltaY: -250 }); await wait(60); }
      await p.mouse.down(); await p.mouse.move(LAPTOP.width / 2, LAPTOP.height / 2, { steps: 8 }); await p.mouse.up(); await wait(100);
    }
    await p.evaluate(s => fg.air(s), clocks[0]); await wait(150);
    await p.screenshot({ path: `${dir}/${tag}-${name}-flat.png` });
    await p.keyboard.press('i'); await wait(700);
    await p.screenshot({ path: `${dir}/${tag}-${name}-tilting.png` });
    const done = await tilted(1); await wait(300);
    for (const [i, s] of clocks.entries()) {
      await p.evaluate(s => fg.air(s), s); await wait(250);
      await p.screenshot({ path: `${dir}/${tag}-${name}-${i + 1}.png` });
    }
    const rate = await fps(), s = await p.evaluate(() => fg.three());
    ok(done && rate >= 30 && s.level === 0, `${name} tilts with aircraft up at ${rate} frames a second, full quality (level ${s.level}); look at ${tag}-${name}-*.png`);
  }
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
