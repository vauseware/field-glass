// Immersive mode in 3D (ADR-0028): entering tilts the view and leaving tilts it back, with play and the clock running
// on; a click on a unit in the tilted view picks it; under reduced motion the change is at once; with the Settings
// switch off immersive mode stays overhead, and the switch is remembered. Then a still of each skin, and one by night.
// The tilted view keeps to the map (ADR-0030): in every still, at the opening shot's wide frame, zoomed right out and
// dragged to a corner, the window's border lands on the map, and a drag back moves the view at once. A battle with a band
// of real ground round its map keeps to the band instead, short of its fade (ADR-0037).
// Headless Chrome draws WebGL on the Mac mini's GPU only when asked (--use-angle=metal); look at the stills.
// Run: bash fg.sh drive <dir> journeys/immersive-3d.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 };
const STILLS = ['cowpens@07:30', 'kings-mountain@15:20', 'new-orleans@1815-01-08T07:30', 'gettysburg@1863-07-03T15:20', 'somme@07:40', 'omaha-beach@07:30', 'bunker-hill@1775-06-17T01:00'];

(async () => {
  const animated = await require('./animated.cjs')(base);
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  const open = async hash => {
    await p.goto('about:blank'); await p.goto(animated(hash), { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready);
  };
  const three = () => p.evaluate(() => fg.three()), clock = () => p.evaluate(() => fg.state().t);
  const tilted = v => p.waitForFunction(v => fg.three().tilt === v, { timeout: 15000 }, v).then(() => true, () => false);
  // How far inside the map's edge the window's border lands, in metres. Below zero the view looks past the map. Where the
  // battle has a band of real ground round its map (ADR-0037), the edge is the band's, inside its fade.
  const inside = async id => {
    const E = (await p.evaluate(() => fg.three().keep)) ?? (await (await fetch(`${base}battles/${id}/battle.json`)).json()).extent;
    return p.evaluate(E => {
      let m = Infinity;
      for (let i = 0; i <= 40; i++) for (const [x, y] of [[innerWidth * i / 40, 0], [innerWidth * i / 40, innerHeight], [0, innerHeight * i / 40], [innerWidth, innerHeight * i / 40]]) {
        const g = fg.ground(x, y); m = Math.min(m, E / 2 - Math.max(Math.abs(g[0]), Math.abs(g[1])));
      }
      return m;
    }, E);
  };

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
    const m = await inside(name);
    ok(m >= 0, `${name}: the map reaches every edge of the window (the border lands ${m.toFixed(0)} m inside the map)`);
  }

  // 6: the tilted view keeps to the map at the opening shot's wide frame, zoomed right out and dragged to a corner
  await open('cowpens,opening');
  await p.evaluate(() => document.querySelector('#immersive-btn').click());
  await tilted(1); await wait(300);
  let m = await inside('cowpens'), v = await p.evaluate(() => ({ cam: fg.state().cam, seen: fg.three().cam, opening: !!fg.state().opening }));
  ok(v.opening && m >= 0 && v.seen.zoom > v.cam.zoom, `held on the opening shot's whole field (zoom ${v.cam.zoom.toFixed(3)}), the tilted view comes closer (${v.seen.zoom.toFixed(3)}) and the map reaches every edge (${m.toFixed(0)} m inside)`);
  await p.screenshot({ path: `${dir}/immersive-3d-opening.png` });
  await open('cowpens@07:30,play,warp');
  await p.evaluate(() => document.querySelector('#play').click()); await p.keyboard.press('i');
  await tilted(1); await wait(300);
  await p.mouse.move(768, 415);
  for (let i = 0; i < 30; i++) { await p.mouse.wheel({ deltaY: 200 }); await wait(15); }
  await wait(300);
  m = await inside('cowpens'); const out = (await three()).cam;
  ok(m >= 0, `zoomed right out, the map still reaches every edge (zoom ${out.zoom.toFixed(3)}, ${m.toFixed(0)} m inside)`);
  await p.screenshot({ path: `${dir}/immersive-3d-out.png` });
  await p.mouse.wheel({ deltaY: -200 }); await wait(300);
  const closer = (await three()).cam;
  ok(closer.zoom > out.zoom * 1.1, `and one notch in zooms the view at once (${out.zoom.toFixed(3)} to ${closer.zoom.toFixed(3)})`);
  for (let i = 0; i < 4; i++) { await p.mouse.wheel({ deltaY: -200 }); await wait(15); }
  const drag = async (dx, dy) => { await p.mouse.move(768, 415); await p.mouse.down(); await p.mouse.move(768 + dx, 415 + dy, { steps: 8 }); await p.mouse.up(); await wait(300); };
  for (let i = 0; i < 4; i++) await drag(-700, -380); // towards the south-east corner
  m = await inside('cowpens'); const cornered = (await three()).cam;
  ok(m >= 0 && cornered.x > 100 && cornered.y < -100, `dragged to the south-east corner, the map still reaches every edge (camera ${cornered.x.toFixed(0)}, ${cornered.y.toFixed(0)}; ${m.toFixed(0)} m inside)`);
  await p.screenshot({ path: `${dir}/immersive-3d-corner.png` });
  await drag(60, 0);
  const back = (await three()).cam;
  ok(cornered.x - back.x > 5, `and a short drag back moves the view at once (${(cornered.x - back.x).toFixed(0)} m west)`);
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
