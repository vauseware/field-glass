// How steady the replay looks, measured on every battle as it plays by default (Follow and Time-lapse on, chapter
// speeds): the Follow camera, the dots inside each unit, and the changes of formation. Positions are never judged
// here; they are the record (ADR-0001). Run: node tools/motion-audit.mjs [battle ids] [--json out.json] [--worst n]
//
//   aim jumps   frames where Follow's aim moves more than 40 px or 8% of zoom in one frame
//   jolts       frames where the camera's speed across the screen changes by more than 60 px/s at once
//   loose       how far out the camera sits from the tight fit of the action, as a factor; 1 is tight
//   cut         the share of frames with some of the action outside the window
//   pumps       zoom reversals of 4% or more that come within 20 s of the one before: out and back in
//   zoom travel the sum of every zoom change, in doublings; a steady camera travels little
//   hops        dots a minute that jump inside their own unit, by over 2% of its frontage and 1 m in a tenth of a second,
//               while it keeps its formation, at the playing speed
//   snaps       tenths of a second in which a unit's frontage jumps by more than 15 m and a quarter of the widest it
//               ever is, at the playing speed; `lapsed` counts the same while the time-lapse hurries the clock
//
// With --tilted it runs the tilted pass instead (docs/adr/0036-tilt-lowers-before-it-slides.md): immersive mode's view
// at the full tilt in a 1536 x 830 window, with Follow framing the whole window, as view3d.js shows it. For each Follow
// frame it finds the tilt shown and how far the shown camera is from the 2D camera, and, as it was before that ADR, the
// slide at the full tilt. The ground is the view's mesh, without its flat ponds, and the band of real ground round the
// map where the battle has one (docs/adr/0037-a-band-of-real-ground-round-the-map.md): then the view keeps to the square
// inside the band's fade, not to the map.
//
//   frames      Follow frames; `edge` of them the full tilt would slide
//   floor fits  frames whose camera keeps to the map at the floor tilt; `off` of those show a camera over 1 m from the
//               2D one, before this change and now, with the middle and the largest distance now
//   slide       the largest distance in metres from the 2D camera to the camera shown: at the full tilt (before) and now
//   worse       frames whose slide now is over 1 m larger than before; `big` of them where the 2D camera is too big for the
//               map at the full tilt. Before and now each ease the height they look at toward the ground under the camera
//               they show, so even at the same tilt their slides can differ a little; `worse` under the table names the
//               frame where now slides furthest past before
//   tilt        the lowest tilt shown, in degrees, and the share of frames below the full tilt
//   low         under the table, the frame with the lowest tilt that shows Follow's own camera where the full tilt slid it
//               over 50 m: where the change shows most
//   tilt jolts  frames where the tilt's speed changes by more than TILT_JOLT degrees a second at once; `fastest` its top speed
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { normalizeBattle, unitAt, shape, dots, eventAt, advance, defaultSpeed, lookAhead, actionBox, followBox, followAim, easeCam, terrainGrid, tiltFit, tiltAim, tiltShow, easeTilt, bandGround } from '../sim.js';

const W = 1440, H = 900, CLEAR = { l: 10, t: 10, r: 1430, b: 770 }, DT = 1 / 30;
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args.splice(i, 2)[1]; };
const tilted = args.includes('--tilted') && !!args.splice(args.indexOf('--tilted'), 1);
const jsonOut = opt('--json'), worstN = +(opt('--worst') ?? 3);
const index = JSON.parse(readFileSync('battles/index.json', 'utf8')).filter(e => !args.length || args.includes(e.id));

function follow(state, cam, b, t, ahead, dt, [w, h, clear] = [W, H, CLEAR]) {
  const bx = followBox(state, b, t, ahead, dt);
  if (!bx) return null;
  const aim = followAim(b, bx, clear, w, h, state.core);
  easeCam(state, cam, aim, dt);
  return aim;
}
const pad = n => String(n).padStart(2, '0');
function link(id, t) {
  const s = Math.floor(t), clock = `${pad(Math.floor((((s % 86400) + 86400) % 86400) / 3600))}:${pad(Math.floor((((s % 3600) + 3600) % 3600) / 60))}`;
  return Math.abs(t) < 366 * 86400 ? `#${id}@${clock}` : `#${id}@${new Date(s * 1000).toISOString().slice(0, 10)}T${clock}`;
}

