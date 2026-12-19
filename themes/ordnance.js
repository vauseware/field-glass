// Plan views, muzzle to the right. The coloured rim belongs to the side.
// One model stands for a formation, as one ship can stand for a flotilla.
import { isShip } from '../sound.js';
import { stroke } from './paint.js';

export function pieceKind(u,war) {
  const name = u.name ?? '';
  if (u.type === 'armor') {
    if (/armou?red cars?\b/i.test(name)) return 'car';
    if (war === 'ww1') {
      if (/Mark V/i.test(name)) return 'landship';
      if (/Schneider|Saint-Chamond|Whippet/i.test(name)) return 'assault';
      return 'light';
    }
    if (/Tiger|Panther|Mark VI/i.test(name)) return 'heavy';
    return /light tank/i.test(name) ? 'light' : 'tank';
  }
  if (u.type !== 'artillery' || isShip(u)) return null;
  if (/railway gun/i.test(name)) return 'rail';
  if (/rocket brigade/i.test(name)) return 'rocket';
  if (/Widerstandsnest|casemate/i.test(name)) return 'bunker';
  if (war==='ww1' || war==='ww2') return /155\s*mm|heavy|8-inch/i.test(name) ? 'howitzer' : 'field';
  return /siege|heavy|(?:18|24|30|32|42|64|100)-pound|(?:8|10|13)-inch/i.test(name) ? 'siege' : 'cannon';
}

const ink = '#172327', edge = '#fff2ce', iron = '#535f57', light = '#aeb39a';
function box(g,x,y,w,h,c) {
  g.fillStyle=c; g.fillRect(x,y,w,h);
}
function disc(g,x,y,r,c) {
  g.beginPath(); g.arc(x,y,r,0,2*Math.PI); g.fillStyle=c; g.fill();
}
function plate(g,points,c,line=ink,w=2) {
  g.beginPath();
  for (const [x,y] of points) g.lineTo(x,y);
  g.closePath(); g.fillStyle=c; g.fill();
  g.strokeStyle=line; g.lineWidth=w; g.stroke();
}

function hull(g,kind,color) {
  const long = kind==='landship', car = kind==='car', heavy = kind==='heavy';
  const w = heavy || long ? 14 : kind==='light' || car ? 10 : 12;
  const rear = long ? -25 : -22, nose = long ? 22 : 15;
  for (const s of [-1,1]) {
    const y=s*w;
    box(g,rear,y-4,nose-rear,8,ink);
    for (let x=rear+1; x<nose-1; x+=3) {
      if (car && x>-14 && x<7) continue;
      box(g,x,y-3,1.6,6,'#777d6d');
      box(g,x,y-3,1.6,1.3,'#c2c5ac');
    }
    box(g,rear+1,y-2*s-1,nose-rear-2,2,color);
    if (long) {
      plate(g,[[-8,y],[9,y],[5,y+s*6],[-7,y+s*6]],color);
      box(g,4,y+s*4-1.5,9,3,ink);
    }
  }
  plate(g,[[rear,-w+2],[nose-4,-w+2],[nose,-w+5],[nose,w-5],[nose-4,w-2],[rear,w-2]],color);
  box(g,rear+2,2-w,12,2*w-4,iron);
  for (let i=0;i<5;i++) box(g,rear+3+i*2,4-w,1,2*w-8,ink);
  box(g,rear+1,2-w,nose-rear-6,1.6,edge);
  box(g,rear+1,w-4,nose-rear-6,2,'#10161977');
  box(g,nose-4,5-w,2,2*w-10,light);
  const shape = long || kind==='assault' ? [[-8,-7],[12,-7],[12,7],[-8,7]] :
    heavy ? [[-10,-9],[4,-9],[10,-5],[10,5],[4,9],[-10,9]] :
    [[-9,-4],[-5,-8],[4,-8],[9,-4],[9,4],[4,8],[-5,8],[-9,4]];
  plate(g,shape,iron,ink,3);
  plate(g,shape,color,light,1);
  disc(g,-3,-2,4.8,ink); disc(g,-3,-2,3.5,light); disc(g,-2.5,-1.4,2.7,iron);
  box(g,2,3,4,2,edge);
  if (long) box(g,9,-6,2,12,ink);
  if (!long && !car) {
    // Strapped kit on the engine deck and the pair of headlamps.
    box(g,rear+2,0,7,w-3,ink); box(g,rear+3,1,5,w-5,'#ab9465');
    box(g,rear+5,0,1,w-3,ink);
    for (const s of [-1,1]) disc(g,nose-2,s*(w-5),1.3,edge);
  }
}

