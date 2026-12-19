// A ship's heading belongs to its hull. Each mount trains independently
// on the point ashore. Dimensions match the deck plans in naval.js.
import { dischargesAt, salvosAt, shadowDistance } from '../sim.js';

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
function clouds(g,sheet,stamp,layer) {
  return (key,colors,x,y,r,alpha) => {
    const sprite = stamp(sheet,layer+':'+key,()=>[48,48,ctx=>{
      ctx.canvas.dataset[layer] = key;
      const grad = ctx.createRadialGradient(0,0,0,0,0,24);
      colors.forEach((color,i)=>grad.addColorStop(i/(colors.length-1),color));
      ctx.fillStyle = grad; ctx.fillRect(-24,-24,48,48);
    }]);
    g.globalAlpha = alpha;
    g.drawImage(sprite.image,x-r,y-r,r*2,r*2);
  };
}
const flare = ['#ffffea','#ffed92','#ff9731cc','#ff601200'];
const powder = ['#fffdf1','#d3d6cdde','#65707300'];
const haze = ['#edece2','#d9dcd5e0','#818a88aa','#45515400'];
const soil = ['#433a35','#6e5747e0','#b59c7400'];

function muzzle(g,V,cloud,r,age,size=1) {
  const { sx,sy } = V;
  const p = r.origin, gun = r.gun;
  const x = sx(p.x)+gun.x, y = sy(p.y)+gun.y;
  g.save(); g.translate(x,y); g.rotate(gun.angle); g.translate(gun.length,0); g.scale(size,size);
  if (age < .28) {
    const strength = 1-age/.28;
    cloud('flash',flare,4,0,9+11*strength,strength);
    g.fillStyle = '#fffce0'; g.beginPath();
    g.moveTo(-2,0); g.lineTo(7,-3); g.lineTo(6,-6); g.lineTo(23*strength,0);
    g.lineTo(7,5); g.lineTo(8,2); g.closePath(); g.fill();
  }
  const fade = Math.max(0,1-age/1.65);
  for (let i=0; i<4; i++) {
    const a = i*2.4 + r.drift;
    cloud('powder',r.flight ? haze : powder,6+age*13+Math.cos(a)*7*age,
      Math.sin(a)*(3+age*10),(4+age*10)*(r.flight ? V.B.smoke ?? 1 : 1),.76*fade);
  }
  g.restore();
}

function shell(g,V,cloud,r,f) {
  const { sx,sy,z,sheet } = V, { dem } = sheet, p = r.origin, gun = r.gun;
  const x0 = sx(p.x)+gun.x+Math.cos(gun.angle)*gun.length;
  const y0 = sy(p.y)+gun.y+Math.sin(gun.angle)*gun.length;
  const dx = sx(r.x)-x0, dy = sy(r.y)-y0;
  const span = Math.hypot(dx,dy), lift = r.direct ? Math.min(5,span*.018) : Math.min(68,span*.145);
  if (r.flight && (span<10 || dx*Math.cos(gun.angle)+dy*Math.sin(gun.angle)<=0)) return;
  const point = k => [x0+k*dx,y0+k*dy-4*lift*k*(1-k)];
  const [x,y] = point(f), tail = Math.min(f, .16, 49/Math.max(1,span));
  const [tx,ty] = point(f-tail), [mx,my] = point(f-tail/2);
  g.save();
  const fade = r.burst===false ? Math.min(1,(1-f)*3) : 1;
  g.globalAlpha=fade;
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
  cloud('shell',flare,x,y,6,.93*fade);
  disc(g,x,y,1.8,'#fffef0');
  g.restore();
}

function impact(g,cloud,x,y,age,drift,size) {
  g.save(); g.translate(x,y); g.scale(size,size);
  const fade = Math.max(0,1-age/2.2), rise = Math.sqrt(age);
  disc(g,0,0,3+rise*6,'rgba(65,44,34,'+(.54*fade)+')');
  for (let i=0; i<6; i++) {
    const a = i*2.4+drift*6;
    const dx = Math.sin(a)*rise*10+age*(5+drift*7);
    const dy = Math.cos(a)*rise*6-rise*(i%3)*6;
    cloud('smoke',soil,dx,dy,5+rise*10,fade*.83);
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
    cloud('impact',flare,0,-rise*4,12+rise*14,Math.max(0,1-age/.49));
  }
  g.restore();
}

export function gunfire(g,V,stamp) {
  const { sheet,t,seek,sx,sy } = V, plan = sheet.fire;
  if (!plan.ships.length && !plan.areas.length) return;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const now = still ? 0 : V.clock;
  const rounds = salvosAt(plan,t,now,seek,still,sheet.dem);
  const cloud = clouds(g,sheet,stamp,'salvo');
  const size = Math.min(1.4,.78+V.z);
  // Older bursts sit beneath the signs. Keep the instant of impact
  // visible even when a unit stands on the aim point.
  for (const r of rounds) if (now-r.hit >= .38) {
    impact(g,cloud,sx(r.x),sy(r.y),now-r.hit,r.drift,size);
  }
  return () => {
    for (const r of rounds) {
      if (!r.launched) continue;
      if (r.origin) {
        const u = r.u, p = r.origin;
        r.heading ??= u.screen.a;
        r.gun = mount(p,r.heading,sheet.vessels.get(u).kind,u.screen.h/76,r.i);
        if (now-r.start < 1.65) muzzle(g,V,cloud,r,now-r.start);
        if (now < r.hit) shell(g,V,cloud,r,(now-r.start)/(r.hit-r.start));
      }
      if (now >= r.hit && now-r.hit < .38) impact(g,cloud,sx(r.x),sy(r.y),now-r.hit,r.drift,size);
    }
  };
}