function audit(id) {
  const b = normalizeBattle(JSON.parse(readFileSync(`battles/${id}/battle.json`, 'utf8')));
  let t = b.startT, cur, speed = defaultSpeed(b), lapsing = advance(b, t, 0, speed, true)[1], secs = 0, frame = 0;
  const cam = { x: 0, y: 0, zoom: Math.min(W, H) / b.extent }, state = {};
  for (let i = 0; i < 400; i++) follow(state, cam, b, t, lookAhead(b, t, speed, true), 0.1);

  const jumps = [], pumps = [], snaps = [], reflows = new Map();
  let aimWas = null, travel = 0, pivot = Math.log(cam.zoom), dir = 0, far = pivot, farAt = t, farSecs = 0, pivotSecs = -Infinity, reflow = 0;
  const was = new Map(), buf = [];
  const widest = new Map(b.units.map(u => [u, Math.max(1, ...u.keys.filter(k => k.state !== 'hidden').map(k => shape(u, k, b.menPerDot).F))]));
  let jolts = 0, vx = 0, vy = 0, vz = 0, loose = 0, cut = 0, framed = 0;

  while (t < b.endT) {
    const ev = eventAt(b, t);
    if (ev !== cur) { cur = ev; speed = ev?.speed ?? defaultSpeed(b); }
    [t, lapsing] = advance(b, t, DT, speed, true);
    secs += DT; frame++;
    const z0 = Math.log(cam.zoom), x0 = cam.x, y0 = cam.y, ahead = lookAhead(b, t, speed, true), aim = follow(state, cam, b, t, ahead, DT);
    if (aim && aimWas) {
      const px = Math.hypot(aim.x - aimWas.x, aim.y - aimWas.y) * aim.zoom, dz = Math.abs(Math.log(aim.zoom / aimWas.zoom));
      if (px > 40 || dz > Math.log(1.08)) jumps.push({ t, px: Math.round(px), zoom: +Math.exp(dz).toFixed(2) });
    }
    aimWas = aim ?? aimWas;
    const z = Math.log(cam.zoom);
    travel += Math.abs(z - z0);
    const ux = ((cam.x - x0) * cam.zoom) / DT, uy = ((cam.y - y0) * cam.zoom) / DT, uz = ((z - z0) * W) / 2 / DT;
    if (Math.hypot(ux - vx, uy - vy, uz - vz) > 60) jolts++;
    vx = ux; vy = uy; vz = uz;
    const raw = actionBox(b, t, ahead);
    if (raw) {
      framed++; loose += Math.log(followAim(b, raw, CLEAR, W, H).zoom / cam.zoom);
      const sx = x => (x - cam.x) * cam.zoom + W / 2, sy = y => (cam.y - y) * cam.zoom + H / 2, half = b.extent / 2, on = v => Math.max(-half, Math.min(half, v));
      if (sx(on(raw.x0)) < -1 || sx(on(raw.x1)) > W + 1 || sy(on(raw.y1)) < -1 || sy(on(raw.y0)) > H + 1) cut++;
    }
    if (dir === 0) { if (Math.abs(z - pivot) > Math.log(1.04)) { dir = Math.sign(z - pivot); far = z; farAt = t; farSecs = secs; } }
    else if ((z - far) * dir > 0) { far = z; farAt = t; farSecs = secs; }
    else if ((far - z) * dir > Math.log(1.04)) { // the zoom has turned round by 4%: the far point was a reversal
      if (farSecs - pivotSecs < 20) pumps.push({ t: farAt, swing: +Math.exp(Math.abs(far - pivot)).toFixed(2), after: +(farSecs - pivotSecs).toFixed(1) });
      pivot = far; pivotSecs = farSecs; dir = -dir; far = z; farAt = t; farSecs = secs;
    }

    if (frame % 3) continue;
    for (const u of b.units) {
      const p = unitAt(u, t), prev = was.get(u);
      if (!p) { was.delete(u); continue; }
      const { F } = shape(u, p, b.menPerDot);
      buf.length = 0;
      const d = dots(u, { ...p, x: 0, y: 0, h: 0 }, b.menPerDot, buf), n = Math.min(d.length, prev?.d.length ?? 0);
      if (prev && Math.abs(F - prev.F) > Math.max(15, widest.get(u) / 4))
        snaps.push({ t, lapsing, unit: u.id, change: prev.state === p.state ? `in ${p.state}` : `${prev.state} to ${p.state}`, from: Math.round(prev.F), to: Math.round(F) });
      if (prev && prev.state === p.state && p.from == null && !prev.forming && !lapsing) {
        let m = 0;
        for (let i = 0; i < n; i += 2) if (Math.hypot(d[i] - prev.d[i], d[i + 1] - prev.d[i + 1]) > Math.max(1, 0.02 * F)) m++;
        reflow += m;
        if (m > (reflows.get(u.id)?.dots ?? 0)) reflows.set(u.id, { t, unit: u.id, dots: m });
      }
      was.set(u, { state: p.state, forming: p.from != null, F, d: d.slice() });
    }
  }
  const kinds = {};
  const lapsed = snaps.filter(s => s.lapsing).length;
  snaps.splice(0, snaps.length, ...snaps.filter(s => !s.lapsing));
  for (const s of snaps) kinds[s.change] = (kinds[s.change] ?? 0) + 1;
  const top = (list, key) => [...list].sort((p, q) => q[key] - p[key]).slice(0, worstN).map(x => ({ ...x, link: link(id, x.t), t: undefined }));
  return { id, secs: Math.round(secs), jolts, loose: +Math.exp(loose / Math.max(1, framed)).toFixed(2), cut: +((100 * cut) / Math.max(1, framed)).toFixed(1), jumps: jumps.length, pumps: pumps.length, travel: +(travel / Math.LN2).toFixed(2), reflow: +((60 * reflow) / secs).toFixed(1), snaps: snaps.length, lapsed, kinds,
    worst: { jumps: top(jumps, 'px'), pumps: top(pumps, 'swing'), hops: top([...reflows.values()], 'dots'), snaps: top(snaps.map(s => ({ ...s, ratio: +(Math.max(s.from, s.to) / Math.max(1, Math.min(s.from, s.to))).toFixed(1) })), 'ratio') } };
}

