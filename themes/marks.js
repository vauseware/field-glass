// What a unit is doing, read one way for every skin, and the marks the skins share to show it (ADR-0017). Everything
// here draws in the unit's own frame: front edge at y = -2, ranks back to y = h + 1.
import { mulberry32, hash } from '../sim.js';

export const state = U => (U.gone ? 'surrender' : U.rout ? 'rout' : U.p.state === 'charge' ? 'charge' : U.p.state === 'retreat' ? 'retreat' : U.go ? 'march' : 'stand');
export const open = U => !U.art && U.type !== 'armor' && !U.ship && U.p.state !== 'column' && (U.p.state === 'skirmish' || !!U.u.loose);

// A formed body is one piece; open order is a chain of small ones. [x, width] each.
export function segs(U, piece = 5, gap = 3) {
  const w = U.w;
  if (!open(U)) return [[-w / 2, w]];
  const n = Math.max(2, Math.round((w + gap) / (piece + gap))), pw = (w - gap * (n - 1)) / n;
  return Array.from({ length: n }, (_, i) => [-w / 2 + i * (pw + gap), pw]);
}

// A routed body: its pieces knocked out of line, the same way every frame. draw(x, y, w, h) paints one piece in its
// own turned frame.
export function shards(ctx, U, draw) {
  const rnd = mulberry32(hash(U.u.id) + 7), n = Math.max(3, Math.min(7, Math.round(U.w / 9))), pw = U.w / n, D = U.h + 3, ph = Math.max(4, D * 0.5);
  for (let i = 0; i < n; i++) {
    ctx.save();
    ctx.translate(-U.w / 2 + (i + 0.5) * pw + (rnd() - 0.5) * 3, D / 2 - 2 + (rnd() - 0.5) * Math.min(12, D + 2)); ctx.rotate((rnd() - 0.5) * 1.4);
    draw(-pw * 0.38, -ph / 2, pw * 0.76, ph);
    ctx.restore();
  }
}

// The point on the front: small standing, bold on the march, doubled in a charge, hollow when withdrawing.
export function point(ctx, kind, { ink, halo, base = -2.5 }) {
  const tri = (y, L, hw, hollow) => {
    ctx.beginPath(); ctx.moveTo(-hw, y); ctx.lineTo(0, y - L); ctx.lineTo(hw, y); ctx.closePath();
    ctx.lineWidth = hollow ? 4 : 2.2; ctx.strokeStyle = halo; ctx.stroke();
    if (hollow) { ctx.fillStyle = halo; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = ink; ctx.stroke(); } else { ctx.fillStyle = ink; ctx.fill(); }
  };
  if (kind === 'stand') tri(base, 6, 4);
  else if (kind === 'march') tri(base, 10, 6);
  else if (kind === 'retreat') tri(base, 10, 6, true);
  else if (kind === 'charge') { tri(base, 9, 6.5); tri(base - 7.5, 9, 6.5); }
}

// The block three skins draw. o: { col, ink, paper, lw, alpha (of the fill), shadow (cast on the sheet), rule (the
// front rank in ink), cav: 'half' (cut corner to corner, the rear half inked) | 'slash' }. Routed it is in pieces;
// surrendered, an empty frame; militia and riflemen have a broken outline. Returns the unit's state.
export function block(ctx, U, o) {
  const { h } = U, st = state(U), D = h + 3, lw = o.lw ?? 1.1;
  if (st === 'rout') {
    shards(ctx, U, (x, y, pw, ph) => { ctx.fillStyle = o.col; ctx.fillRect(x, y, pw, ph); ctx.lineWidth = 1; ctx.strokeStyle = o.ink; ctx.strokeRect(x, y, pw, ph); });
    return st;
  }
  for (const [x, pw] of segs(U)) {
    if (o.shadow) { ctx.fillStyle = 'rgba(30,18,6,0.25)'; ctx.fillRect(x + 2, 0, pw, D); }
    ctx.fillStyle = o.col; ctx.globalAlpha = o.alpha ?? 1; ctx.fillRect(x, -2, pw, D); ctx.globalAlpha = 1;
    if (U.gone) { if (pw > 8) { ctx.fillStyle = o.paper; ctx.fillRect(x + 2.5, 0.5, pw - 5, D - 5); } }
    else if (U.cav) {
      ctx.beginPath(); ctx.moveTo(x, -2); ctx.lineTo(x + pw, h + 1);
      if (o.cav === 'half') { ctx.lineTo(x, h + 1); ctx.closePath(); ctx.fillStyle = 'rgba(20,14,8,0.55)'; ctx.fill(); }
      ctx.lineWidth = 1.2; ctx.strokeStyle = o.ink; ctx.stroke();
    }
    ctx.lineWidth = lw; ctx.strokeStyle = o.ink;
    if (U.mil) ctx.setLineDash([4, 2.5]);
    ctx.strokeRect(x, -2, pw, D); ctx.setLineDash([]);
    if (o.rule) { ctx.fillStyle = o.ink; ctx.fillRect(x, -3.5, pw, 2.5); }
  }
  return st;
}

