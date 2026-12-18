// A ship's heading belongs to its hull. Each mount trains independently
// on the point ashore. Dimensions match the deck plans in naval.js.
import { salvosAt, shadowDistance } from '../sim.js';

const mounts = { destroyer:[-24,25,-15], monitor:[-15], twin:[-15,21] };
const turn = 2*Math.PI;
function mount(p, heading, kind, scale, i) {
  const turrets = mounts[kind];
  const dx = p.aim[0]-p.x, dy = p.y-p.aim[1];
  const c = Math.cos(heading), s = Math.sin(heading);
  const side = dx*c + dy*s > 0 ? 1 : -1;
  const across = turrets ? 0 : side*8;
  const along = turrets ? turrets[i%turrets.length] : [-13,2,17][i%3];
  const x = (across*c - along*s)*scale, y = (across*s + along*c)*scale;
  const angle = Math.atan2(dy,dx);
  return { x, y, angle, length:(turrets ? 13 : 5)*scale };
}

function disc(g,x,y,r,color) {
  g.fillStyle = color; g.beginPath(); g.arc(x,y,r,0,turn); g.fill();
}

export function train(g,p,heading,kind,scale,x,y) {
  const n = mounts[kind]?.length ?? 3;
  for (let i=0; i<n; i++) {
    const gun = mount(p,heading,kind,scale,i);
    g.save(); g.translate(x+gun.x,y+gun.y); g.rotate(gun.angle);
    const w = Math.max(1,scale);
    g.fillStyle = '#15262a'; g.fillRect(0,-1.55*w,gun.length,3.1*w);
    g.fillStyle = '#bec8bc'; g.fillRect(0,-.75*w,gun.length-1,w);
    if (mounts[kind]) disc(g,0,0,2.6*scale,'#e2e4ce');
    g.restore();
  }
}

// Stamps hold the glow and the soft edges of a puff. Animate the lobes,
// debris and shock front separately, without a canvas blur per shell.
function cloud(g,stamp,sheet,key,colors,x,y,r,alpha) {
  const sprite = stamp(sheet,'salvo:'+key,()=>[48,48,ctx=>{
    ctx.canvas.dataset.salvo = key;
    const grad = ctx.createRadialGradient(0,0,0,0,0,24);
    colors.forEach((color,i)=>grad.addColorStop(i/(colors.length-1),color));
    ctx.fillStyle = grad; ctx.fillRect(-24,-24,48,48);
  }]);
  g.globalAlpha = alpha;
  g.drawImage(sprite.image,x-r,y-r,r*2,r*2);
}
const flare = ['#ffffea','#ffed92','#ff9731cc','#ff601200'];
const powder = ['#fffdf1','#d3d6cdde','#65707300'];
const soil = ['#433a35','#6e5747e0','#b59c7400'];

function muzzle(g,V,stamp,r,age) {
  const { sx,sy,sheet } = V;
  const p = r.origin, gun = r.gun;
  const x = sx(p.x)+gun.x, y = sy(p.y)+gun.y;
  g.save(); g.translate(x,y); g.rotate(gun.angle); g.translate(gun.length,0);
  if (age < .28) {
    const strength = 1-age/.28;
    cloud(g,stamp,sheet,'flash',flare,4,0,9+11*strength,strength);
    g.fillStyle = '#fffce0'; g.beginPath();
    g.moveTo(-2,0); g.lineTo(7,-3); g.lineTo(6,-6); g.lineTo(23*strength,0);
    g.lineTo(7,5); g.lineTo(8,2); g.closePath(); g.fill();
  }
  const fade = Math.max(0,1-age/1.65);
  for (let i=0; i<4; i++) {
    const a = i*2.4 + r.drift;
    cloud(g,stamp,sheet,'powder',powder,6+age*13+Math.cos(a)*7*age,
      Math.sin(a)*(3+age*10),4+age*10,.76*fade);
  }
  g.restore();
}

