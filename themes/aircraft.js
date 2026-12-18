// Half silhouettes, from the nose to the tail. The same outline casts the shadow.
import { airPhase, airReach, liftFor, flightAt, trooperAt, shadowDistance } from '../sim.js';

const wings = {
  bomber: [2,-4, 7,-2, 17,-5, 18,-2, 17,0, 7,4, 2,2],
  fighter: [2,-5, 15,-4, 18,-2, 17,1, 13,2, 2,4],
  transport: [2,-5, 4,-5, 4,-8, 7,-8, 7,-4, 18,-1, 18,1, 16,3, 2,3],
  twin: [2,-5, 5,-5, 5,-9, 8,-9, 8,-4, 17,-2, 18,1, 16,2, 2,4],
  glider: [2,-5, 14,-5, 18,-4, 18,-1, 14,0, 2,0],
  biplane: [2,-6, 17,-6, 18,-5, 18,0, 15,0, 15,3, 2,3],
};
const outlines = {};
for (const [kind, wing] of Object.entries(wings)) {
  const side = [1,-13, 2,-11, ...wing, 1,10, 6,11, 6,13, 1,13];
  const path = [0,-13, ...side, 0,15];
  for (let i = side.length - 2; i >= 0; i -= 2) path.push(-side[i], side[i+1]);
  outlines[kind] = path;
}
export function strikeKind(war, f) {
  if (war === 'ww1') return 'biplane';
  if (f.aircraft === 'Ju 88') return 'twin';
  return ['Ju 87', 'F4U Corsair'].includes(f.aircraft) ? 'bomber' : 'fighter';
}

export function aircraft(g, art, kind) {
  const path = outlines[kind], twin = kind === 'transport' || kind === 'twin', glider = kind === 'glider';
  g.save(); g.lineJoin = 'round';
  g.beginPath();
  for (let i = 0; i < path.length; i += 2) g.lineTo(path[i], path[i+1]);
  g.closePath();
  g.strokeStyle = art.halo; g.lineWidth = 3.5; g.stroke();
  g.strokeStyle = art.ink; g.lineWidth = 1; g.stroke();
  const paint = g.createLinearGradient(-5,0,6,0);
  paint.addColorStop(0, art.ink);
  paint.addColorStop(.45, glider ? '#9e996d' : twin ? '#787960' : '#617078');
  paint.addColorStop(1, art.ink);
  g.fillStyle = paint; g.fill(); g.clip();
  g.fillStyle = '#fff2c9';
  for (const side of [-1,1]) {
    if (kind === 'transport' || glider) {
      for (const x of [9,12]) g.fillRect(side*x - .75,-6,1.5,11);
    } else {
      g.beginPath(); g.arc(side*12,-1,1.3,0,Math.PI*2); g.fill();
    }
  }
  if (kind === 'biplane') g.fillRect(-18,-.5,36,1);
  g.fillStyle = '#16282d'; g.fillRect(-1.3,-8,2.6,6);
  g.fillStyle = '#b3d4db'; g.fillRect(-1,-7,2,2);
  g.fillStyle = '#e0a449'; g.fillRect(-1.5,10,3,4);
  g.restore();
  if (!glider) {
    g.fillStyle = art.ink; g.globalAlpha *= .6;
    for (const x of twin ? [-5.5,5.5] : [0]) {
      g.beginPath(); g.ellipse(x, twin ? -9 : -14, 5, .85, 0, 0, Math.PI*2); g.fill();
    }
  }
}

export function canopy(g) {
  g.beginPath(); g.arc(0,0,6,0,Math.PI*2);
  g.fillStyle = '#fff9e4'; g.fill(); g.strokeStyle = '#3e4539'; g.lineWidth = 1; g.stroke();
  g.strokeStyle = '#a59d80'; g.lineWidth = .65;
  for (let i = 0; i < 8; i++) {
    g.rotate(Math.PI/4); g.beginPath(); g.moveTo(0,0); g.quadraticCurveTo(1,3,0,6); g.stroke();
  }
  g.fillStyle = '#55594a'; g.beginPath(); g.arc(0,0,1,0,Math.PI*2); g.fill();
}
outlines.canopy = Array.from({length:12}, (_,i) => [6*Math.cos(i*Math.PI/6),6*Math.sin(i*Math.PI/6)]).flat();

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