// The tilted pass. Follow frames the whole window, as measureSafe gives it in immersive mode (ADR-0033). The view's
// numbers are view3d.js's and app.js's: a 30° field of view, 50° off overhead, the floor,
// heights 3 times, and the view half a mesh cell inside the edge.
const DEG = Math.PI / 180, TW = 1536, TH = 830, TCLEAR = { l: 0, t: 0, r: TW, b: TH }, TILT = 50 * DEG, FLOOR = 30 * DEG, FOV = 30 * DEG, EX = 3, TILT_JOLT = 2;
function mesh(b, terrain, band) { // the view's ground: its height at a point, the square the view keeps to, and the lowest and highest on its rim
  const E = b.extent, { Z, zmin, sample } = terrainGrid(terrain, E), nx = Math.min(256, terrain.cols), ny = Math.min(256, terrain.rows);
  const G = new Float32Array((nx + 1) * (ny + 1));
  for (let i = 0; i <= ny; i++) for (let j = 0; j <= nx; j++) {
    let z = sample(Z, -E / 2 + (E * j) / nx, E / 2 - (E * i) / ny);
    if (b.water != null && z <= b.water) z = b.water;
    G[i * (nx + 1) + j] = (z - zmin) * EX;
  }
  let lo = Infinity, hi = -Infinity;
  for (let i = 0; i <= ny; i++) for (let j = 0; j <= nx; j++) if (!i || !j || i === ny || j === nx) { lo = Math.min(lo, G[i * (nx + 1) + j]); hi = Math.max(hi, G[i * (nx + 1) + j]); }
  const height = (x, y) => {
    const fj = Math.max(0, Math.min(nx - 1e-3, ((x + E / 2) / E) * nx)), fi = Math.max(0, Math.min(ny - 1e-3, ((E / 2 - y) / E) * ny));
    const j = Math.floor(fj), i = Math.floor(fi), u = fj - j, v = fi - i, k = i * (nx + 1) + j;
    return (G[k] * (1 - u) + G[k + 1] * u) * (1 - v) + (G[k + nx + 1] * (1 - u) + G[k + nx + 2] * u) * v;
  };
  if (!band) return { lo, hi, height, keep: E, inset: E / 512 };
  const g = bandGround(b, terrain, band, EX, height, nx, ny);
  return { lo: g.lo, hi: g.hi, height: g.height, keep: g.keep, inset: E / 512 };
}
// app.js clampCam in immersive mode, whose clear rect is the whole window: zoom between the whole map and 12 px a metre,
// and the map's edge no further in than the window's.
function clamp(c, E) {
  c.zoom = Math.min(12, Math.max(Math.min(TW, TH) / E, c.zoom));
  const h = E / 2, fit = (v, lo, hi) => (lo > hi ? (lo + hi) / 2 : Math.max(lo, Math.min(hi, v)));
  c.x = fit(c.x, -h + TW / 2 / c.zoom, h - TW / 2 / c.zoom); c.y = fit(c.y, -h + TH / 2 / c.zoom, h - TH / 2 / c.zoom);
}
function tiltPass(id) {
  const b = normalizeBattle(JSON.parse(readFileSync(`battles/${id}/battle.json`, 'utf8'))), E = b.extent;
  const read = f => JSON.parse(readFileSync(`battles/${id}/${f}`, 'utf8')), win = [TW, TH, TCLEAR];
  const m = mesh(b, read('terrain.json'), existsSync(`battles/${id}/band.json`) ? read('band.json') : null), K = m.keep;
  let t = b.startT, cur, speed = defaultSpeed(b);
  const cam = { x: 0, y: 0, zoom: Math.min(TW, TH) / E }, state = {}, ease = {};
  for (let i = 0; i < 400; i++) { follow(state, cam, b, t, lookAhead(b, t, speed, true), 0.1, win); clamp(cam, E); }
  let frames = 0, edge = 0, fits = 0, off0 = 0, off = 0, offMax = 0, worseBig = 0, before = 0, now = 0, worse = 0, low = TILT, lowered = 0, jolts = 0, fastest = 0, v = 0, a = null, look = null, shown = cam, look0 = null, shown0 = cam;
  const worst = [], offs = [];
  while (t < b.endT) {
    const ev = eventAt(b, t);
    if (ev !== cur) { cur = ev; speed = ev?.speed ?? defaultSpeed(b); }
    [t] = advance(b, t, DT, speed, true);
    if (!follow(state, cam, b, t, lookAhead(b, t, speed, true), DT, win)) continue;
    clamp(cam, E);
    // The view eases the height it looks at toward the ground under the camera it showed. Before this change it showed
    // another camera, so that height is eased on its own.
    const h = m.height(shown.x, shown.y), h0 = m.height(shown0.x, shown0.y);
    look = look == null ? h : look + (h - look) * Math.min(1, DT * 2);
    look0 = look0 == null ? h0 : look0 + (h0 - look0) * Math.min(1, DT * 2);
    const o = { a: TILT, floor: FLOOR, fov: FOV, look, lo: m.lo, hi: m.hi, inset: m.inset };
    const was = a, full = tiltFit(cam, TW, TH, K, o), full0 = (shown0 = tiltFit(cam, TW, TH, K, { ...o, look: look0 }));
    a = easeTilt(ease, tiltAim(cam, TW, TH, K, o), DT, FLOOR, TILT);
    shown = tiltShow(cam, TW, TH, K, o, a);
    const slid = Math.hypot(shown.x - cam.x, shown.y - cam.y), slide0 = Math.hypot(full0.x - cam.x, full0.y - cam.y);
    frames++;
    if (slide0 > 0) edge++;
    if (full.zoom === cam.zoom) {
      const f = tiltFit(cam, TW, TH, K, { ...o, a: FLOOR });
      if (f.x === cam.x && f.y === cam.y) {
        fits++;
        if (slide0 > 1) off0++;
        if (slid > 1) { off++; offs.push(slid); if (slid > offMax) { offMax = slid; worst[0] = { kind: 'off', t, m: +slid.toFixed(1), tilt: +(a / DEG).toFixed(1) }; } }
      }
    }
    before = Math.max(before, slide0); now = Math.max(now, slid);
    if (slid > slide0 + 1) { worse++; if (!worst[2] || slid - slide0 > worst[2].more) worst[2] = { kind: 'worse', t, more: +(slid - slide0).toFixed(1), tilt: +(a / DEG).toFixed(1), before: Math.round(slide0) }; if (full0.zoom !== cam.zoom) worseBig++; }
    low = Math.min(low, a); if (a < TILT - 1e-9) lowered++;
    if (slid < 1 && slide0 > 50 && (!worst[1] || a < worst[1].tilt * DEG)) worst[1] = { kind: 'low', t, tilt: +(a / DEG).toFixed(1), before: Math.round(slide0) }; // where the change shows most
    if (was != null) { const u = (a - was) / DT / DEG; if (Math.abs(u - v) > TILT_JOLT) jolts++; v = u; fastest = Math.max(fastest, Math.abs(u)); }
  }
  offs.sort((p, q) => p - q);
  return { id, frames, edge, fits, off0, off, offMid: +(offs[offs.length >> 1] ?? 0).toFixed(1), offMax: +offMax.toFixed(1), worseBig, before: Math.round(before), now: Math.round(now), worse, low: +(low / DEG).toFixed(1), lowered: +((100 * lowered) / Math.max(1, frames)).toFixed(1), jolts, fastest: +fastest.toFixed(1),
    worst: worst.map(x => x && { ...x, link: link(id, x.t), t: undefined }) };
}
if (tilted) {
  const rows = index.map(e => tiltPass(e.id)), sum = k => rows.reduce((s, r) => s + r[k], 0);
  console.log('battle             frames    edge  floor fits  off before  off now  off mid m  off max m  slide before  slide now  worse  of them big  low tilt  lowered %  tilt jolts  fastest °/s');
  const line = r => `${r.id.padEnd(18)} ${String(r.frames).padStart(6)} ${String(r.edge).padStart(7)} ${String(r.fits).padStart(11)} ${String(r.off0).padStart(11)} ${String(r.off).padStart(8)} ${String(r.offMid).padStart(10)} ${String(r.offMax).padStart(10)} ${String(r.before).padStart(13)} ${String(r.now).padStart(10)} ${String(r.worse).padStart(6)} ${String(r.worseBig).padStart(12)} ${String(r.low).padStart(9)} ${String(r.lowered).padStart(10)} ${String(r.jolts).padStart(11)} ${String(r.fastest).padStart(12)}`;
  for (const r of rows) console.log(line(r));
  console.log(line({ id: 'all', frames: sum('frames'), edge: sum('edge'), fits: sum('fits'), off0: sum('off0'), off: sum('off'), offMid: '', worseBig: sum('worseBig'), offMax: Math.max(...rows.map(r => r.offMax)), before: Math.max(...rows.map(r => r.before)), now: Math.max(...rows.map(r => r.now)), worse: sum('worse'),
    low: Math.min(...rows.map(r => r.low)), lowered: +((100 * rows.reduce((s, r) => s + (r.lowered * r.frames) / 100, 0)) / sum('frames')).toFixed(1), jolts: sum('jolts'), fastest: Math.max(...rows.map(r => r.fastest)) }));
  if (worstN) for (const r of rows) for (const x of r.worst) if (x) console.log(`  ${x.kind.padEnd(7)} ${x.link}  ${JSON.stringify({ ...x, kind: undefined, link: undefined })}`);
  if (jsonOut) writeFileSync(jsonOut, JSON.stringify(rows, null, 1));
  process.exit(0);
}

