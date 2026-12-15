// A band of real ground round the map (ADR-0037). For each moment, a Follow frame at the map's edge in a battle with a
// band.json: open it playing with Follow on, enter immersive mode by i, and let the tilt settle. The view holds the full
// tilt, the camera it shows is Follow's own (within 1 m), every point of the window's border lands on ground the view
// keeps to (the band inside its fade: no paper and no wall), and some of it lands past the map's edge, on the band. Then
// pause and take a still. Run it with tag `before` on a build without the band for the before stills: there the view
// keeps to the map, so the checks of the full tilt and the band fail, and the stills show the slide.
// Headless Chrome draws WebGL on the Mac mini's GPU only when asked (--use-angle=metal); look at the stills.
// Run: bash fg.sh drive <dir> journeys/immersive-band.cjs [id@time ...] [tag]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, ...rest] = process.argv.slice(2);
const tag = rest.length && !rest.at(-1).includes('@') ? rest.pop() : 'after';
const MOMENTS = rest.length ? rest : [ // one pilot per war, each a moment whose action is near the map's edge
  'saratoga@1777-09-19T09:05', // Three columns: Burgoyne's right near the north edge, the Hudson running on past it
  'lundys-lane@1814-07-25T18:05', // Drummond, in the north-west corner
  'gettysburg@1863-07-01T15:05', // Barlow's Knoll, near the north edge
  'somme@1916-07-01T07:40', // Gommecourt, in the north-west corner
  'bastogne@1944-12-19T10:35', // Noville, near the north edge
];
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 }, FULL = 50;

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
    await wait(1500); // the tilt eases to its aim, if it has one below the full tilt
    const s = await p.evaluate(() => ({ three: fg.three(), cam: fg.state().cam }));
    const off = Math.hypot(s.three.cam.x - s.cam.x, s.three.cam.y - s.cam.y), angle = s.three.angle ?? FULL;
    ok(angle > FULL - 0.05, `${id}: the view holds the full tilt (${angle.toFixed(1)}°)`);
    ok(off <= 1 && Math.abs(s.three.cam.zoom / s.cam.zoom - 1) < 1e-3, `${id}: the camera shown is Follow's own (${off.toFixed(1)} m from it, ${(s.three.cam.zoom / s.cam.zoom).toFixed(3)} times as close)`);
    await p.evaluate(() => document.querySelector('#play').click()); await wait(400);
    const E = (await (await fetch(`${base}battles/${id}/battle.json`)).json()).extent, keep = s.three.keep ?? E;
    const edge = await p.evaluate(() => { // the farthest east, west, north or south that each point of the window's border lands
      const out = [];
      for (let i = 0; i <= 40; i++) for (const [x, y] of [[innerWidth * i / 40, 0], [innerWidth * i / 40, innerHeight], [0, innerHeight * i / 40], [innerWidth, innerHeight * i / 40]]) {
        const g = fg.ground(x, y); out.push(Math.max(Math.abs(g[0]), Math.abs(g[1])));
      }
      return out;
    });
    const far = Math.max(...edge);
    ok(far <= keep / 2 + 1, `${id}: every edge of the window shows ground short of the band's fade, no paper and no wall (its border at most ${Math.round(far - E / 2)} m past the map's edge, the fade begins ${Math.round((keep - E) / 2)} m past it)`);
    ok(far > E / 2, `${id}: and the window shows the band past the map's edge (${edge.filter(d => d > E / 2).length} of ${edge.length} border points)`);
    await p.screenshot({ path: `${dir}/immersive-band-${id}-${tag}.png` });
  }
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})();