function carriage(g,kind,color) {
  const wood = kind==='cannon' || kind==='siege', heavy = kind==='siege' || kind==='howitzer';
  if (kind==='rocket') {
    for (const s of [-1,1]) {
      stroke(g,[[-20,s*12],[4,0]],ink,5);
      stroke(g,[[-20,s*12],[4,0]],color,3);
    }
    box(g,-23,-4,40,8,ink); box(g,-22,-3,37,6,color);
  } else if (kind==='bunker') {
    plate(g,[[-20,-13],[4,-17],[15,-10],[15,10],[4,17],[-20,13]],'#9b9984');
    box(g,-17,-10,26,20,color); box(g,-14,-7,21,14,'#5b5b50');
    box(g,7,-7,8,14,ink);
  } else if (kind==='rail') {
    box(g,-26,-11,43,22,ink);
    box(g,-25,-9,41,18,color);
    for (let i=-23;i<=14;i+=3) box(g,i,-8,1,16,'#16191288');
    disc(g,-5,0,12,ink); disc(g,-5,0,10,light);
    disc(g,-5,0,8,color);
  } else {
    for (const s of [-1,1]) {
      const trail = [[-22,s*(wood?2:12)],[1,s*6]];
      stroke(g,trail,ink,6); stroke(g,trail,color,3);
      const y=s*(heavy?14:12), w=heavy?22:17;
      box(g,-w/2,y-3,w,6,ink); box(g,1-w/2,y-2,w-2,2,wood?'#cea05a':light);
      box(g,-2,y-3,4,6,color);
    }
    box(g,-3,-12,6,24,ink); box(g,-2,-12,4,24,color);
    if (!wood) {
      plate(g,[[2,-13],[9,-10],[9,10],[2,13]],color);
      box(g,6,-10,1.6,20,light);
    }
    // Two gunners at the breech.
    for (const s of [-1,1]) {
      disc(g,-13,s*9,3.7,ink); disc(g,-13,s*9,2.8,color); disc(g,-14,s*9-1,1.6,edge);
    }
  }
}

const big = new Set(['heavy','siege','howitzer','rail','bunker']);
export const largePiece = kind => big.has(kind);
export const muzzleX = kind => kind==='cannon' ? 19 : kind==='light' ? 20 : kind==='landship' ? 13 : 26;

// Cache the running gear and the recoiling tube separately.
function part(g,kind,armor,color,tube) {
  g.lineJoin='round';
  if (!tube) return armor ? hull(g,kind,color) : carriage(g,kind,color);
  if (kind==='landship') return;
  if (kind==='rocket') {
    box(g,-22,-1,40,2,edge);
    plate(g,[[7,-3],[21,-3],[26,0],[21,3],[7,3]],'#af5733');
    return;
  }
  const brass = kind==='cannon', thick=largePiece(kind) || brass;
  const start=armor ? 6 : -10, end=muzzleX(kind), w=thick ? 4 : 3;
  const metal=brass ? '#b9863b' : iron;
  plate(g,[[start,-w],[end,-w*.65],[end,w*.65],[start,w]],metal,ink,2.6);
  box(g,start,-w,end-start,1.6,brass ? '#ffe8a0' : '#dce0ce');
  box(g,start-1,-w-1,6,2*w+2,ink); box(g,start,-w,4,w+2,metal);
  box(g,end-3,-w,4,2*w,ink); box(g,end-3,-w+1,2,w,light);
}

export function piece(g,kind,armor,color,size,angle,state,halo,kick=0,cache) {
  const out=state==='surrender', half=size/2;
  if (out) color='#77756a';
  g.save(); g.rotate(angle); g.scale(size/52,size/52);
  for (const tube of [false,true]) {
    if (tube) g.translate(-kick,0);
    if (!cache) { part(g,kind,armor,color,tube); continue; }
    const sprite = cache('piece:'+kind+color+tube,()=>[64,52,ctx=>{
      ctx.canvas.dataset.ordnance = tube ? 'barrel' : kind;
      part(ctx,kind,armor,color,tube);
    }]);
    if (!tube) {
      g.save(); g.globalAlpha=.25;
      g.drawImage(sprite.image,-32+2*Math.sin(angle),-26+2*Math.cos(angle),64,52);
      g.restore();
    }
    g.drawImage(sprite.image,-32,-26,64,52);
  }
  g.restore();
  if (out) {
    stroke(g,[[-half,half],[half,-half]],halo,4);
    stroke(g,[[-half,half],[half,-half]],ink,2);
  } else if (state==='rout' || state==='firing' || state==='skirmish') {
    const y=cache ? half+1 : 11;
    const line=[[-10,y],[10,y]];
    stroke(g,line,halo,5);
    stroke(g,line,color,3,1,state==='rout' ? [4,4] : null);
  }
}
