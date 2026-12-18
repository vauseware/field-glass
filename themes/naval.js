// Plan views on the north-up sheets. The bow points up in each stamp.
import { train } from './gunfire.js';
import { landingAt, shipLength, navalFire } from '../sim.js';
import { isShip } from '../sound.js';
import { clamp } from './paint.js';

function box(g,x,y,w,h,c) {
  g.fillStyle = c; g.fillRect(x,y,w,h);
}
function circle(g,x,y,r,c) {
  g.fillStyle = c; g.beginPath(); g.arc(x,y,r,0,2*Math.PI); g.fill();
}

export function shipKind(u, war) {
  if (!isShip(u)) return null;
  if (/floating batter/i.test(u.name)) return 'battery';
  if (war === 'revolution' || war === 'war-of-1812') return 'sail';
  if (war === 'civil-war') return /double-turreted/i.test(u.name) ? 'twin' : /monitor/i.test(u.name) ? 'monitor' : 'steam';
  if (/\bLST\b/.test(u.name)) return 'lst';
  if (/transport/i.test(u.name)) return 'transport';
  return 'destroyer';
}

// Earlier battles put a battery over a five-point hull. The guns face
// the shore. The bow can face along it. Pair them once, by station.
export function fleet(b,war) {
  const vessels = new Map(), hulls = [];
  for (const u of b.units) {
    const kind = shipKind(u,war);
    if (kind) vessels.set(u,{ kind, stations:[] });
  }
  const fire = navalFire(b,[...vessels.keys()]);
  if (war === 'ww2' || war === 'ww1') return { vessels, hulls, fire };
  for (const f of b.features) {
    if (f.type !== 'ship' || f.poly.length !== 5) continue;
    const [a,,bow,,e] = f.poly;
    const dx = bow[0] - (a[0]+e[0])/2, dy = bow[1] - (a[1]+e[1])/2;
    const x = bow[0]-dx/2, y = bow[1]-dy/2;
    const hull = { x,y, heading:Math.atan2(dx,dy), length:Math.hypot(dx,dy), from:f.from, until:f.until };
    for (const [u,v] of vessels) {
      if (u.keys.some(k => k.state !== 'hidden' && Math.hypot(x-k.x,y-k.y) < 3)) {
        v.stations.push(hull);
        break;
      }
    }
    hulls.push(hull);
  }
  return { vessels, hulls, fire };
}

function onStation(h,t) {
  return !(t < h.from || t >= h.until);
}

export function shipPose(v,u,z,t) {
  const p = u.pose;
  const hull = v.stations.find(h => onStation(h,t) && Math.hypot(h.x-p.x,h.y-p.y) < 3);
  if (hull) hull.occupied = true;
  const length = hull?.length ?? shipLength(u);
  const size = clamp(31 + 1.45*length*z, 44, 120);
  return { size, heading:hull?.heading ?? p.h*Math.PI/180 };
}

// Ships without a battery of their own keep the size of their charted hull.
export function moored(g,V) {
  for (const h of V.sheet.hulls) {
    if (!h.occupied && onStation(h,V.t)) {
      const art = V.sheet.art, scale = h.length*V.z/76;
      g.save(); g.translate(V.sx(h.x),V.sy(h.y)); g.rotate(h.heading); g.scale(scale,scale);
      ship(g,art.war === 'civil-war'?'steam':'sail',art.ink,art.halo);
      g.restore();
    }
    h.occupied = false;
  }
}

