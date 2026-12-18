// Plates for the paired studies. Bake terrain and ink once. Only marks
// whose dates change and the reader's instruments stay on the live canvas.
import * as P from './paint.js';
import { mulberry32, caveAt } from '../sim.js';

const { stroke, polyPath } = P;
const TAU = Math.PI * 2;

function linework(a, g, type, pts, k, closed) {
  const { ink, sea, shore, road, works, halo } = a;
  if (closed) {
    polyPath(g, pts);
    g.fillStyle = ({ water: sea, ship: ink, battery: works, redoubt: works, camp: road, reef: shore })[type] ?? ink;
    g.globalAlpha = ['camp','reef','redoubt','battery'].includes(type) ? .42 : 1;
    g.fill(); g.globalAlpha = 1; g.lineWidth = 1.7*k; g.strokeStyle = type === 'water' ? shore : ink; g.stroke();
    if (type === 'camp' || type === 'reef') P.rule(g, pts, -.7, 5*k, ink, k, .6);
    return;
  }
  switch (type) {
    case 'creek':
      stroke(g, pts, shore, 2.4*k); stroke(g, pts, sea, 1.1*k); break;
    case 'road':
      stroke(g, pts, road, (a.modern ? 3 : 2.5)*k, .91);
      stroke(g, pts, halo, 1.1*k, .98); break;
    case 'fence': P.wormFence(g, pts, 1.8*k, 6*k, ink, k); break;
    case 'trench': case 'works':
      stroke(g, pts, halo, 5*k);
      stroke(g, pts, works, 2*k, .84);
      stroke(g, pts, works, 3.8*k, .86, [1.2*k, 5*k]); break;
    default: stroke(g, pts, ink, 1.5*k);
  }
}

function vegetation(g, b, dem, L, a, k) {
  if (b.trees?.density) {
    const s = { lo: .4, hi: .61 };
    g.drawImage(P.woodsSheet(b, L, { ...s, color: P.hex(a.wood), alpha: a.trees ? .27 : .36 }), 0, 0);
    if (a.trees) {
      const scale = Math.min(1, 15000 / (b.trees.density * b.extent ** 2));
      // On a large field the replay can zoom in to one village. Keep a tree
      // roughly within 100 m there, down to a legible stamp on the baked layer.
      const treeScale = Math.min(k, Math.max(1, 10 * L.pxm));
      const stamps = [4, 5, 6, 7].map(r => P.sprite(16*treeScale, ctx => {
        ctx.scale(treeScale, treeScale); ctx.translate(8, 8);
        if (a.trees === 'cut') {
          for (let x = -r; x < r; x += 2.5) stroke(ctx, [[x,-r*.7],[x-2,r*.7]], a.ink, 1, .65);
          return;
        }
        ctx.scale(r/5,r/5);
        ctx.fillStyle = a.trees === 'wash' ? a.wood+'85' : a.halo;
        ctx.strokeStyle = a.wood; ctx.lineWidth = .9;
        ctx.beginPath();
        ctx.moveTo(-4,1); ctx.bezierCurveTo(-6,-3,-2,-3,-1,-5);
        ctx.bezierCurveTo(3,-6,5,-2,4,1); ctx.quadraticCurveTo(0,4,-4,1);
        ctx.fill(); ctx.stroke();
        stroke(ctx, [[0,0],[0,5],[-2,5],[3,5]], a.wood, 1);
        stroke(ctx, [[2,-3],[1,1],[4,-1]], a.wood, .8);
      }));
      g.globalAlpha = a.trees==='etch' ? .48 : .59; P.stampTrees(g, stamps, P.treePoints(b, dem, L, { ...s, scale })); g.globalAlpha = 1;
    }
  }
  for (const p of b.fields ?? []) {
    const poly = L.pts(p);
    polyPath(g, poly); g.fillStyle = a.high + (a.id === 'atlas' || a.id === 'contact' ? '30' : '80'); g.fill();
    g.strokeStyle = a.road + 'a0'; g.lineWidth = k; g.stroke();
    P.rule(g, poly, P.furrow(poly), 4*k, a.road, .65*k, .28);
  }
}