function shell(g,V,stamp,r,f) {
  const { sx,sy,z,sheet } = V, { dem } = sheet, p = r.origin, gun = r.gun;
  const x0 = sx(p.x)+gun.x+Math.cos(gun.angle)*gun.length;
  const y0 = sy(p.y)+gun.y+Math.sin(gun.angle)*gun.length;
  const dx = sx(r.x)-x0, dy = sy(r.y)-y0;
  const span = Math.hypot(dx,dy), lift = Math.min(68,span*.145);
  const point = k => [x0+k*dx,y0+k*dy-4*lift*k*(1-k)];
  const [x,y] = point(f), tail = Math.min(f, .16, 49/Math.max(1,span));
  const [tx,ty] = point(f-tail), [mx,my] = point(f-tail/2);
  g.save();
  // The shell rises above the straight ground track. Trace its shadow
  // into the same relief grid as an aircraft's.
  const wx = r.x + (x-sx(r.x))/z, wy = r.y - (y+4*lift*f*(1-f)-sy(r.y))/z;
  const height = dem.sample(dem.Z,p.x,p.y)*(1-f)+dem.sample(dem.Z,r.x,r.y)*f+4*lift*f*(1-f)/z;
  const offset = shadowDistance(dem,wx,wy,height)*.7071*z;
  disc(g,sx(wx)+offset,sy(wy)+offset,1.85,'#17263168');
  g.lineCap = 'round'; g.beginPath(); g.moveTo(tx,ty);
  g.quadraticCurveTo(2*mx-(tx+x)/2,2*my-(ty+y)/2,x,y);
  const edge = g.createLinearGradient(tx,ty,x,y);
  edge.addColorStop(0,'#673d2000'); edge.addColorStop(1,'#4f2a15dd');
  g.strokeStyle = edge; g.lineWidth = 3.8; g.stroke();
  const trail = g.createLinearGradient(tx,ty,x,y);
  trail.addColorStop(0,'#ffb84100'); trail.addColorStop(.6,'#ffb841');
  trail.addColorStop(1,'#fffbd6');
  g.strokeStyle = trail; g.lineWidth = 1.85; g.stroke();
  cloud(g,stamp,sheet,'shell',flare,x,y,6,.93);
  disc(g,x,y,1.8,'#fffef0');
  g.restore();
}

function impact(g,sheet,stamp,x,y,age,drift,size) {
  g.save(); g.translate(x,y); g.scale(size,size);
  const fade = Math.max(0,1-age/2.2), rise = Math.sqrt(age);
  disc(g,0,0,3+rise*6,'rgba(65,44,34,'+(.54*fade)+')');
  for (let i=0; i<6; i++) {
    const a = i*2.4+drift*6;
    const dx = Math.sin(a)*rise*10+age*(5+drift*7);
    const dy = Math.cos(a)*rise*6-rise*(i%3)*6;
    cloud(g,stamp,sheet,'smoke',soil,dx,dy,5+rise*10,fade*.83);
  }
  if (age < .59) {
    g.globalAlpha = 1-age/.59;
    g.strokeStyle = '#fff0bb'; g.lineWidth = 1.25;
    g.beginPath(); g.arc(0,0,3+rise*28,0,turn); g.stroke();
    for (let i=0; i<11; i++) {
      const a = turn*i/11+drift, length = rise*(19+13*Math.sin(5*a));
      const dx = Math.cos(a)*length, dy = Math.sin(a)*length;
      g.strokeStyle = i%2 ? '#513428' : '#ffdd80'; g.lineWidth = 1.7;
      g.beginPath(); g.moveTo(dx*.55,dy*.55); g.lineTo(dx,dy); g.stroke();
    }
    cloud(g,stamp,sheet,'impact',flare,0,-rise*4,12+rise*14,Math.max(0,1-age/.49));
  }
  g.restore();
}

export function gunfire(g,V,stamp) {
  const { sheet,t,seek,sx,sy } = V, plan = sheet.fire;
  if (!plan.ships.length && !plan.areas.length) return;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const now = still ? 0 : V.clock;
  const rounds = salvosAt(plan,t,now,seek,still,sheet.dem);
  const size = Math.min(1.4,.78+V.z);
  // Older bursts sit beneath the signs. Keep the instant of impact
  // visible even when a unit stands on the aim point.
  for (const r of rounds) if (now-r.hit >= .38) {
    impact(g,sheet,stamp,sx(r.x),sy(r.y),now-r.hit,r.drift,size);
  }
  return () => {
    for (const r of rounds) {
      if (!r.launched) continue;
      if (r.origin) {
        const u = r.u, p = r.origin;
        r.heading ??= u.screen.a;
        r.gun = mount(p,r.heading,sheet.vessels.get(u).kind,u.screen.h/76,r.i);
        if (now-r.start < 1.65) muzzle(g,V,stamp,r,now-r.start);
        if (now < r.hit) shell(g,V,stamp,r,(now-r.start)/(r.hit-r.start));
      }
      if (now >= r.hit && now-r.hit < .38) impact(g,sheet,stamp,sx(r.x),sy(r.y),now-r.hit,r.drift,size);
    }
  };
}