// Where the recorded bearing meets the edge of a full sign, a compact
// sign or a dot. Only the firing bar follows a sign out on a leader.
function firingEdge(u,angle) {
  const w=u.screen.w;
  if (w===8) return 4;
  return (w===18 ? .74 : 1)/Math.max(Math.abs(Math.cos(angle))/13,Math.abs(Math.sin(angle))/8);
}

// Light the existing bar on discharge. A slower pulse keeps firing
// readable between shots. A still frame holds the centre bright.
function firingBars(g,V,cloud,now,still) {
  g.save();
  g.lineCap='round';
  for (const [u,due] of V.sheet.field.next) {
    const dot=u.screen.w===8 && !u.callout;
    const k=u.screen.w===18 ? .74 : 1;
    const x=u.callout?.x ?? V.sx(u.pose.x);
    const y=u.callout?.y ?? V.sy(u.pose.y);
    if (x<V.safe.l-16 || x>V.safe.r+16 || y<0 || y>V.safe.b) continue;
    const age=now-(due.last ?? now);
    const pulse=still ? 1 : Math.pow(.5+.5*Math.cos(age*4.8),4);
    const base=y+(dot ? 4 : 11*k);
    const width=dot ? 2 : (4+5*pulse)*k;
    g.globalAlpha=1;
    g.beginPath(); g.moveTo(x-width,base); g.lineTo(x+width,base);
    g.lineWidth=4*k; g.strokeStyle='#963b10'; g.stroke();
    g.lineWidth=2.3*k; g.strokeStyle='#ffad20'; g.stroke();
    g.save(); g.translate(x,base); g.scale(1,.45);
    cloud('firing',flare,0,0,(dot ? 5 : 5+7*pulse)*k,.55+.45*pulse);
    g.restore();
  }
  g.restore();
}

// A short ripple across the firing edge. The smoke stays where the
// discharge happened, even when the formation wheels or moves off.
function smallArms(g,V,cloud,r,age) {
  const { sx,sy,B,sheet } = V, p=r.origin, modern=sheet.field.modern;
  const a=p.h*Math.PI/180, c=Math.cos(a), s=Math.sin(a);
  const w=r.u.screen.w, k=w<=8 ? .45 : w<22 ? .74 : 1;
  const front=firingEdge(r.u,a-Math.PI/2);
  const x=sx(p.x)+s*front+k*c*r.across, y=sy(p.y)-c*front+k*s*r.across;
  const life=modern ? .94 : 1.85, f=age/life;
  const wind=B.wind ?? {x:.5,y:.25};
  const dx=wind.x*age*17, dy=-wind.y*age*17;
  g.save(); g.translate(x,y); g.scale(k,k);
  for (let i=0; i<2; i++) {
    const eddy=Math.sin(2.4*r.across+5*r.drift+i*3);
    const d=3+Math.sqrt(f)*(10+i*7+eddy*8);
    const x=s*d+dx+r.drift*i*7, y=-c*d+dy-f*(6+eddy*10);
    const radius=(modern ? 5+f*9 : 7+f*14)*(B.smoke ?? 1);
    cloud('wisp',haze,x,y,radius*(1+eddy*.23),(.73-.12*i)*(1-f*f));
  }
  const strength=1-age/(modern ? .14 : .21);
  if (strength>0) {
    g.rotate(a-Math.PI/2+r.drift*.34);
    cloud(r.u.type==='cavalry' ? 'carbine' : 'volley',flare,2,0,6+strength*7,strength);
    g.fillStyle='#fffce2'; g.strokeStyle='#ce651b'; g.lineWidth=.85;
    g.beginPath(); g.moveTo(-1,0); g.lineTo(3,-2.5); g.lineTo(5+strength*10,0);
    g.lineTo(3,2); g.closePath(); g.stroke(); g.fill();
  }
  g.restore();
}

export function fieldEffects(g,V,stamp) {
  const { sheet,t,seek,sx,sy }=V;
  const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const now=still ? 0 : V.clock;
  const rounds=dischargesAt(sheet.field,t,now,seek,still,sheet.dem);
  const cloud=clouds(g,sheet,stamp,'fieldFire');
  const flashes=[];
  for (const r of rounds) {
    if (!r.origin) continue;
    const age=now-r.start, u=r.u, p=r.origin;
    if (!r.flight) {
      if (sx(p.x)<V.safe.l-95 || sx(p.x)>V.safe.r+95 || sy(p.y)<-95 || sy(p.y)>V.safe.b+95) continue;
      if (age<.22) flashes.push(r);
      else smallArms(g,V,cloud,r,age);
      continue;
    }
    const size=u.screen.w, angle=p.h*Math.PI/180-Math.PI/2;
    r.gun={x:0,y:0,angle,length:firingEdge(u,angle)};
    r.scale=(sheet.heavy.has(u) ? 1.08 : .82)*(size===8 ? .65 : size===18 ? .82 : 1);
    if (age>=.28 && age<1.65) muzzle(g,V,cloud,r,age,r.scale);
    if (r.burst && now>=r.hit && Math.hypot(sx(p.x)-sx(r.x),sy(p.y)-sy(r.y))>size*.8) {
      impact(g,cloud,sx(r.x),sy(r.y),now-r.hit,r.drift,r.scale);
    }
    if (age<.28 || now<r.hit) flashes.push(r);
  }
  return () => {
    for (const r of flashes) {
      const age=now-r.start;
      if (!r.flight) { smallArms(g,V,cloud,r,age); continue; }
      if (age<.28) muzzle(g,V,cloud,r,age,r.scale);
      if (now<r.hit) shell(g,V,cloud,r,age/r.flight);
    }
    firingBars(g,V,cloud,now,still);
  };
}