function terrain(g, dem, L, a, k) {
  const { size } = L;
  const ramp = P.rampOf([[0, a.low], [.48, a.mid], [1, a.high]]);
  const base = P.reliefCanvas(dem, (f, shade) => {
    const c = ramp(a.bands ? Math.floor(f*9)/9 : f);
    const v = (shade - .707) * a.light * .74;
    return c.map(ch => ch + v);
  }, { shadeOnly: true });
  g.drawImage(base, 0, 0, size, size);
  if (a.hatch) {
    P.hachures(g, dem, L, P.contourLines(dem, a.iv), a.iv, {
      step: 2.8*k, maxLen: 14*k, color: a.line, minSlope: .007,
      wMin: .42*k, wMax: 1.2*k, aMin: .18, aMax: .51
    });
  }
  if (a.contour) {
    const { cols, rows, Z, zmin, zmax } = dem;
    for (let i = Math.ceil(zmin/a.iv); i*a.iv <= zmax; i++) {
      g.beginPath();
      P.contours(Z, cols, rows, i*a.iv, (x,y,u,v) => {
        g.moveTo(L.gx(x), L.gy(y)); g.lineTo(L.gx(u), L.gy(v));
      });
      g.lineWidth = (i%5 ? .76 : 1.32)*k; g.strokeStyle = a.line;
      g.globalAlpha = (i%5 ? .24 : .57)*a.contour; g.stroke();
    }
    g.globalAlpha = 1;
  }
}

function ruleSheet(g, L, a, k) {
  const { size } = L;
  if (a.id === 'admiralty') {
    for (const [x,y] of [[.18,.18],[.82,.82]]) {
      g.save(); g.translate(x*size,y*size);
      for (let i=0; i<16; i++) {
        g.rotate(Math.PI/16);
        stroke(g, [[-2*size,0],[2*size,0]], a.road, (i%4 ? .65 : 1)*k, .28);
      }
      g.restore();
    }
  }
  if (a.grid) {
    const d = a.grid * L.pxm;
    for (let i = -Math.floor(size/(2*d)); i <= size/(2*d); i++) {
      const x = size/2 + i*d;
      for (const pts of [[[x,0],[x,size]],[[0,x],[size,x]]]) {
        stroke(g, pts, a.gridInk, k*(i%5 ? .75 : 1.3), i%5 ? .16 : .30);
      }
    }
  }
}

