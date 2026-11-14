// A steady camera: play a stretch of a battle with Follow on, record the camera every frame, and count how often the zoom
// turns round and how often the view jolts. Saves a frame every half second and the camera's path as JSON, for a before
// and after.
// Run: bash fg.sh drive <dir> journeys/motion.cjs <battle id> <time, as in a screenshot link> [seconds=30] [tag=id]
const puppeteer = require('puppeteer-core');
const fs = require('fs');
const [exe, base, dir, id = 'cowpens', at = '07:00', secs = '30', tag = id] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(`${base}#${id}@${at}`, { waitUntil: 'networkidle0' });
  ok(await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 }).then(() => true, () => false), `#${id}@${at} opens the battle`);
  await p.click('#play'); await wait(4000); // let Follow settle on the moment before the recording starts
  await p.evaluate(() => { window.rec = []; (function tick(now) { const s = fg.state(); rec.push([now / 1000, s.t, s.cam.x, s.cam.y, s.cam.zoom]); requestAnimationFrame(tick); })(performance.now()); });
  for (let i = 0; i < 2 * +secs; i++) { await p.screenshot({ path: `${dir}/motion-${tag}-${String(i).padStart(3, '0')}.png` }); await wait(430); }
  const { rec, follow, playing } = await p.evaluate(() => ({ rec, ...fg.state() }));
  fs.writeFileSync(`${dir}/motion-${tag}.json`, JSON.stringify(rec));

  let turns = 0, jolts = 0, travel = 0, pivot = Math.log(rec[0][4]), far = pivot, dir2 = 0, v = null;
  for (let i = 1; i < rec.length; i++) {
    const [s, , x, y, zoom] = rec[i], [s0, , x0, y0, zoom0] = rec[i - 1], dt = Math.max(1e-3, s - s0), z = Math.log(zoom);
    travel += Math.abs(z - Math.log(zoom0));
    if (!dir2) { if (Math.abs(z - pivot) > Math.log(1.04)) { dir2 = Math.sign(z - pivot); far = z; } }
    else if ((z - far) * dir2 > 0) far = z;
    else if ((far - z) * dir2 > Math.log(1.04)) { turns++; pivot = far; dir2 = -dir2; far = z; }
    const u = [((x - x0) * zoom) / dt, ((y - y0) * zoom) / dt, ((z - Math.log(zoom0)) * 720) / dt];
    if (v && Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]) / dt > 3000) jolts++;
    v = u;
  }
  const span = rec.at(-1)[0] - rec[0][0], battle = rec.at(-1)[1] - rec[0][1];
  ok(follow && playing && rec.length > 10 * +secs, `recorded ${rec.length} frames over ${span.toFixed(1)} s of play (${Math.round(battle)} s of battle) with Follow on`);
  ok(turns <= 1, `the zoom turns round ${turns} time${turns === 1 ? '' : 's'} by 4% or more (at most 1); it travels ${(travel / Math.LN2).toFixed(2)} doublings`);
  ok(jolts <= 2, `the view jolts ${jolts} time${jolts === 1 ? '' : 's'}, its speed changing faster than 3000 px/s² (at most 2)`);
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