// Subdivide the wings so a slope can bend the shadow without bending the aircraft.
function shadow(g, V, p) {
  const { dem } = V.sheet, { z } = V, path = outlines[p.kind];
  const cos = Math.cos(p.h) * p.scale / z, sin = Math.sin(p.h) * p.scale / z;
  const altitude = Math.max(p.level, dem.sample(dem.Z,p.x,p.y) + 70);
  g.beginPath();
  for (let i = 0; i < path.length; i += 2) {
    const j = (i+2) % path.length, dx = path[j]-path[i], dy = path[j+1]-path[i+1];
    const steps = Math.ceil(Math.hypot(dx,dy)*p.scale/4);
    for (let k = 0; k < steps; k++) {
      const u = path[i]+dx*k/steps, v = path[i+1]+dy*k/steps;
      const x = p.x + cos*u - sin*v, y = p.y - sin*u - cos*v;
      const ground = dem.sample(dem.Z,x,y);
      const d = shadowDistance(dem,x,y,ground + p.height*(altitude-ground)) * .7071;
      g.lineTo(V.sx(x+d),V.sy(y-d));
    }
  }
  g.closePath(); g.fillStyle = 'rgba(31,28,23,.26)'; g.fill();
}

export function routes(b, war) {
  return b.features.filter(f => f.type === 'airstrike' || f.type === 'drop').map(f => ({
    f, h: (f.h ?? 0)*Math.PI/180, lift: liftFor(f), kind: strikeKind(war,f),
  }));
}

// An unwrapped pass number keeps the previous formation flying while the next
// enters. Stop admitting flights at the end of the raid. A seek clears the tail.
function raid(g, V, route, add) {
  const { f, h, kind } = route, { t, clock, z, W, H, sheet, safe } = V;
  if (t < f.from) return;
  const active = t < f.until, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!active && (still || route.seek !== V.seek || route.last == null)) return;
  const [x,y] = f.at, cx = V.sx(x), cy = V.sy(y), dx = Math.sin(h), dy = Math.cos(h);
  const phase = airPhase(still ? 0 : clock), spacing = 2*airReach(f,z);
  if (active) {
    g.save(); g.translate(cx,cy); g.rotate(h);
    bursts(g, (f.spread ?? 150)*z, phase % 1);
    g.restore();
    route.seek = V.seek;
    route.last = null;
  }
  const level = sheet.dem.sample(sheet.dem.Z,x,y) + 440;
  const reach = Math.hypot(W,H) + Math.hypot(cx-W/2,cy-H/2) + 120;
  const first = Math.ceil(phase - .5 - reach/spacing);
  const last = Math.floor(phase - .5 + reach/spacing);
  for (let n = first; n <= (active ? last : Math.min(last,route.last)); n++) {
    const d = (phase - .5 - n)*spacing;
    for (const wing of [0,-1,1]) {
      const along = d - (wing ? 38 : 0), across = wing*44;
      const u = dx*along + dy*across, v = dy*along - dx*across;
      if (active && cx+u > safe.l-24 && cx+u < safe.r+24 && cy-v > -24 && cy-v < safe.b+24) route.last = n;
      add(kind,x+u/z,y+v/z,h,level,1,1);
    }
  }
}

