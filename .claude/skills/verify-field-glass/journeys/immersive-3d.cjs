// Immersive mode in 3D (ADR-0028): entering tilts the view and leaving tilts it back, with play and the clock running
// on; a click on a unit in the tilted view picks it; under reduced motion the change is at once; with the Settings
// switch off immersive mode stays overhead, and the switch is remembered. Then a still of each skin, and one by night.
// Headless Chrome draws WebGL on the Mac mini's GPU only when asked (--use-angle=metal); look at the stills.
// Run: bash fg.sh drive <dir> journeys/immersive-3d.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 };
const STILLS = ['cowpens@07:30', 'kings-mountain@15:20', 'new-orleans@1815-01-08T07:30', 'gettysburg@1863-07-03T15:20', 'somme@07:40', 'omaha-beach@07:30', 'bunker-hill@1775-06-17T01:00'];

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  const open = async hash => {
    await p.goto('about:blank'); await p.goto(`${base}#${hash}`, { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready);
  };
  const three = () => p.evaluate(() => fg.three()), clock = () => p.evaluate(() => fg.state().t);
  const tilted = v => p.waitForFunction(v => fg.three().tilt === v, { timeout: 15000 }, v).then(() => true, () => false);

  // 1: in by i, the view tilts; play runs on; out by i, it tilts back
  await open('cowpens@07:30,play');
  let s = await three();
  ok(!s.built && !s.on && s.tilt === 0, `before immersive mode the 3D view is not built and three.js is not loaded (built ${s.built})`);
  const t0 = await clock();
  await p.keyboard.press('i'); await wait(600);
  s = await three();
  ok(s.built && s.on && s.tilt > 0 && s.tilt < 1, `0.6 s after i the view is part tilted (${s.tilt.toFixed(2)})`);
  ok(await tilted(1), 'the view reaches its full tilt');
  const gl = await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl'), d = g?.getExtension('WEBGL_debug_renderer_info'); return d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : 'unknown'; });
  const fps = await p.evaluate(() => new Promise(done => { let n = 0; const a = performance.now(); const f = () => { n++; performance.now() - a < 2000 ? requestAnimationFrame(f) : done(n / 2); }; requestAnimationFrame(f); }));
  s = await three();
  ok(fps >= 30 && s.level === 0, `${fps} frames a second at full quality (level ${s.level}) on ${gl}`);
  ok(await clock() > t0, 'the clock runs on through the tilt');
  await p.screenshot({ path: `${dir}/immersive-3d-1-tilted.png` });

  // 2: a click on a unit in the tilted view picks it; a click on its name does too
  await p.evaluate(() => document.querySelector('#play').click()); // pause, so the unit stands still under the pointer; Space would press Leave immersive, which has the focus
  for (const id of ['howard', 'legioncav']) {
    const at = await p.evaluate(id => fg.at(id), id);
    if (!at) { ok(false, `${id} is in the tilted view`); continue; }
    await p.mouse.click(at[0], at[1] + 6); await wait(100);
    const got = await p.evaluate(() => fg.state().selected);
    ok(got === id, `a click where ${id} stands (${at.map(Math.round)}) picks it (${got})`);
  }
  await p.keyboard.press('i');
  ok(await tilted(0), 'i again tilts the view back to overhead');
  s = await three();
  ok(!s.on, 'and the 3D view is put away');
  await p.screenshot({ path: `${dir}/immersive-3d-2-back.png` });

  // 3: reduced motion changes at once
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await p.keyboard.press('i'); await wait(150);
  ok((await three()).tilt === 1, 'under reduced motion the view is tilted at once');
  await p.keyboard.press('i'); await wait(150);
  ok((await three()).tilt === 0, 'and overhead at once');
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);

  // 4: the switch off keeps immersive mode overhead, and is remembered
  await p.evaluate(() => document.querySelector('#three-d').click());
  await p.keyboard.press('i'); await wait(1200);
  s = await three();
  ok(s.tilt === 0 && !s.on && await p.evaluate(() => document.body.classList.contains('immersive')), 'with 3D in immersive mode off, immersive mode stays overhead');
  ok(await p.evaluate(() => localStorage.getItem('fieldglass.3d')) === 'off', 'the switch is stored as fieldglass.3d');
  await open('cowpens@07:30');
  ok(!(await p.evaluate(() => document.querySelector('#three-d').checked)), 'and off after a reload');
  await p.evaluate(() => document.querySelector('#three-d').click());

  // 5: a still of each skin, and Bunker Hill by night
  for (const at of STILLS) {
    await open(`${at},play,warp`);
    await p.evaluate(() => document.querySelector('#play').click()); await p.keyboard.press('i');
    const done = await tilted(1); await wait(300);
    const name = at.split('@')[0];
    await p.screenshot({ path: `${dir}/immersive-3d-${name}.png` });
    ok(done, `${name} tilts (look at immersive-3d-${name}.png)`);
  }
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
