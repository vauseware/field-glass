// How steady the replay looks, measured on every battle as it plays by default (Follow and Time-lapse on, chapter
// speeds): the Follow camera, the dots inside each unit, and the changes of formation. Positions are never judged
// here; they are the record (ADR-0001). Run: node tools/motion-audit.mjs [battle ids] [--json out.json] [--worst n]
//
//   aim jumps   frames where Follow's aim moves more than 40 px or 8% of zoom in one frame
//   pumps       zoom reversals of 4% or more that come within 20 s of the one before: out and back in
//   zoom travel the sum of every zoom change, in doublings; a steady camera travels little
//   reflow      dot-metres a second that dots move inside their own unit while its state holds
//   snaps       changes of state where the frontage jumps by more than a third in one frame
import { readFileSync, writeFileSync } from 'node:fs';
import { normalizeBattle, unitAt, shape, dots, eventAt, advance, defaultSpeed, followBox, followAim, easeCam } from '../sim.js';

const W = 1440, H = 900, CLEAR = { l: 10, t: 10, r: 1430, b: 770 }, DT = 1 / 30;
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); return i < 0 ? null : args.splice(i, 2)[1]; };
const jsonOut = opt('--json'), worstN = +(opt('--worst') ?? 3);
const index = JSON.parse(readFileSync('battles/index.json', 'utf8')).filter(e => !args.length || args.includes(e.id));

function follow(state, cam, b, t, ahead, dt) {
  const bx = followBox(state, b, t, ahead, dt);
  if (!bx) return null;
  const aim = followAim(b, bx, CLEAR, W, H);
  easeCam(cam, aim, dt);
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
  for (let i = 0; i < 400; i++) follow(state, cam, b, t, (lapsing ? b.lapse : speed) * 4, 0.1);

  const jumps = [], pumps = [], snaps = [], reflows = new Map();
  let aimWas = null, travel = 0, pivot = Math.log(cam.zoom), dir = 0, far = pivot, farAt = t, farSecs = 0, pivotSecs = -Infinity, reflow = 0, unitSecs = 0;
  const was = new Map(), buf = [];

  while (t < b.endT) {
    const ev = eventAt(b, t);
    if (ev !== cur) { cur = ev; speed = ev?.speed ?? defaultSpeed(b); }
    [t, lapsing] = advance(b, t, DT, speed, true);
    secs += DT; frame++;
    const z0 = Math.log(cam.zoom), aim = follow(state, cam, b, t, (lapsing ? b.lapse : speed) * 4, DT);
    if (aim && aimWas) {
      const px = Math.hypot(aim.x - aimWas.x, aim.y - aimWas.y) * aim.zoom, dz = Math.abs(Math.log(aim.zoom / aimWas.zoom));
      if (px > 40 || dz > Math.log(1.08)) jumps.push({ t, px: Math.round(px), zoom: +Math.exp(dz).toFixed(2) });
    }
    aimWas = aim ?? aimWas;
    const z = Math.log(cam.zoom);
    travel += Math.abs(z - z0);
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
      if (prev && prev.state !== p.state && Math.max(F, prev.F) / Math.max(1, Math.min(F, prev.F)) > 4 / 3)
        snaps.push({ t, unit: u.id, change: `${prev.state} to ${p.state}`, from: Math.round(prev.F), to: Math.round(F) });
      if (prev && prev.state === p.state) {
        let m = 0;
        for (let i = 0; i < n; i += 2) m += Math.hypot(d[i] - prev.d[i], d[i + 1] - prev.d[i + 1]);
        reflow += m; unitSecs += 3 * DT;
        if (m / (3 * DT) > (reflows.get(u.id)?.rate ?? 0)) reflows.set(u.id, { t, unit: u.id, rate: Math.round(m / (3 * DT)) });
      }
      was.set(u, { state: p.state, F, d: d.slice() });
    }
  }
  const kinds = {};
  for (const s of snaps) kinds[s.change] = (kinds[s.change] ?? 0) + 1;
  const top = (list, key) => [...list].sort((p, q) => q[key] - p[key]).slice(0, worstN).map(x => ({ ...x, link: link(id, x.t), t: undefined }));
  return { id, secs: Math.round(secs), jumps: jumps.length, pumps: pumps.length, travel: +(travel / Math.LN2).toFixed(2), reflow: +(reflow / secs).toFixed(1), snaps: snaps.length, kinds,
    worst: { jumps: top(jumps, 'px'), pumps: top(pumps, 'swing'), reflow: top([...reflows.values()], 'rate'), snaps: top(snaps.map(s => ({ ...s, ratio: +(Math.max(s.from, s.to) / Math.max(1, Math.min(s.from, s.to))).toFixed(1) })), 'ratio') } };
}

const rows = index.map(e => audit(e.id)), sum = k => rows.reduce((s, r) => s + r[k], 0);
console.log('battle              play s  aim jumps  pumps  zoom travel  reflow m/s  snaps');
for (const r of rows) console.log(`${r.id.padEnd(18)} ${String(r.secs).padStart(7)} ${String(r.jumps).padStart(10)} ${String(r.pumps).padStart(6)} ${r.travel.toFixed(2).padStart(12)} ${r.reflow.toFixed(1).padStart(11)} ${String(r.snaps).padStart(6)}`);
console.log(`${'all'.padEnd(18)} ${String(sum('secs')).padStart(7)} ${String(sum('jumps')).padStart(10)} ${String(sum('pumps')).padStart(6)} ${sum('travel').toFixed(2).padStart(12)} ${(rows.reduce((s, r) => s + r.reflow * r.secs, 0) / sum('secs')).toFixed(1).padStart(11)} ${String(sum('snaps')).padStart(6)}`);
const kinds = {};
for (const r of rows) for (const [k, n] of Object.entries(r.kinds)) kinds[k] = (kinds[k] ?? 0) + n;
console.log('\nsnaps by change of state:', Object.entries(kinds).sort((p, q) => q[1] - p[1]).map(([k, n]) => `${k} ${n}`).join(', ') || 'none');
if (worstN) for (const r of rows) for (const [k, list] of Object.entries(r.worst)) for (const x of list) console.log(`  ${k.padEnd(7)} ${x.link}  ${JSON.stringify({ ...x, link: undefined })}`);
if (jsonOut) writeFileSync(jsonOut, JSON.stringify(rows, null, 1));
