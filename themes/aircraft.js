// Plan views from the former war skins. The nose points up. Each wing spans 30 CSS pixels.
import { airPhase, airReach } from '../sim.js';

const shapes = {
  bomber: [[4.5,-15,-2,-6,1,0,-2,6,1,15,-2], [3.6,0,-12,0,12], [2.4,-5,11,5,11]],
  transport: [[3.6,-15,1,-5,-2,5,-2,15,1], [3.6,0,-9,0,11], [2.4,-5,10,5,10],
    [3,-4,-5,-4,-1], [3,4,-5,4,-1]],
  glider: [[4.5,-15,-2,15,-2], [4,0,-9,0,11], [2.7,-5,10,5,10]],
  biplane: [[4.5,-14,-3,14,-3], [2,-12,1,12,1], [3,0,-9,0,11], [3,-5,10,5,10], [1,-3,-11,3,-11]],
};

export function aircraft(g, art, kind) {
  g.lineCap = 'round'; g.lineJoin = 'round';
  for (const grow of [3, 0]) {
    g.strokeStyle = grow ? art.halo : art.ink;
    for (const [width, x, y, ...points] of shapes[kind]) {
      g.lineWidth = width + grow;
      g.beginPath(); g.moveTo(x, y);
      for (let i = 0; i < points.length; i += 2) g.lineTo(points[i], points[i + 1]);
      g.stroke();
    }
  }
}

// A string of bursts along the run. The flash gives way to a widening puff of smoke.
function bursts(g, radius, phase) {
  for (let i = -2; i <= 2; i++) {
    const age = phase - .48 - i * .037;
    if (age < 0 || age > .42) continue;
    const x = (i % 2) * radius * .19, y = -i * radius * .39;
    const r = 4 + 24 * age;
    g.globalAlpha = .76 * (1 - age / .42);
    g.fillStyle = '#443c34';
    g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
    if (age > .09) continue;
    g.fillStyle = '#fff1ae'; g.strokeStyle = '#c54a18'; g.lineWidth = 2;
    g.beginPath(); g.arc(x, y, r * .78, 0, Math.PI * 2); g.fill(); g.stroke();
  }
}

// Fix the route once. A drop follows its heading through the middle of the zone.
export function routes(b, war) {
  const routes = [];
  for (const f of b.features) {
    if (f.type !== 'airstrike' && f.type !== 'drop') continue;
    const strike = f.type === 'airstrike', h = (f.h ?? 0) * Math.PI / 180;
    const center = axis => f.zone.reduce((sum, p) => sum + p[axis], 0) / f.zone.length;
    const at = strike ? f.at : [center(0), center(1)];
    const kind = strike ? (war === 'ww1' ? 'biplane' : 'bomber') : (f.kind === 'para' ? 'transport' : 'glider');
    routes.push({ f, at, kind, h, strike });
  }
  return routes;
}

// Keep smoke under the ground signs. Fly over the lettering without moving it each frame.
export function flights(g, { sheet, t, sx, sy, z, clock }, stamp) {
  if (!sheet.routes.length) return;
  const art = sheet.art, planes = [];
  const phase = airPhase(matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : clock) % 1;
  for (const { f, at, kind, h, strike } of sheet.routes) {
    if (t < f.from || t >= f.until) continue;
    const x = sx(at[0]), y = sy(at[1]);
    const reach = strike ? airReach(f, z) : 300;
    if (strike) {
      g.save(); g.translate(x, y); g.rotate(h);
      bursts(g, (f.spread ?? 150) * z, phase);
      g.restore();
    }
    const sprite = stamp(sheet, 'aircraft:' + kind, () => [40, 40, ctx => aircraft(ctx, art, kind)]);
    const d = (2 * phase - 1) * reach;
    for (let i = 0; i < (strike ? 3 : Math.min(3, f.craft)); i++) {
      const across = [0, -38, 38][i], along = d - (i ? 32 : 0);
      planes.push({ sprite, h, x: x + Math.sin(h) * along + Math.cos(h) * across,
        y: y - Math.cos(h) * along + Math.sin(h) * across });
    }
  }
  if (!planes.length) return;
  return () => {
    const scale = g.getTransform().a;
    for (const p of planes) {
      g.save(); g.translate(p.x, p.y); g.rotate(p.h);
      g.globalAlpha = Math.min(1, phase * 12, (1 - phase) * 12);
      g.shadowColor = 'rgba(30,25,20,.27)';
      g.shadowOffsetX = 13 * scale; g.shadowOffsetY = 17 * scale;
      g.drawImage(p.sprite.image, -20, -20, 40, 40);
      g.restore();
    }
  };
}