export function ship(g, kind, color, halo, trained = false) {
  const wood = kind === 'sail' || kind === 'battery', square = kind === 'lst' || kind === 'battery';
  const dark = '#192c34', bright = '#ede9d8', steel = '#9baeb1';
  g.lineJoin = 'round';
  g.beginPath();
  g.moveTo(-5,35); g.quadraticCurveTo(-9,30,-8,-14);
  if (square) { g.lineTo(-7,-34); g.lineTo(7,-34); g.lineTo(8,-14); }
  else { g.quadraticCurveTo(-7,-26,0,-39); g.quadraticCurveTo(7,-26,8,-14); }
  g.quadraticCurveTo(9,30,5,35); g.closePath();
  g.strokeStyle = halo; g.lineWidth = 5; g.stroke();
  g.strokeStyle = color; g.lineWidth = 2.8; g.stroke();
  const deck = g.createLinearGradient(-8,0,8,0);
  deck.addColorStop(0,wood?'#ebc18b':'#b4c5ca');
  deck.addColorStop(.55,wood?'#ae7946':'#738e99');
  deck.addColorStop(1,wood?'#674024':'#354953');
  g.fillStyle = deck; g.fill();
  box(g,-5,-21,1,48,wood?'#f1c987':'#b3c4c5');
  box(g,4,-21,1,48,dark);
  function turret(y,dir,r) {
    if (!trained) for (const x of [-1.2,1.2]) box(g,x-.7,y,1.4,dir*(r+5),dark);
    circle(g,0,y,r,dark); circle(g,-.5,y-.5,r-1,steel);
    box(g,-1.5,y-1,3,2,bright);
  }
  function bridge(y) {
    box(g,-6,y,12,10,dark); box(g,-6,y,11,8,bright);
    box(g,-4,y+1,8,2,dark); box(g,-3,y+4,6,3,steel);
  }
  function funnel(y) {
    circle(g,0,y,4.3,bright); circle(g,0,y,3.3,dark); circle(g,0,y,1.9,'#090e14');
  }
  if (wood) {
    for (let y=-18;y<27;y+=5) for (const x of [-9,5]) box(g,x,y,4,1.6,dark);
    if (kind === 'sail') {
      box(g,-.8,-43,1.6,70,dark);
      for (const y of [-15,2,20]) {
        box(g,-12,y,24,1.8,dark);
        g.fillStyle = '#fff2cc'; g.beginPath(); g.moveTo(-11,y);
        g.quadraticCurveTo(0,y-9,11,y); g.closePath(); g.fill();
        circle(g,0,y,2.1,dark);
      }
    }
  } else if (kind === 'destroyer') {
    turret(-24,-1,3.6); turret(-15,-1,4);
    bridge(-10); funnel(5); funnel(15); turret(25,1,4);
    for (const x of [-7,5]) {
      box(g,x,2,2,13,dark); box(g,x,2,1.4,10,bright);
      circle(g,x+1,19,1.7,dark);
    }
    box(g,-9,-1,18,1.3,dark); circle(g,0,-1,1.8,bright);
  } else if (kind === 'monitor' || kind === 'twin') {
    turret(-15,-1,7); bridge(-6); funnel(9);
    if (kind === 'twin') turret(21,1,6);
    else box(g,-4,20,8,5,dark);
  } else if (kind === 'steam') {
    box(g,-6,-22,12,43,'#b89261');
    for (const x of [-10,6]) {
      box(g,x,-6,4,17,dark);
      for (let y=-4; y<11; y+=3) box(g,x,y,4,1,steel);
    }
    bridge(-16); funnel(0); funnel(12);
  } else {
    for (const y of [-23,-10,3]) {
      box(g,-4,y,8,10,dark); box(g,-3,y+1,6,8,steel);
    }
    if (kind === 'lst') box(g,-6,-34,12,4,bright);
    else for (const x of [-6,5]) box(g,x,-17,1,25,bright);
    bridge(15); funnel(28);
  }
}

export function drawShip(g,V,stamp,u,x,y,color,size,kind) {
  const p = u.pose, art = V.sheet.art, scale = size/76;
  const trained = !!p.aim;
  const sprite = stamp(V.sheet,'ship:'+kind+color+trained,()=>[32,92,ctx=>{
    ctx.canvas.dataset.vessel = kind;
    ship(ctx,kind,color,art.halo,trained);
  }]);
  g.save(); g.translate(x,y); g.rotate(u.screen.a); g.scale(scale,scale);
  if (p.moving) wake(g, V.t, 34, 8);
  g.drawImage(sprite.image,-16,-46,32,92);
  g.restore();
  if (trained) train(g,p,u.screen.a,kind,scale,x,y);
  if (p.fire || p.state === 'firing' || p.state === 'surrender') {
    g.save(); g.translate(x,y);
    if (p.state === 'surrender') g.rotate(-Math.PI/4);
    const bar = p.state === 'surrender' ? 0 : size*(.16 + Math.abs(Math.cos(u.screen.a))*.38) + 4;
    box(g,-11,bar-2,22,5,art.halo); box(g,-10,bar-1,20,3,color);
    g.restore();
  }
}

// Foam from the bow and a broken trail astern. Battle time holds the ripples on pause.
function wake(g,t,stern,beam) {
  const ripple = ((t % 45)+45)%45/45;
  const wash = g.createLinearGradient(0,stern,0,stern+60);
  wash.addColorStop(0,'rgba(248,255,250,.85)');
  wash.addColorStop(1,'rgba(248,255,250,0)');
  g.fillStyle = wash;
  g.beginPath(); g.moveTo(-beam/2,stern-2); g.lineTo(-beam,stern+60);
  g.lineTo(beam,stern+60); g.lineTo(beam/2,stern-2); g.fill();
  g.strokeStyle = wash; g.lineWidth = 1.6;
  g.beginPath();
  for (const d of [-1,1]) {
    g.moveTo(0,-stern); g.quadraticCurveTo(d*beam,-stern,d*(beam+1),0);
    for (let i=0; i<4; i++) {
      const n = i+ripple;
      g.moveTo(d*(beam+1+n*2),n*14);
      g.quadraticCurveTo(d*(beam+2+n*2),n*14+3,d*(beam+2+n*2),n*14+9);
    }
  }
  g.stroke();
}