// A tank from above, nose toward -y, filled in the caller's style. `s` is its length in px. 1918: the hull between
// its two tracks. 1943: hull on its tracks, turret, gun.
export function tank1918(ctx, s) {
  const w = s * 0.62, t = w * 0.26;
  ctx.fillRect(-w / 2, -s / 2, t, s); ctx.fillRect(w / 2 - t, -s / 2, t, s);
  ctx.beginPath(); ctx.moveTo(-w / 2 + t, -s * 0.34); ctx.lineTo(0, -s * 0.56); ctx.lineTo(w / 2 - t, -s * 0.34); ctx.lineTo(w / 2 - t, s * 0.4); ctx.lineTo(-w / 2 + t, s * 0.4); ctx.closePath(); ctx.fill();
}
export function tank1943(ctx, s) {
  const w = s * 0.58;
  ctx.fillRect(-w / 2, -s / 2, w, s);
  ctx.beginPath(); ctx.arc(0, s * 0.06, s * 0.21, 0, 7); ctx.fill();
  ctx.fillRect(-s * 0.045, -s * 0.78, s * 0.09, s * 0.8);
}
// Armor's vehicles where the app laid them out (U.dots, one each), turned the way the unit faces; draw() paints one at
// the origin. Each is drawn larger than life, so where they would overlap (closer than `room` px) only every second or
// third is drawn: a troop never merges into a bar.
export function vehicles(ctx, U, room, draw) {
  const D = U.dots;
  if (!D) return;
  const gap = D.length > 2 ? Math.hypot(D[2] - D[0], D[3] - D[1]) : room, step = Math.max(1, Math.ceil(room / Math.max(gap, 0.5))) * 2;
  for (let i = 0; i < D.length; i += step) { ctx.save(); ctx.translate(D[i], D[i + 1]); ctx.rotate(U.a); draw(); ctx.restore(); }
}

// A warship from above, `L` px long, as one closed path: the bow's point on the front at (0, -2), the shoulders flaring
// to a parallel midships beam of L * 0.29, the run tapering aft to a flat transom at y = L - 2.
export function hull(ctx, L) {
  const b = L * 0.145, y = f => L * f - 2;
  ctx.beginPath(); ctx.moveTo(0, -2);
  ctx.bezierCurveTo(b * 0.45, y(0.05), b, y(0.13), b, y(0.22)); ctx.lineTo(b, y(0.7)); ctx.quadraticCurveTo(b, y(0.92), b * 0.65, y(1));
  ctx.lineTo(-b * 0.65, y(1)); ctx.quadraticCurveTo(-b, y(0.92), -b, y(0.7)); ctx.lineTo(-b, y(0.22)); ctx.bezierCurveTo(-b, y(0.13), -b * 0.45, y(0.05), 0, -2);
  ctx.closePath();
}

// White water behind a ship under way, `alpha` opaque: the two arms of its wake fanning out from the stern with churned
// water between them, and the foam of its screws.
export function wake(ctx, L, style, alpha = 0.5) {
  const b = L * 0.145, y0 = L - 2, y1 = L + L * 0.45, a = ctx.globalAlpha * alpha;
  ctx.save(); ctx.strokeStyle = ctx.fillStyle = style; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.globalAlpha = a * 0.35; ctx.beginPath(); ctx.moveTo(-b * 0.6, y0); ctx.lineTo(-b * 1.9, y1); ctx.quadraticCurveTo(0, y1 - L * 0.12, b * 1.9, y1); ctx.lineTo(b * 0.6, y0); ctx.fill();
  ctx.globalAlpha = a; ctx.lineWidth = 1.3; ctx.beginPath(); ctx.moveTo(-b * 0.6, y0); ctx.lineTo(-b * 1.9, y1); ctx.moveTo(b * 0.6, y0); ctx.lineTo(b * 1.9, y1); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-b * 0.55, y0); ctx.lineTo(0, y0 + L * 0.3); ctx.lineTo(b * 0.55, y0); ctx.fill();
  ctx.restore();
}

// A ship unit's hulls where the app laid them out (U.dots, one a ship), each bow on its dot, turned the way the unit
// heads. A column keeps the length of a hull between bows and a line half of one; closer, only every second or third is
// drawn, as with vehicles. A routed ship is knocked off its course, the same way every frame. draw(i) paints the i-th
// hull at the origin.
export function ships(ctx, U, L, draw) {
  const D = U.dots ?? [U.x, U.y], room = U.p.state === 'column' ? L * 1.05 : L * 0.55;
  const gap = D.length > 2 ? Math.hypot(D[2] - D[0], D[3] - D[1]) : room, step = Math.max(1, Math.ceil(room / Math.max(gap, 0.5))) * 2;
  const rnd = state(U) === 'rout' ? mulberry32(hash(U.u.id) + 13) : null;
  for (let i = 0; i < D.length; i += step) {
    ctx.save(); ctx.translate(D[i], D[i + 1]); ctx.rotate(U.a + (rnd ? (rnd() < 0.5 ? -1 : 1) * (0.25 + rnd() * 0.35) : 0)); draw(i / 2); ctx.restore();
  }
}
