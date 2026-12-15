// Near the map's edge the tilted view lowers its tilt before it slides (ADR-0036). For each moment: open it playing with
// Follow on, enter immersive mode by i, and watch the tilt for a few seconds. Each frame's tilt stays between the floor
// and the full tilt and never jumps; the map reaches every edge of the window; and where the tilt is between the floor
// and the full tilt, the camera shown is within a few metres of Follow's. At the floor or the full tilt the journey
// reports how far it slid. Then pause and take a still. On a build before ADR-0036,
// fg.three() has no angle: the journey reads it as the full tilt and reports the slide, so the same run gives the
// "before" stills.
// Headless Chrome draws WebGL on the Mac mini's GPU only when asked (--use-angle=metal); look at the stills.
// Run: bash fg.sh drive <dir> journeys/immersive-edge.cjs [id@time ...] [tag]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, ...rest] = process.argv.slice(2);
const tag = rest.length && !rest.at(-1).includes('@') ? rest.pop() : 'after';
const MOMENTS = rest.length ? rest : ['saratoga@1777-10-07T17:29', 'somme@1916-07-01T16:04', 'bastogne@1944-12-26T16:20', 'cowpens@07:30'] // the motion audit's `low` frames, and one in the middle of the map;
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 }, FLOOR = 30, FULL = 50;

(async () => {
  const animated = await require('./animated.cjs')(base);
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  for (const m of MOMENTS) {
    const id = m.split('@')[0];
    await p.goto('about:blank'); await p.goto(animated(m+',play'), { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready);
    await wait(1500); // Follow settles on the moment
    await p.keyboard.press('i');
    await p.waitForFunction(() => fg.three().tilt === 1, { timeout: 15000 });
    // Every frame until the tilt has held still for 1 s (at least 4 s, at most 12): the tilt shown, and how far the camera
    // shown is from Follow's, in metres.
    const run = await p.evaluate(() => new Promise(done => {
      const out = [];
      const f = now => { // the frame's own time, as app.js steps the clock and the tilt by it
        const s = fg.three(), c = fg.state().cam;
        out.push({ ms: now, angle: s.angle ?? 50, off: Math.hypot(s.cam.x - c.x, s.cam.y - c.y), zoom: s.cam.zoom / c.zoom });
        const held = out.filter(r => now - r.ms < 1000), span = Math.max(...held.map(r => r.angle)) - Math.min(...held.map(r => r.angle));
        now - out[0].ms < 4000 || (span > 0.05 && now - out[0].ms < 12000) ? requestAnimationFrame(f) : done(out);
      };
      requestAnimationFrame(f);
    }));
    let step = 0;
    for (let i = 1; i < run.length; i++) step = Math.max(step, Math.abs(run[i].angle - run[i - 1].angle) / Math.min(0.1, Math.max(1e-3, (run[i].ms - run[i - 1].ms) / 1000)));
    const last = run.at(-1), lo = Math.min(...run.map(r => r.angle)), hi = Math.max(...run.map(r => r.angle));
    ok(lo >= FLOOR - 1e-6 && hi <= FULL + 1e-6, `${id}: the tilt stays between the floor and the full tilt (${lo.toFixed(1)}° to ${hi.toFixed(1)}°)`);
    ok(step <= 12.5, `${id}: it never changes faster than 12° a second (${step.toFixed(1)}°/s at most)`);
    if (tag !== 'before' && last.angle < FULL - 0.1 && last.angle > FLOOR + 0.1) ok(last.off < 5, `${id}: tilted ${last.angle.toFixed(1)}°, the camera shown is ${last.off.toFixed(1)} m from Follow's`);
    else console.log(`INFO ${id}: tilted ${last.angle.toFixed(1)}°, the camera shown is ${last.off.toFixed(1)} m from Follow's, ${last.zoom.toFixed(2)} times as close`);
    await p.evaluate(() => document.querySelector('#play').click()); await wait(400);
    const E = (await p.evaluate(() => fg.three().keep)) ?? (await (await fetch(`${base}battles/${id}/battle.json`)).json()).extent; // the band's, with one (ADR-0037)
    const inside = await p.evaluate(E => {
      let m = Infinity;
      for (let i = 0; i <= 40; i++) for (const [x, y] of [[innerWidth * i / 40, 0], [innerWidth * i / 40, innerHeight], [0, innerHeight * i / 40], [innerWidth, innerHeight * i / 40]]) {
        const g = fg.ground(x, y); m = Math.min(m, E / 2 - Math.max(Math.abs(g[0]), Math.abs(g[1])));
      }
      return m;
    }, E);
    ok(inside > -1, `${id}: the map, or its band, reaches every edge of the window (its border ${inside.toFixed(0)} m inside the edge)`);
    await p.screenshot({ path: `${dir}/immersive-edge-${id}-${tag}.png` });
  }
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})();