export function landingCraft(g,kind,load,open) {
  const lvt = kind === 'lvt', rim = '#223741', light = '#e3ebdf';
  g.lineJoin = 'round';
  g.beginPath(); g.roundRect(-6,-13,12,26,lvt?2:1);
  g.strokeStyle = light; g.lineWidth = 3; g.stroke();
  g.fillStyle = lvt ? '#626a4d' : '#74878b'; g.fill();
  g.strokeStyle = rim; g.lineWidth = 1.6; g.stroke();
  if (lvt) for (const x of [-8,5]) {
    box(g,x,-11,3,23,rim);
    for (let y=-10; y<=11; y+=3) box(g,x,y,3,1,'#acb699');
  }
  box(g,-4.5,-10,9,16,rim);
  box(g,-3.5,-9,7,14,lvt?'#494e39':'#536066');
  box(g,-4,7,8,4,light); box(g,-3,8,6,2,rim);
  box(g,-5,-13,10,2,light);
  if (open && !lvt) {
    box(g,-5,-18,10,7,rim); box(g,-4,-17,8,6,'#b2b9ad');
    for (const y of [-16,-14,-12]) box(g,-4,y,8,.7,rim);
  }
  for (let i=0; i<load; i++) {
    const x = i%2 ? 2 : -2, y = 3-4*Math.floor(i/2);
    circle(g,x,y,1.8,'#172626'); circle(g,x-.3,y-.4,1.35,'#d6c993');
  }
}

export function landings(g,V,stamp) {
  const { sheet, sx, sy, t, z, safe } = V;
  const frames = [];
  for (const f of sheet.landings) {
    const frame = landingAt(f,t);
    if (!frame) continue;
    frames.push(frame);
    for (const c of frame.craft) {
      const x = sx(c.x), y = sy(c.y);
      if (x < safe.l-100 || x > safe.r+100 || y < -100 || y > safe.b+100) continue;
      const load = Math.ceil(8*c.load), open = c.age >= 5 && !c.leaving;
      const sprite = stamp(sheet,f.kind+load+open,()=>[20,38,ctx=>{
        ctx.canvas.dataset.vessel = f.kind;
        landingCraft(ctx,f.kind,load,open);
      }]);
      const scale = clamp(f.kind === 'boat' ? .35 + z*.95 : .3 + z*.65, .42, 1.25);
      g.save(); g.translate(x,y); g.rotate(c.heading); g.scale(scale,scale);
      // The planned point is the ramp, so the hull stays seaward of it.
      g.translate(0,13);
      // Thin the empty tracks as the men clear the surf. A whole
      // battalion of parked vehicles can otherwise mask the waterline.
      if (f.kind === 'lvt') g.globalAlpha = clamp(1-(c.age-60)/120,.23,1);
      if (c.wake) wake(g,t-c.age*.25,13,7);
      g.drawImage(sprite.image,-10,-19,20,38);
      g.restore();
    }
  }
  for (const frame of frames) for (const m of frame.troops) {
    const size = clamp(3+6*z,3.8,8), x = sx(m.x), y = sy(m.y);
    if (x < safe.l-10 || x > safe.r+10 || y < 0 || y > safe.b+10) continue;
    const sprite = stamp(sheet,m.wet?'wader':'ashore',()=>[14,14,ctx=>{
      ctx.canvas.dataset.vessel = m.wet?'wader':'ashore';
      if (m.wet) {
        ctx.strokeStyle = '#f5fffd'; ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.ellipse(0,0,6,4.5,0,0,2*Math.PI); ctx.stroke();
      }
      circle(ctx,0,0,4,m.wet?'#ecfcff':sheet.art.halo);
      circle(ctx,0,0,3,'#212922');
      if (!m.wet) {
        box(ctx,-4,-1,8,2,'#353d2f');
        box(ctx,2,-5,1,9,'#24231e');
      }
      circle(ctx,-.3,-.6,2,'#ada87e'); circle(ctx,-.8,-1.2,.8,'#e4daac');
    }]);
    g.drawImage(sprite.image,x-size,y-size,2*size,2*size);
  }
}
