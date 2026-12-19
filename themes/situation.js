// Shared controls, lettering and position plot for the five north-up sheets.
import { eventAt, signOffset, unitAt } from '../sim.js';
import { moored, shipPose, drawShip, landings } from './naval.js';
import { piece } from './ordnance.js';
import { gunfire, fieldEffects } from './gunfire.js';
import { flights } from './aircraft.js';
import { canvas, stroke, clamp } from './paint.js';

export function prepareSheet(ui, lead) {
  ui.opDate.after(Object.assign(document.createElement('p'), { textContent: lead }));
  ui.caption.insertAdjacentHTML('afterend', '<button class="panel result">Outcome and losses →</button>');
  for (const button of ui.bar.querySelectorAll('button:not(#play)')) button.title = button.getAttribute('aria-label');
}

// Make the small type and signs once at screen resolution. No enlargement
// of printed letters when the reader zooms in on a road.
function stamp(sheet, key, make) {
  if (!sheet.stamps.has(key)) {
    const k = sheet.dpr, g = canvas(1, 1).getContext('2d');
    const [w, h, draw] = make(g);
    g.canvas.width = Math.ceil(w * k); g.canvas.height = Math.ceil(h * k);
    g.scale(k, k); g.translate(w / 2, h / 2); draw(g);
    sheet.stamps.set(key, { image: g.canvas, w, h });
  }
  return sheet.stamps.get(key);
}
function print(g, a, x, y) { g.drawImage(a.image, Math.round(x - a.w / 2), Math.round(y - a.h / 2), a.w, a.h); }
function lettering(sheet, text, font, color) {
  return stamp(sheet, text + font + color, g => {
    g.font = font;
    return [Math.ceil(g.measureText(text).width) + 7, 30, ctx => {
      ctx.font = font; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round'; ctx.strokeStyle = sheet.art.halo; ctx.lineWidth = 4.5;
      ctx.strokeText(text, 0, 1); ctx.fillStyle = color; ctx.fillText(text, 0, 1);
    }];
  });
}
function raid(g, x, y, r, ink) {
  g.strokeStyle = ink; g.lineWidth = 2; g.setLineDash([5, 4]);
  g.beginPath(); g.arc(x, y, r, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
}

// A pointing pencil follows the spoken words, independent of the sound
// effect's lead or delay. Nothing is pointed out during an unvoiced seek.
export function pointer(event, seconds) {
  const line = event?.line;
  const i = line?.cues?.findLastIndex(c => c.s != null && c.s <= seconds);
  if (!(i >= 0)) return null;
  const cue = event.cues?.[i], mark = line.cues[i], age = seconds - mark.s;
  // Never carry a point into a new sentence. In particular the next
  // sentence can name a man whose position is unknown.
  const until = line.marks?.find(s => s > mark.s) ?? line.seconds;
  const left = Math.min(4 - age, until - seconds);
  if (!cue?.unit || cue.at !== mark.at || left <= 0) return null;
  return { id: cue.unit, age, opacity: Math.min(1, age * 5, left * 2) };
}

// The voice supplies the clock, so pausing holds the ring in place.
// Leave the centre clear for the sign and its direction of travel.
export function narrationRing(g, art, x, y, age = 0, opacity = 1, size = 0) {
  const { color, arcs, double } = art.cue, turn = Math.PI * 2;
  const pulse = .5 + .5 * Math.cos(turn * age / 2.4);
  const r = Math.max(22, size/2+7) + (arcs ? 0 : 2*pulse-.5);
  g.save(); g.translate(x, y); g.lineCap = 'round';
  const glow = g.createRadialGradient(0, 0, r - 7, 0, 0, r + 8);
  glow.addColorStop(0, color + '00');
  glow.addColorStop(.5, color);
  glow.addColorStop(1, color + '00');
  g.globalAlpha = opacity * (arcs || double ? .28 : .34 + .22 * pulse);
  g.fillStyle = glow; g.fillRect(-r-8, -r-8, 2*r+16, 2*r+16);
  function line(radius, width, start = 0, end = turn) {
    g.beginPath(); g.arc(0, 0, radius, start, end);
    g.strokeStyle = art.halo; g.lineWidth = width + 2; g.stroke();
    g.strokeStyle = color; g.lineWidth = width; g.stroke();
  }
  g.globalAlpha = opacity * (arcs ? .65 : .78 + .2 * pulse);
  line(r, arcs ? 1.3 : 2);
  if (double) line(r + 3.5, .9);
  if (arcs) {
    g.globalAlpha = opacity * .95;
    const step = turn / arcs;
    for (let i = 0; i < arcs; i++) {
      const start = turn * age / 9 + step * i;
      line(r + 3.5, 2.2, start, start + step * .42);
    }
  }
  g.restore();
}

// The track, dot and selection ring always use the recorded point.
// Only the printed sign and its name can move out on a leader.
export function plot(g, V, r, selected, event, seconds) {
  const { B, sheet, t, sx, sy, z, safe: s } = V;
  const left = s.l, right = s.r, bottom = s.b;
  const art = sheet.art;
  g.fillStyle = art.paper; g.fillRect(left, 0, right - left, V.H);
  const l = Math.max(left + 12, r.l - 10), edge = Math.min(right - 12, r.r + 10);
  g.save(); g.beginPath(); g.rect(l, 12, edge - l, bottom - 24); g.clip();
  g.drawImage(sheet.layer, r.l, r.t, r.r - r.l, r.b - r.t);
  art.details(g, V);
  landings(g,V,stamp);
  const fly = flights(g, V, stamp);
  const boxes = [], signs = [], names = [], crowded = [], dots = [];
  const fits = (x, y, w, h) => x - w / 2 > l + 2 && x + w / 2 < edge - 2 && y - h / 2 > 13 && y + h / 2 < bottom - 13 &&
    !boxes.some(q => Math.abs(x - q.x) * 2 < w + q.w && Math.abs(y - q.y) * 2 < h + q.h);
  const reserve = (x, y, w, h) => boxes.push({ x, y, w, h });
  art.reserve(reserve, l, edge, bottom);
  const ev = eventAt(B, t), point = selected ? null : pointer(event, seconds);
  // A pencil trace as far back as the last hour. Follow the actual bends
  // between keys. Stop at a hidden section and never project a route ahead.
  for (const u of B.units) {
    const p = u.pose;
    if (!p || !p.moving || p.state === 'surrender') continue;
    const path = [[sx(p.x), sy(p.y)]];
    for (let i = u.keys.length - 1; i >= 0; i--) {
      const key = u.keys[i];
      if (key.t >= t) continue;
      if (key.state === 'hidden') break;
      const q = key.t < t - 3600 ? unitAt(u, t - 3600) : key;
      path.push([sx(q.x), sy(q.y)]);
      if (key.t <= t - 3600) break;
    }
    stroke(g, path, B.sides[u.side].color, 2.3, .66, [6, 5]);
  }
  const modelSize=clamp(23+z*B.extent*.006,28,60);
  for (const u of B.units) {
    u.tag = null;
    const previous = u.callout?.offset;
    u.callout = null;
    if (!u.pose) continue;
    const p = u.pose, x = sx(p.x), y = sy(p.y), color = B.sides[u.side].color;
    const vessel = sheet.vessels.get(u), kind = vessel?.kind;
    let size = 0;
    if (kind) {
      const pose = shipPose(vessel,u,z,t);
      size = pose.size;
      const a = pose.heading, mid = (size-1)/2;
      u.screen = { x:x + Math.sin(a)*mid, y:y - Math.cos(a)*mid, a, w:size*.29, h:size };
    } else if (sheet.pieces.has(u)) {
      size=modelSize;
      u.screen={ x,y:y-(size-1)/2,a:0,w:size,h:size,size };
    } else u.screen = { x, y: y - 5, a: 0, w: 22, h: 11 };
    if (x < left || x > right || y < 0 || y > bottom) continue;
    const called = ev?.cues?.some(c => c.unit === u.id);
    signs.push({ u, x, y, color, previous, kind, size, rank: u === selected || point?.id === u.id ? 4 : called ? 3 : p.moving || p.fire ? 2 : p.state === 'surrender' ? 0 : 1 });
  }
  moored(g,V);
  const fire = gunfire(g,V,stamp);
  signs.sort((a, b) => b.rank - a.rank);
  function drawSign({ u, x, y, color, compact, kind, size }) {
    if (kind) return drawShip(g,V,stamp,u,x,y,color,size,kind);
    const p = u.pose;
    const model=sheet.pieces.get(u);
    if (model) {
      g.save(); g.translate(x,y);
      piece(g,model,u.type==='armor',color,size,p.h*Math.PI/180-Math.PI/2,p.state,art.halo,
        land.recoil.get(u), (key,make)=>stamp(sheet,key,make));
      g.restore();
    } else {
      const sign = stamp(sheet, color + u.type + p.state, () => [32, 28, ctx => art.mark(ctx, 0, 0, color, u.type, p.state)]);
      if (compact) g.drawImage(sign.image, Math.round(x)-12, Math.round(y)-10, 24, 20);
      else print(g, sign, x, y);
    }
    if (p.moving) {
      const a = p.h * Math.PI / 180;
      g.save(); g.translate(x, y); g.rotate(a);
      if (model) g.translate(0,12-size/2);
      else if (compact) g.scale(.74,.74);
      const arrow = [[-4, -14], [0, -19], [4, -14]];
      stroke(g, arrow, art.halo, 5);
      stroke(g, arrow, color, 2.3);
      g.restore();
    }
  }
  let spoken;
  for (const m of signs) {
    const { u, x, y } = m, p = u.pose;
    if (point?.id === u.id) {
      const width = Math.max(58,m.size+20);
      reserve(x, y, width, width);
      spoken = m;
      continue;
    }
    if (m.kind) {
      const a = u.screen.a, w = Math.abs(Math.sin(a)), h = Math.abs(Math.cos(a));
      reserve(x,y,m.size*(w+.3*h)+4,m.size*(h+.3*w)+8);
      names.push(m); continue;
    }
    if (!fits(x, y, m.size || 26, m.size || 19) && m.rank < 4) {
      crowded.push(m);
      continue;
    }
    reserve(x, y, Math.max(m.size,m.rank === 4 ? 47 : 28),
      Math.max(m.size+5,m.rank === 4 ? 40 : p.moving ? 30 : 22));
    names.push(m);
  }
  // Finish the full signs before fitting smaller ones. A leader must
  // never take the last space where a sign fits at its own position.
  for (const m of crowded) {
    const { u, x, y } = m;
    if (fits(x, y, 16, 12)) {
      reserve(x, y, 21, 16);
      m.compact = true;
      u.screen = { x, y: y - 3, w: 18, h: 7, a: 0 };
      if (m.size) {
        m.size=19;
        u.screen={x,y:y-9,w:18,h:19,a:0,size:19};
      }
      names.push(m);
    } else {
      u.screen = { x, y: y - .5, w: 8, h: 2, a: 0 };
      dots.push(m);
    }
  }
  for (const { x, y } of dots) reserve(x, y, 11, 11);
  for (const { u, x, y, color, previous } of dots) {
    const expand = V.paused || (V.mouse && Math.hypot(V.mouse[0]-x, V.mouse[1]-y) < 94);
    const ink = u.pose.state === 'surrender' ? '#77756a' : color;
    // In a tight group, keep room for names until the reader inspects it.
    const busy = !expand && dots.some(q => q.u.callout && Math.abs(q.x-x) < 54 && Math.abs(q.y-y) < 54);
    const inside = x > l && x < edge && y > 12 && y < bottom - 12;
    const offset = inside && !busy && signOffset(x, y, fits, previous, expand);
    if (offset) {
      const X = x + offset[0], Y = y + offset[1];
      u.callout = { x: X, y: Y, offset };
      reserve(X, Y, 32, 26);
      reserve(x + offset[0] * .55, y + offset[1] * .55, 5, 5);
      names.push({ u, x: X, y: Y, color, size:sheet.pieces.has(u) ? 25 : 0 });
      stroke(g, [[x,y],[X,Y]], art.halo, 4);
      stroke(g, [[x,y],[X,Y]], ink, 1.6);
    }
  }
  const land=fieldEffects(g,V,stamp);
  for (const m of names) if (m.rank !== 4) drawSign(m);
  for (const { u, x, y, color } of dots) {
    g.beginPath(); g.arc(x, y, u.callout ? 3 : 4.5, 0, 2 * Math.PI);
    g.strokeStyle = art.halo; g.lineWidth = 3; g.stroke();
    g.fillStyle = u.pose.state === 'surrender' ? '#77756a' : color; g.fill();
  }
  if (selected?.pose) {
    const mark = names.find(m => m.u === selected);
    if (mark) drawSign(mark);
    const p = selected.pose;
    g.beginPath(); g.arc(sx(p.x), sy(p.y), Math.max(22,selected.screen.h/2+6), 0, Math.PI * 2);
    g.strokeStyle = art.halo; g.lineWidth = 5; g.stroke(); g.strokeStyle = art.ink; g.lineWidth = 2; g.stroke();
  }
  function nameUnit(m, extend = false) {
    const { u, x, y, color, rank } = m, lit = m === spoken;
    const label = lettering(sheet, u.short, art.type, u.pose.state === 'surrender' ? art.ink : color);
    const w = label.w, h = 20;
    const gap = m.size ? m.size*.55 + 7 : 0;
    const d = w / 2 + (gap || (lit ? 31 : rank === 4 ? 26 : u.pose.moving ? 21 : 16));
    const dyName = gap ? gap+10 : lit ? 40 : rank === 4 ? 32 : 28;
    const shift = rank === 4 ? 12 : 19;
    const positions = extend ? [[d+16,-32], [-d-16,-32], [d+16,32], [-d-16,32]] :
      [[d,0], [-d,0], [0,-dyName], [0,dyName], [d,-shift], [d,shift], [-d,-shift], [-d,shift]];
    // Try the flanks and rear before printing across the muzzle.
    if (u.pose.fire && !u.callout) {
      const a=u.pose.h*Math.PI/180;
      const forward=([dx,dy])=>dx*Math.sin(a)-dy*Math.cos(a)>8;
      positions.sort((a,b)=>forward(a)-forward(b));
    }
    for (const [dx, dy] of positions) {
      const X = x + dx, Y = y + dy;
      if (!fits(X, Y, w, h)) continue;
      if (extend) {
        const end = X - Math.sign(dx) * w / 2;
        if (!fits((end+x)/2, y+dy/2, 3, 3)) continue;
        const path = [[x+Math.sign(dx)*12, y+Math.sign(dy)*11], [end,Y]];
        stroke(g, path, art.halo, 3.5);
        stroke(g, path, color, 1.4);
        reserve((end+x)/2, y+dy/2, 6, 6);
      }
      print(g, label, X, Y);
      reserve(X, Y, w, h);
      u.tag = [X - w / 2, Y - h / 2, X + w / 2, Y + h / 2]; break;
    }
  }
  // Draw over nearby dots and give the spoken name first choice of space.
  if (spoken) {
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    narrationRing(g, art, spoken.x, spoken.y, still ? 0 : point.age, point.opacity, spoken.size);
    drawSign(spoken);
    nameUnit(spoken);
  }
  for (const f of B.features) {
    if ((f.type !== 'airstrike' && f.type !== 'gunfire') || t < f.from || t >= f.until) continue;
    const x = sx(f.at[0]), y = sy(f.at[1]), radius = (f.spread ?? 150) * z;
    raid(g, x, y, radius, art.alert);
    const label = lettering(sheet, f.type === 'gunfire' ? 'GUNFIRE' : 'AIR ATTACK', 'bold 13px Arial', art.alert), dx = radius + label.w / 2 + 5;
    for (const [X, Y] of [[x - dx, y], [x + dx, y], [x, y - radius - 13], [x, y + radius + 13]]) {
      if (!fits(X, Y, label.w, 18)) continue;
      print(g, label, X, Y); reserve(X, Y, label.w, 18); break;
    }
  }
  land.draw();
  fire?.();
  for (const m of names) nameUnit(m);
  // A last short line to a name in open country, never a second line
  // off a sign that already has a leader.
  if (signs.length < 27) {
    for (const m of names) if (!m.kind && !m.u.tag && !m.u.callout && m.rank !== 4) nameUnit(m, true);
  }
  for (const f of B.features) {
    if (!f.name || !f.at || t < f.from || t >= f.until || f.type === 'airstrike' || f.type === 'gunfire') continue;
    const x = sx(f.at[0]), y = sy(f.at[1]);
    const hill = /^(Djebel|Eastern|Faïd Pass)/.test(f.name), town = f.name === B.name;
    const label = lettering(sheet, ...art.place(f, town));
    const w = label.w;
    if (f.rot) {
      const a = -f.rot * Math.PI / 180, width = Math.abs(Math.cos(a)) * w + 16, h = Math.abs(Math.sin(a)) * w + 15;
      if (!fits(x, y, width, h)) continue;
      reserve(x, y, width, h);
      g.save(); g.translate(x, y); g.rotate(a); print(g, label, 0, 0); g.restore();
      continue;
    }
    if (x < left || x > right) continue;
    const X = clamp(x, l + w / 2 + 4, edge - w / 2 - 4);
    for (const dy of hill || town ? [0, -21, 21, -40, 40] : [0, -16, 16]) {
      if (!fits(X, y + dy, w, 19)) continue;
      reserve(X, y + dy, w, 19); print(g, label, X, y + dy); break;
    }
  }
  fly?.();
  // Marginal rules and a scale that stays true through a manual zoom.
  g.restore();
  art.margin(g, V, l, edge, bottom);
}

export const chapterNumber = (e, b) => 'Chapter ' + String(b.events.indexOf(e) + 1).padStart(2, '0') + ' of ' + b.events.length;