const rows = index.map(e => audit(e.id)), sum = k => rows.reduce((s, r) => s + r[k], 0);
console.log('battle              play s  aim jumps  jolts  pumps  zoom travel  loose  cut %    hops/min  snaps  lapsed');
for (const r of rows) console.log(`${r.id.padEnd(18)} ${String(r.secs).padStart(7)} ${String(r.jumps).padStart(10)} ${String(r.jolts).padStart(6)} ${String(r.pumps).padStart(6)} ${r.travel.toFixed(2).padStart(12)} ${r.loose.toFixed(2).padStart(6)} ${r.cut.toFixed(1).padStart(6)} ${r.reflow.toFixed(1).padStart(11)} ${String(r.snaps).padStart(6)} ${String(r.lapsed).padStart(7)}`);
console.log(`${'all'.padEnd(18)} ${String(sum('secs')).padStart(7)} ${String(sum('jumps')).padStart(10)} ${String(sum('jolts')).padStart(6)} ${String(sum('pumps')).padStart(6)} ${sum('travel').toFixed(2).padStart(12)} ${(sum('loose') / rows.length).toFixed(2).padStart(6)} ${(sum('cut') / rows.length).toFixed(1).padStart(6)} ${(rows.reduce((s, r) => s + r.reflow * r.secs, 0) / sum('secs')).toFixed(1).padStart(11)} ${String(sum('snaps')).padStart(6)} ${String(sum('lapsed')).padStart(7)}`);
const kinds = {};
for (const r of rows) for (const [k, n] of Object.entries(r.kinds)) kinds[k] = (kinds[k] ?? 0) + n;
console.log('\nsnaps by change of state:', Object.entries(kinds).sort((p, q) => q[1] - p[1]).map(([k, n]) => `${k} ${n}`).join(', ') || 'none');
if (worstN) for (const r of rows) for (const [k, list] of Object.entries(r.worst)) for (const x of list) console.log(`  ${k.padEnd(7)} ${x.link}  ${JSON.stringify({ ...x, link: undefined })}`);
if (jsonOut) writeFileSync(jsonOut, JSON.stringify(rows, null, 1));