export function ground(b, T, dpr, a) {
  const dem = P.makeDem(b,T);
  const L = P.layerSpace(b,dem), { size } = L, k = size/880;
  const layer = P.canvas(size, size), g = layer.getContext('2d');
  const span = dem.zmax-dem.zmin;
  a.iv = [1,2,5,10,20,25,50,100,200].find(i => span/i <= (a.hatch ? 20 : 42)) ?? 500;
  if (a.gridInk) a.grid = [100,200,250,500,1000,2000,5000,10000].find(i => b.extent/i <= 20);
  terrain(g, dem, L, a, k);
  vegetation(g, b, dem, L, a, k);
  // Soften the terrain before printing roads, water and works.
  g.fillStyle = a.halo + (a.modern ? '33' : '1a');
  g.fillRect(0,0,size,size);
  P.water(g, b, dem, L, { mergeShores:true, fill:a.sea, line:a.shore, lw:1.35*k, liningWidth:.75*k,
    lining: Array.from({length:a.lining ?? 3}, (_,i) => [(3+i*3.8)*k, .67/(1+i*.29)]) });
  // On the earlier sheets the fleet draws the hull and its guns together.
  const fleet = a.war !== 'ww2' && a.war !== 'ww1';
  const features = fleet ? b.features.filter(f => f.type !== 'ship' || f.poly.length !== 5) : b.features;
  P.bakeFeatures(g,{ features },L,(...args) => linework(a,...args),
    ['creek','road','fence','works','redoubt','battery','trench','camp','ship','reef'], k);
  ruleSheet(g, L, a, k);
  // A fixed texture, downsampled with the ink. The grain never crawls.
  const rnd = mulberry32(162);
  if (a.id === 'broadside') {
    for (let y=0; y<size; y+=k*3.6) {
      for (let x=0; x<size; x+=k*32) {
        stroke(g, [[x,y],[x+k*(14+17*rnd()),y]], a.ink, k*rnd(), .26);
      }
    }
  }
  g.globalCompositeOperation = 'overlay';
  g.globalAlpha = a.id === 'contact' ? .20 : .095;
  g.fillStyle = g.createPattern(P.grainCanvas(512,512,783), 'repeat'); g.fillRect(0,0,size,size);
  g.globalAlpha = a.modern ? .065 : .19;
  g.drawImage(P.noiseCanvas(640,640,{cell:60}),0,0,size,size);
  g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  const dated = features.filter(f => !P.isStatic(f) || f.mouths);
  a.details = (ctx, V) => {
    const { t, sx, sy } = V;
    for (const f of dated) {
      if (t < f.from || t >= f.until) continue;
      const path = f.pts ?? f.poly ?? f.zone ?? f.beach;
      if (path) {
        const pts = path.map(([x,y]) => [sx(x),sy(y)]);
        if (f.zone || f.beach) {
          polyPath(ctx, pts); ctx.fillStyle = a.alert+'27'; ctx.fill();
          ctx.setLineDash([6,4]); ctx.strokeStyle = a.alert; ctx.lineWidth = 2; ctx.stroke(); ctx.setLineDash([]);
        } else linework(a,ctx,f.type,pts,1,!!f.poly);
      } else if (f.mouths) {
        const state = caveAt(f,t);
        for (const [x,y] of f.mouths) {
          ctx.fillStyle = state === 'firing' ? a.alert : a.ink;
          ctx.beginPath(); ctx.arc(sx(x),sy(y),4,Math.PI,TAU); ctx.fill();
          if (state === 'sealed') stroke(ctx,[[sx(x)-4,sy(y)+2],[sx(x)+4,sy(y)-6]],a.alert,2);
        }
      } else if (f.type === 'smoke') {
        ctx.fillStyle = '#7662525e'; ctx.beginPath(); ctx.arc(sx(f.at[0]),sy(f.at[1]),f.spread*V.z,0,TAU); ctx.fill();
      }
    }
    a.profile?.(dem, V);
  };
  return { layer, dem, stamps:new Map(), dpr:Math.max(1.5,dpr), art:a };
}

// Each rose is a north indicator. No bearings or routes are inferred.
function compass(g, a, x, y, r) {
  const { ink, halo, alert, modern } = a;
  g.save(); g.translate(x,y);
  g.strokeStyle = ink; g.fillStyle = halo; g.lineWidth = 1;
  const circle = d => { g.beginPath(); g.arc(0,0,d,0,TAU); };
  circle(r*.84); g.fill(); g.stroke();
  if (!modern) {
    circle(r*.73); g.stroke();
    for (let i=0;i<48;i++) {
      g.rotate(TAU/48); stroke(g, [[0,r*.84],[0,r*(i%3 ? .77 : .69)]],ink,1);
    }
  }
  const count = modern ? 4 : a.id === 'admiralty' ? 16 : 8;
  for (let i=0;i<count;i++) {
    const h = modern && i ? r*.65 : i%2 ? r*.5 : i% (count/4) ? r*.7 : r;
    const w = r*(i%2 ? .07 : .13);
    g.fillStyle = halo;
    polyPath(g,[[-w,0],[0,-h],[w,0]]); g.fill(); g.stroke();
    polyPath(g,[[0,0],[0,-h],[w,0]]); g.fillStyle = i ? ink : alert; g.fill();
    g.rotate(TAU/count);
  }
  circle(2); g.fillStyle = ink; g.fill();
  P.haloText(g,'N',0,-r-10,'bold 15px Georgia',ink,halo);
  g.restore();
}