function drop(g, V, route, add, stamp) {
  const { t,z,sx,sy,sheet } = V, { lift, h } = route;
  // Beyond this distance even the last tow has cleared the far corner.
  const travel = (V.B.extent*Math.SQRT2 + 4000)/lift.runs[0].speed;
  if (t < lift.runs[0].release - travel || t > Math.max(lift.formed,route.f.until + travel)) return;
  for (const run of lift.runs) {
    const p = flightAt(run,t);
    const level = sheet.dem.sample(sheet.dem.Z,run.x,run.y) + 320;
    add('transport',p.x,p.y,h,level,1,1);
    if (run.para || t >= lift.formed) continue;
    if (p.attached && Math.abs(sx(p.x)) < V.W + 620*z + 60 && Math.abs(sy(p.y)) < V.H + 620*z + 60) {
      g.strokeStyle = sheet.art.ink; g.lineWidth = 1;
      g.beginPath(); g.moveTo(sx(p.x),sy(p.y)); g.lineTo(sx(p.gx),sy(p.gy)); g.stroke();
    }
    const size = Math.min(.7, Math.max(.24, 27*z/36));
    add('glider',p.gx,p.gy,h+p.turn,level,p.height,size + (.92-size)*p.height);
  }
  if (t < route.f.air[0] || t >= lift.formed) return;
  g.save();
  g.strokeStyle = 'rgba(255,251,226,.8)'; g.lineWidth = 2;
  g.beginPath();
  for (const m of lift.men) {
    if (!m.run.para || t < m.down) continue;
    const x = sx(m.x), y = sy(m.y);
    g.moveTo(x,y); g.lineTo(x+4,y-2);
  }
  g.stroke();
  const size = Math.min(8,Math.max(4,25*z));
  const troop = stamp(sheet,'trooper',() => [8,8,ctx => {
    ctx.canvas.dataset.aircraft = 'trooper';
    ctx.fillStyle = sheet.art.halo; ctx.beginPath(); ctx.arc(0,0,4,0,Math.PI*2); ctx.fill();
    ctx.fillStyle = sheet.art.ink; ctx.beginPath(); ctx.arc(0,0,3,0,Math.PI*2); ctx.fill();
    ctx.fillStyle = '#a39d70'; ctx.beginPath(); ctx.arc(-.5,-.7,1.5,0,Math.PI*2); ctx.fill();
  }]);
  for (const m of lift.men) {
    const p = trooperAt(m,t);
    if (!p) continue;
    if (p.height) {
      const level = sheet.dem.sample(sheet.dem.Z,m.run.x,m.run.y)+320;
      add('canopy',p.x,p.y,0,level,p.height,(.9+.5*p.height)*Math.min(1,(1-p.height)*10));
    } else {
      g.drawImage(troop.image,sx(p.x)-size/2,sy(p.y)-size/2,size,size);
    }
  }
  g.restore();
}

// Shadows and landed gliders lie under the unit signs. Aircraft cross above the lettering.
export function flights(g,V,stamp) {
  const { sheet, sx, sy, safe, z } = V;
  if (!sheet.routes.length) return;
  const planes = [];
  function add(kind,x,y,h,level,height,scale) {
    const X = sx(x), Y = sy(y), pad = 30 + z*Math.max(0,level-sheet.dem.zmin)*height;
    if (!scale || X < safe.l-pad || X > safe.r+pad || Y < -pad || Y > safe.b+pad) return;
    const sprite = stamp(sheet,'aircraft:'+kind,() => [40,40,ctx => {
      ctx.canvas.dataset.aircraft = kind;
      if (kind === 'canopy') canopy(ctx);
      else aircraft(ctx,sheet.art,kind);
    }]);
    const p = { kind,x,y,h,level,height,scale,sprite };
    if (height) planes.push(p);
    else draw(p);
  }
  function draw(p) {
    g.save(); g.translate(sx(p.x),sy(p.y)); g.rotate(p.h); g.scale(p.scale,p.scale);
    g.drawImage(p.sprite.image,-20,-20,40,40);
    g.restore();
  }
  for (const route of sheet.routes) {
    if (route.lift) drop(g,V,route,add,stamp);
    else raid(g,V,route,add);
  }
  for (const plane of planes) shadow(g,V,plane);
  planes.sort((a,b) => a.height-b.height);
  return () => { for (const plane of planes) draw(plane); };
}