export function furniture(a) {
  const note = (l,r,b) => r-l > 470 ? [l+342,b-39] : [l+126,b-73];
  a.reserve = (reserve,l,r,h) => {
    reserve(r-42,59,80,99); reserve(l+109,h-37,216,48);
    if (a.approx) reserve(...note(l,r,h),244,34);
  };
  a.margin = (g, V, l, r, b) => {
    const { ink, paper, modern, id } = a;
    const { z, sx, sy } = V;
    const film = id === 'contact', ornate = ['folio','atlas','admiralty'].includes(id);
    g.save(); g.strokeStyle = ink; g.fillStyle = ink; g.lineWidth = ornate ? 2.3 : 1;
    g.strokeRect(l+.5,12.5,r-l-1,b-25);
    g.lineWidth = .85; g.strokeRect(l-4,8,r-l+8,b-16);
    if (film) {
      for (let y=23;y<b-28;y+=24) for(const x of [l-14,r+6]) {
        g.beginPath(); g.roundRect(x,y,8,13,2); g.fill();
      }
    } else if (modern || id === 'admiralty') {
      const m = a.grid ?? V.B.extent/16;
      for (let i=-Math.floor(V.B.extent/(2*m)); i<=V.B.extent/(2*m); i++) {
        const x=sx(i*m), y=sy(i*m);
        for (const d of [1,-1]) {
          if (x>=l && x<=r) g.fillRect(x-1,d>0 ? 12 : b-12,2,d*7);
          if (y>=12 && y<=b-12) g.fillRect(d>0 ? l : r,y-1,d*7,2);
        }
      }
    } else {
      for (const x of [l,r]) for (const y of [12,b-12]) {
        g.save(); g.translate(x,y); g.scale(x===l ? 1 : -1,y===12 ? 1 : -1);
        g.fillStyle=paper; g.strokeStyle=ink;
        polyPath(g,[[0,23],[0,0],[23,0],[23,6],[7,6],[7,23]]); g.fill(); g.stroke();
        g.rotate(Math.PI/4); g.fillStyle=ink; g.fillRect(-4,-4,8,8); g.restore();
      }
    }
    // Register the sheet along the edges when there is room for type.
    if (l - V.safe.l > 55 && V.safe.r - r > 55) {
      const length = V.B.extent/1000;
      const notes = [length+' km across',a.grid ? a.grid+' m grid' : '',a.contour ? a.iv+' m contours' : ''].filter(Boolean);
      for (const [x, turn, title] of [[(l+V.safe.l)/2,-1,a.conflict],[(r+V.safe.r)/2,1,notes.join('   ·   ')]]) {
        g.save(); g.translate(x,b/2); g.rotate(turn*Math.PI/2);
        g.font=modern ? 'bold 13px Courier New' : 'bold 13px Georgia';
        g.letterSpacing='2px'; g.fillStyle=ink; g.globalAlpha=.83;
        g.textAlign='center'; g.textBaseline='middle'; g.fillText(title.toUpperCase(),0,0,b*.76);
        const gap=Math.min(b*.39,g.measureText(title.toUpperCase()).width/2+20);
        for(const d of [1,-1]) stroke(g,[[d*gap,0],[d*(b/2-45),0]],ink,.8,.45);
        g.restore();
      }
    }
    compass(g,a,r-46,66,modern ? 21 : 29);
    const m = [50000,20000,10000,5000,2000,1000,500,200,100,50,20,10,5,2,1].find(n => n*z <= 134) ?? 1;
    const len=m*z, x=l+16, y=b-41;
    g.fillStyle=a.halo; g.fillRect(x-6,y-13,len+84,29);
    g.strokeStyle=ink; g.fillStyle=ink; g.strokeRect(x,y,len,5);
    for (let i=0; i<5; i+=2) g.fillRect(x+i*len/5,y,len/5,5);
    g.font=modern ? 'bold 14px Courier New' : 'bold 15px Georgia'; g.textBaseline='middle';
    g.textAlign='left'; g.fillText(m>=1000 ? m/1000+' km' : m+' m',x+len+10,y+2);
    if (a.approx) {
      const [cx,cy]=note(l,r,b);
      g.fillStyle=a.halo; g.fillRect(cx-116,cy-15,232,29);
      g.fillStyle=ink; g.font='italic 16px Georgia'; g.textAlign='center';
      g.fillText('Place labels are approximate',cx,cy);
    }
    g.restore();
  };
}
