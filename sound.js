// Battle sound (docs/specs/battle-sound.md, "The overhead mix"): the battle as an observer above the field hears it.
// The mix is built up a layer at a time, and each layer sounds only while the map shows that action in view. Nothing
// fills the gaps: a quiet stretch is quiet. Eight layers: aircraft, artillery, naval guns, big explosions, small arms,
// cavalry at the gallop, airborne transports and glider tugs, and the far rumble of fire under fighting (ADR-0027, ADR-0044).
// The mix is sparse (ADR-0029): a few telling sounds at a time stand for the fighting, never one sound per shot.

import { caveAt } from './sim.js';

// The library's era for each war (sounds/<era>/manifest.json).
export const ERAS = { 'American Revolutionary War': 'flintlock', 'War of 1812': 'flintlock', 'Civil War': 'percussion', 'World War I': 'great-war', 'World War II': 'ww2' };
// Each layer is a bus with its own fader, in dB. Set by ear and measured on bounces (?mixer shows the faders).
// The held beds (hooves, transport, rumble) sit low, so the events stand out from them.
// `script` is the scripted sounds of ADR-0038: it does not duck under the narrator, so it sits lower than the events.
// Every battle has scripted sounds, so they are the level the rest is set against. Aircraft sat at +8 dB, set against
// the chance gunfire on the guns fader, 14 dB over the scripted sounds; Dave, 2026-12-14: "very loud relative to
// everything else". Aircraft are heard at half the distance (ear), which adds about 3 dB more.
export const LAYERS = { air: -4, guns: 4, naval: 5, blasts: 6, arms: -2, hooves: -2, transport: 0, rumble: -9, script: -6 };
// The sparse mix's tunables (ADR-0029), all in one place; ?mixer shows each one and keeps changes in this browser.
// budget: the most sounds at once, held layers and aircraft included. gap<Layer>: the fewest seconds from one event of
// a layer to its next. rate<Layer>: once the gap is up, the chance per second of the next event, which does not grow
// with the number of units firing. smallArms: 1 plays small arms, 0 leaves them out.
export const SPARSE = { budget: 3, gapGuns: 4, gapNaval: 5, gapArms: 7, gapBlasts: 5, rateGuns: 0.3, rateNaval: 0.25, rateArms: 0.15, rateBlasts: 0.25, smallArms: 1 };
const HEIGHT = 0.6; // the listener's height, as a share of the view's width
const LONG = new Set(['air', 'transport']); // an aircraft take may run to 30 s and 500 KB; every other take 10 s and 200 KB
// Older skins still carry ships as artillery units (ADR-0024); match those by name alongside type === 'ship'.
const NAVAL = /^(USS|HMS)\b|gunboat|schooner|sloop|floating batter|^the louisiana|^the transport/i;
const MAX_MINES = 2; // mines that fire together stagger; they are scripted moments, so they skip the gap and budget
const XF = 2; // seconds of crossfade from one take to the next in a held layer (hooves, transports, rumble)
const RUMBLE_FIGHT = 1.5; // the weight of fighting on screen at which the far rumble is at its full level
const TAIL = 1.5; // the longest fade at the end of a take that plays out (tailFade)
const PASS = 7; // real seconds per pass of a drawn air strike: themes/ww2.js air() flies the flight across the target every 7 s
// Every take that plays to its end fades out over the last quarter of what is heard, at most TAIL seconds (Dave,
// 2026-12-14: "too many audio clips end abruptly. Everything needs a fade"). Many takes are cut out of longer recordings
// with only the 50 ms fade the cut bakes in, and a volley or an engine still at full level then stops dead. A held layer,
// a held scripted sound and a drone sweep set their own fades and do not take this one. `seconds`: real seconds heard.
export function tailFade(seconds) { return Math.max(0, Math.min(TAIL, 0.25 * seconds)); }
const FALL = Float32Array.from({ length: 24 }, (_, i) => Math.cos((i / 23) * Math.PI / 2)); // equal-power, 1 to 0

// The Doppler shift of a drone take: each aircraft of the flight passes at SPEED m/s, CLOSEST m from the listener at
// the most, so its pitch falls as it goes by. Pass takes were recorded going by and keep their own shift.
const SOUND = 343, SPEED = 110;
export function doppler(x, closest) { // x: the aircraft's distance along its track past the crossing, in metres
  const r = Math.hypot(x, closest);
  return { rate: SOUND / (SOUND + (SPEED * x) / r), near: closest / r };
}

// ---------- the ear and pools: pure, so tools/check.mjs can test them ----------

// How a source is heard from above. The listener hangs over the centre of the view, higher the wider the view, so zoomed
// out the whole field is far below and zoomed in the near battery is close. `h` is the source's distance across the ground
// from the centre of the view, in metres; `span` the width of the view in metres. Aircraft fly up near the listener, so
// they are heard at half the distance. Returns the gain, the low-pass cutoff (air takes the highs off a far sound) and
// the share sent to the reverb. `height` is the listener's height as a share of the view's width (?mixer sets it).
const MILE = 1600;
export function ear(h, span, air = false, height = 0.6) {
  const r = Math.hypot(h, height * span) * (air ? 0.5 : 1);
  return {
    r,
    gain: Math.min(1, (MILE / r) ** 0.5),
    cutoff: Math.max(450, Math.min(9000, 9000 * (MILE / r) ** 0.9)),
    wet: Math.max(0.03, Math.min(0.2, 0.06 + 0.05 * Math.log2(r / MILE))), // Dave, 2026-11-28: the first mix had too much reverb
  };
}

export const isShip = u => u.type === 'ship' || (u.type === 'artillery' && NAVAL.test(u.name ?? ''));
export const isMine = f => f.blast === true || (f.type === 'works' && f.from != null && /\bmines?\b/i.test(f.name ?? ''));
export function mineCenter(f) {
  if (f.at) return f.at;
  const pts = f.pts ?? [];
  const n = pts.length > 1 && pts[0][0] === pts.at(-1)[0] && pts[0][1] === pts.at(-1)[1] ? pts.length - 1 : pts.length;
  if (!n) return [0, 0];
  let x = 0, y = 0;
  for (let i = 0; i < n; i++) { x += pts[i][0]; y += pts[i][1]; }
  return [x / n, y / n];
}
function caveCenter(f) {
  const ms = f.mouths ?? [];
  if (!ms.length) return [0, 0];
  let x = 0, y = 0;
  for (const m of ms) { x += m[0]; y += m[1]; }
  return [x / ms.length, y / ms.length];
}
const placeIn = view => {
  const z = view.sx(1) - view.sx(0), span = view.W / z, cx = view.W / 2, cy = view.H / 2;
  return {
    z, span,
    at(wx, wy) {
      const sx = view.sx(wx), sy = view.sy(wy), on = sx >= 0 && sx <= view.W && sy >= 0 && sy <= view.H;
      return { pan: Math.max(-1, Math.min(1, (sx - cx) / cx)), h: Math.hypot(sx - cx, sy - cy) / z, sx, on };
    },
  };
};

// What the battle sounds like this frame. `units` carry their pose (sim.js unitAt); `view` maps world to screen
// ({ sx, sy, W, H, height, prevT }). Returns each active layer's sources.
export function listen(b, era, t, units, view) {
  const ww = era === 'great-war' || era === 'ww2', kits = b.sound?.kit ?? {}, P = placeIn(view);
  const guns = [], air = [], naval = [], bombs = [], mines = [], arms = [], hooves = [], transports = [];
  let fight = 0; // the weight of the guns, ships and small arms firing on screen: the far rumble follows it
  for (const u of units) {
    const p = u.pose;
    if (!p || p.state === 'surrender') continue;
    const at = P.at(p.x, p.y), kit = kits[u.side] ?? null;
    if (u.type === 'cavalry' && p.state === 'charge') {
      hooves.push({ unit: u, side: u.side, w: Math.min(1, Math.max(0.3, p.strength / 300)) * (at.on ? 1 : 0.25), pan: at.pan, ...ear(at.h, P.span, false, view.height) });
    }
    if (!(p.fire > 0)) continue;
    let w = 0;
    if (isShip(u)) {
      const barrels = u.guns ?? (u.type === 'ship' ? p.strength * 4 : p.strength);
      w = p.fire * Math.min(1, Math.max(0.5, barrels / 8));
      naval.push({ unit: u, side: u.side, kit, w: w * (at.on ? 1 : 0.5), pan: at.pan, ...ear(at.h, P.span, false, view.height) });
    } else if (u.type === 'artillery' || (u.type === 'armor' && ww)) {
      w = p.fire * Math.min(1, Math.max(0.3, p.strength / 20));
      guns.push({ unit: u, side: u.side, kit, w: w * (at.on ? 1 : 0.5), pan: at.pan, ...ear(at.h, P.span, false, view.height) });
    } else if (u.type !== 'armor') {
      w = p.fire * Math.min(1, Math.max(0.2, p.strength / 250));
      arms.push({ unit: u, side: u.side, kit, w: w * (at.on ? 1 : 0.25), pan: at.pan, ...ear(at.h, P.span, false, view.height) });
    }
    if (at.on) fight += w;
  }
  const crossed = view.prevT != null && t >= view.prevT && t - view.prevT < 600;
  for (const f of b.features ?? []) {
    if (f.type === 'airstrike' && t >= f.from && t < f.until) {
      const at = P.at(f.at[0], f.at[1]);
      air.push({ f, aircraft: f.aircraft ?? null, pan: at.pan, sx: at.sx, z: P.z, span: P.span, ...ear(at.h, P.span, true, view.height) });
      bombs.push({ f, pan: at.pan, ...ear(at.h, P.span, false, view.height) });
    } else if (crossed && isMine(f) && view.prevT < f.from && t >= f.from) {
      const [mx, my] = mineCenter(f), at = P.at(mx, my);
      mines.push({ f, pan: at.pan, ...ear(at.h, P.span, false, view.height) });
    } else if (f.type === 'drop' && t >= fin(f.air?.[0], f.from) && t < fin(f.air?.[1], f.until)) {
      // The transports or tugs are in the air while the skin draws them (sim.js dropAt: from the run-in to the fly-out).
      const [zx, zy] = mineCenter({ pts: f.zone ?? [] }), at = P.at(zx, zy), side = dropSide(b, f);
      transports.push({ f, kind: f.kind, kit: kits[side] ?? null, w: Math.min(1, 0.4 + (f.craft ?? 10) / 100) * (at.on ? 1 : 0.5), pan: at.pan, ...ear(at.h, P.span, true, view.height) });
    } else if (f.type === 'cave' && caveAt(f, t) === 'firing') {
      const [cx, cy] = caveCenter(f), at = P.at(cx, cy);
      arms.push({ f, side: f.side, kit: kits[f.side] ?? null, w: Math.min(1, 0.35 + 0.15 * (f.mouths?.length ?? 1)) * (at.on ? 1 : 0.25), pan: at.pan, ...ear(at.h, P.span, false, view.height) });
    }
  }
  mines.sort((a, c) => a.r - c.r);
  return { guns, air, naval, bombs, mines, arms, hooves, transports, fight };
}
const fin = (x, or) => (Number.isFinite(x) ? x : or);
const charges = u => u.type === 'cavalry' && u.keys?.some(x => x.state === 'charge');
const dropSide = (b, f) => (b.units ?? []).find(u => f.units?.includes(u.id))?.side;

const byKit = (all, kit) => (kit && all.filter(m => m.kit === kit).length ? all.filter(m => m.kit === kit) : all.filter(m => !m.kit));
const matchName = (name, pat) => name.includes(pat) || name.includes(pat.replace(/ /g, '-'));

// The takes a gun plays: its kit's own, else the era's with no kit. A take may name the unit types it suits (`units`)
// and a pattern the unit's name must hold (`match`, such as "155 mm" or "105-mm"); a unit whose name no pattern fits
// plays any take for its type. A World War gun never falls back to another nation's takes: with none of its own it is silent.
export function gunPool(lib, era, u, kit) {
  const all = (lib[era] ?? []).filter(m => m.cue === 'gun' && m.file && !m.parked && (!m.units || m.units.includes(u.type)));
  const mine = byKit(all, kit);
  const named = mine.filter(m => m.match && matchName(u.name ?? '', m.match));
  return named.length ? named : mine;
}
// The takes of one aircraft type. No take of that exact type means silence: an aircraft never plays as another.
export function airPool(lib, era, aircraft) {
  return aircraft ? (lib[era] ?? []).filter(m => m.cue === 'air' && m.file && !m.parked && m.aircraft === aircraft) : [];
}
// Ship guns: heavy takes tagged for ships, matched by kit (else era's kitless). No take means silence, never a field gun.
export function navalPool(lib, era, kit) {
  const all = (lib[era] ?? []).filter(m => m.cue === 'heavy' && m.file && !m.parked && m.units?.includes('ship'));
  return byKit(all, kit);
}
// Naval gunfire shell bursts falling on a target (`fieldglass:cue` salvo): the era's kitless heavy shell-burst takes.
export function salvoPool(lib, era) {
  return (lib[era] ?? []).filter(m => m.cue === 'heavy' && m.file && !m.parked && !m.kit && !m.units?.includes('ship'));
}
// Big explosions (Somme mines, aerial bombs): shared across every war in sounds/common.
export function blastPool(lib) {
  return (lib.common ?? []).filter(m => m.cue === 'blast' && m.file && !m.parked);
}
// Small arms: massed volleys and machine guns only; single close-mic shots stay parked. Matched by kit, never another nation's.
export function armsPool(lib, era, kit) {
  const all = (lib[era] ?? []).filter(m => (m.cue === 'volley' || m.cue === 'mg') && m.file && !m.parked);
  return byKit(all, kit);
}

// Cavalry at the gallop: shared across every war in sounds/common.
export function hoovesPool(lib) {
  return (lib.common ?? []).filter(m => m.cue === 'hooves' && m.file && !m.parked);
}
// Transport aircraft and glider tugs over a drop: the kit's own, else the era's with no kit.
export function transportPool(lib, era, kit) {
  return byKit((lib[era] ?? []).filter(m => m.cue === 'transport' && m.file && !m.parked), kit);
}
// The far rumble: recordings of distant fire, the World Wars' guns and the black-powder eras' massed musketry and
// cannon (ADR-0044). The audition page's synth rumble never plays.
export function rumblePool(lib, era) {
  return (lib[era] ?? []).filter(m => m.cue === 'field' && m.file && !m.parked);
}

// The take a scripted cue names (ADR-0038): "<dir>/<file>", where dir is the battle's era or common. null unless the
// library has it with a file and it is not parked.
export function takeOf(lib, era, take) {
  const [dir, file] = String(take ?? '').split('/');
  return (dir === era || dir === 'common') ? (lib[dir] ?? []).find(m => m.file === file && !m.parked) ?? null : null;
}
// A held scripted sound (ADR-0040): the voices that make a take last `hold` seconds. The take plays once from its
// start, then again and again from inside its opening fade, each repeat rising over `x` seconds as the one before
// falls, on equal-power curves. `dur` is the take's length, `m.fade` its baked fades and `m.loop` the overlap.
// Each voice is { at, offset, rise, fall: [from, to] | null }, in seconds from the first; the last fades out at `hold`.
export const LOOP = 0.5; // the overlap of a take that names none
export function loopPlan(dur, m, hold) {
  const [fi, fo] = m.fade ?? [0.05, 0.05], a = fi, b = dur - fo, x = Math.max(0.02, Math.min(m.loop ?? LOOP, (b - a) / 2)), step = b - a - x;
  const out = Math.min(Math.max(fo, 0.3), hold / 2), plan = [];
  if (!(hold > dur) || !(step > 0.05)) return [{ at: 0, offset: 0, rise: 0, fall: hold < dur ? [hold - out, hold] : null }];
  for (let at = 0, offset = 0, i = 0; at < hold - out && i < 500; i++) {
    const over = at + (b - x - offset), last = over >= hold - out - x; // where the next repeat would come in
    plan.push({ at, offset, rise: i ? x : 0, fall: last ? (at + dur - offset > hold ? [hold - out, hold] : null) : [over, over + x] });
    if (last) break;
    at = over; offset = a;
  }
  return plan;
}
// Each play of a scripted take varies a little (ADR-0043), as the layers' events do, so a take that many cues name does
// not sound the same each time: { rate, gain }, rate 1 ± VARY.rate (pitch and length move together) and gain ± VARY.dB
// as a factor. A take always plays from its start, since a cue times its first shot to a word. A held sound varies its
// gain only: its rate stays 1, the rate loopPlan's timing is worked out for.
export const VARY = { rate: 0.03, dB: 1.5 };
export function vary(rng = Math.random, held = false) {
  const r = 1 + VARY.rate * (2 * rng() - 1), d = VARY.dB * (2 * rng() - 1);
  return { rate: held ? 1 : r, gain: 10 ** (d / 20) };
}
// The scripted takes of a battle: [{ dir, m }] for each cue that names one the library has.
export function scripted(lib, era, b) {
  const out = [];
  for (const e of b.events ?? []) for (const c of e.cues ?? []) { const m = takeOf(lib, era, c.take); if (m && !out.some(x => x.m === m)) out.push({ dir: c.take.split('/')[0], m }); }
  return out;
}

// Every take this battle can actually play, with its sounds/<dir> folder. Shared by the loader and by credits(), so
// Sources always matches the library takes the battle loads and plays. A battle with scripted sounds plays no chance
// event of guns, ships or small arms (ADR-0038), so their pools stay out of it.
export function playable(lib, era, b, briefing = false) {
  const script = scripted(lib, era, b);
  if (briefing) return [...script, ...rumblePool(lib, era).map(m => ({ dir: era, m }))];
  const ww = era === 'great-war' || era === 'ww2', kits = b.sound?.kit ?? {}, seen = new Set(), out = [];
  const add = (dir, list) => { for (const m of list) if (!seen.has(m)) { seen.add(m); out.push({ dir, m }); } };
  const chance = list => { if (!script.length) add(era, list); };
  for (const u of b.units ?? []) {
    const kit = kits[u.side] ?? null;
    if (isShip(u)) chance(navalPool(lib, era, kit));
    else if (u.type === 'artillery' || (u.type === 'armor' && ww)) chance(gunPool(lib, era, u, kit));
    else if (u.type !== 'armor') chance(armsPool(lib, era, kit));
    if (charges(u)) add('common', hoovesPool(lib));
  }
  for (const f of b.features ?? []) {
    if (f.type === 'airstrike') { add(era, airPool(lib, era, f.aircraft)); add('common', blastPool(lib)); }
    else if (f.type === 'gunfire') chance(salvoPool(lib, era));
    else if (isMine(f)) add('common', blastPool(lib));
    else if (f.type === 'cave') chance(armsPool(lib, era, kits[f.side] ?? null));
    else if (f.type === 'drop') add(era, transportPool(lib, era, kits[dropSide(b, f)] ?? null));
  }
  if ((b.units ?? []).length) add(era, rumblePool(lib, era));
  for (const { dir, m } of script) add(dir, [m]);
  return out;
}

// What a battle shows that wants a sound, and how many takes each want has (tools/sound-audit.mjs). Each want is
// { layer, key, takes, live }: `key` names the pool (layer and kit, or the aircraft), `takes` the unparked takes it
// resolves to now, and `live` false for an action shown on the map that no layer plays yet.
export function needs(lib, era, b) {
  const ww = era === 'great-war' || era === 'ww2', kits = b.sound?.kit ?? {}, out = new Map();
  const want = (layer, key, takes, live = true) => {
    const k = `${layer}|${key}`, w = out.get(k);
    if (!w || takes < w.takes) out.set(k, { layer, key, takes, live });
  };
  for (const u of b.units ?? []) {
    const kit = kits[u.side] ?? null, k = kit ?? 'any';
    if (isShip(u)) want('naval', k, navalPool(lib, era, kit).length);
    else if (u.type === 'artillery' || (u.type === 'armor' && ww)) want('guns', `${u.type === 'armor' ? 'tank' : 'field'} ${k}`, gunPool(lib, era, u, kit).length);
    else if (u.type !== 'armor') want('arms', k, armsPool(lib, era, kit).length);
    if (charges(u)) want('hooves', 'charge', hoovesPool(lib).length);
  }
  if ((b.units ?? []).length) want('rumble', ww ? 'far guns' : 'far fire', rumblePool(lib, era).length);
  for (const f of b.features ?? []) {
    if (f.type === 'airstrike') { want('air', f.aircraft ?? 'unnamed', airPool(lib, era, f.aircraft).length); want('blasts', 'bombs', blastPool(lib).length); }
    else if (f.type === 'gunfire') want('naval', 'salvo', salvoPool(lib, era).length);
    else if (isMine(f)) want('blasts', 'mines', blastPool(lib).length);
    else if (f.type === 'cave') want('arms', kits[f.side] ?? 'any', armsPool(lib, era, kits[f.side] ?? null).length);
    else if (f.type === 'drop') {
      const kit = kits[(b.units ?? []).find(u => f.units?.includes(u.id))?.side] ?? null;
      want('transport', `${f.kind === 'glider' ? 'tugs' : 'transports'} ${kit ?? 'any'}`, transportPool(lib, era, kit).length);
    }
  }
  return [...out.values()];
}

// needs() over many battles, per war: one row per pool with the fewest takes any battle gets and the battles that want
// it. `battles` is [{ id, war, b }] in index order. Shared by tools/sound-audit.mjs and the sound review page.
export function audit(lib, battles) {
  const wars = new Map();
  for (const { id, war, b } of battles) {
    const rows = wars.get(war) ?? wars.set(war, new Map()).get(war);
    for (const w of needs(lib, ERAS[war], b)) {
      const k = `${w.layer} ${w.key}`, r = rows.get(k) ?? rows.set(k, { ...w, battles: [] }).get(k);
      r.takes = Math.min(r.takes, w.takes); r.battles.push(id);
    }
  }
  return new Map([...wars].map(([war, rows]) => [war, [...rows.values()].sort((a, c) => (a.live === c.live ? a.takes - c.takes : a.live ? -1 : 1))]));
}

// Every take the battle can play that names its maker, for the Sources dialog: each CC BY or CC BY-SA take, and each
// take a person made for Field Glass (`own`, with an author). The sound studio's own renders, by "Field Glass", need none.
export const ownMade = m => m.licence === 'own' && !!m.author && m.author !== 'Field Glass';
// Two takes cut from one recording for one use read the same in Sources, so the second is left out.
export function credits(lib, era, b, briefing = false) {
  const listed = new Set(), line = m => JSON.stringify([m.source, m.title, m.author, m.licence, m.equipment, !!m.standIn]);
  return playable(lib, era, b, briefing).map(x => x.m).filter(m => (/^CC-BY/.test(m.licence) || ownMade(m)) && !listed.has(line(m)) && listed.add(line(m)));
}

// ---------- the sparse mix (ADR-0029): pure, so tools/check.mjs can test it ----------

// A shuffle-bag: every take of a pool plays once, in a shuffled order, before any take plays again, and a new round
// never starts with the take that ended the last one. `busy(m)` says a take is sounding on another stream: it is
// passed over for now. Returns a function (pool, busy) => take, or null when every take left is busy.
export function shuffleBag(rng = Math.random) {
  let left = [], last = null;
  return (pool, busy = () => false) => {
    left = left.filter(m => pool.includes(m));
    if (!left.length) {
      left = pool.slice();
      for (let i = left.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [left[i], left[j]] = [left[j], left[i]]; }
      if (left.length > 1 && left[0] === last) left.push(left.shift());
    }
    const i = left.findIndex(m => !busy(m));
    if (i < 0) return null;
    last = left.splice(i, 1)[0];
    return last;
  };
}
// The one source a layer's next event is heard from: one of the three loudest firing units, picked by loudness. Many
// units firing make one occasional sound, placed where the fighting is loudest, never a sound for each of them.
export function representative(list, rng = Math.random) {
  const loud = s => s.w * s.gain, top = list.filter(s => loud(s) > 0).sort((a, b) => loud(b) - loud(a)).slice(0, 3);
  if (!top.length) return null;
  let x = rng() * top.reduce((n, s) => n + loud(s), 0);
  for (const s of top) if ((x -= loud(s)) <= 0) return s;
  return top.at(-1);
}
// The chance per second of a layer's next event once its gap is up: the layer's rate times the strongest source's
// weight (at most 1). Fifty units firing are no more often heard than one.
export const eventRate = (rate, list) => rate * Math.min(1, Math.max(0, ...list.map(s => s.w)));
// The gate on every one-shot event: fewer than `budget` sounds are playing, held layers and aircraft included, and
// the layer's gap since its last event is up. `tune()` gives the live tunables (SPARSE, as ?mixer has set them).
export function director(tune = () => SPARSE) {
  const next = new Map(), gapOf = layer => tune()[`gap${layer[0].toUpperCase()}${layer.slice(1)}`] ?? 0;
  return {
    may: (layer, now, sounding) => sounding < tune().budget && now >= (next.get(layer) ?? -Infinity),
    fired(layer, now) { next.set(layer, now + gapOf(layer)); },
  };
}

// ---------- the engine ----------

const rnd = (a, b) => a + Math.random() * (b - a);
const dB = x => 10 ** (x / 20);
function impulse(c) { // a short, dark tail: open ground heard from high up, about 2 s to fall 60 dB
  const n = c.sampleRate * 2.2, buf = c.createBuffer(2, n, c.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch); let y = 0;
    for (let i = 0; i < n; i++) { const t = i / c.sampleRate; y += 0.08 * ((Math.random() * 2 - 1) - y); d[i] = y * Math.exp(-t * 3.2) * Math.min(1, t / 0.04) * 4; }
  }
  return buf;
}
let mixLevels = { ...LAYERS, height: HEIGHT, ...SPARSE };
try { Object.assign(mixLevels, JSON.parse(localStorage.getItem('fieldglass.mix') ?? '{}')); } catch {}

// A briefing has one fixed stereo image, independent of pan, zoom and window
// size. The reader hears one illustration per cue. Leave room for the next
// sentence after a sustained pass. A recorded flyby keeps its natural peak.
export function briefingCue(x, extent, m) {
  const air = m.cue === 'air', sustained = air || m.cue === 'engine';
  // At 1500 the long take would run through the report of Vause's capture.
  const limit = m.file === 'air-39.m4a' ? 8 : Math.max(8, (m.peak ?? 0) + 3);
  return { pan: 0.46 * x / (extent / 2), cutoff: sustained ? 1800 : 3200, wet: 0.08,
    gain: air ? 0.35 : sustained ? 0.49 : 0.72, limit: air ? limit : Infinity };
}

// One battle's sound. The takes load on start(), which a Play click calls.
export function soundFor(b, era, lib, briefing = false) {
  const holding = new Set(); // the voices of held scripted sounds (ADR-0040), stopped when play stops
  let c = null, master, duck, battle, told, verb, loaded = null, level = { on: true, volume: 0.6 }, prevT = null, liveMode = false;
  const bus = {}, bufs = new Map(), bags = new Map(), sounding = new Map(), pools = new Map(), strikes = new Map(), held = new Map(), log = [], gaps = new Set();
  const active = { guns: 0, naval: 0, blasts: 0, arms: 0 }; // one-shot events sounding, per layer
  const dir = director(() => mixLevels);
  const members = playable(lib, era, b, briefing);
  // A battle with scripted sounds (ADR-0038) takes them as its base layer: the chance events of guns, ships and small
  // arms stay silent in it. The held layers, aircraft and mines still follow the map.
  const byScript = scripted(lib, era, b).length > 0;
  const gunPoolOf = (u, kit) => { if (!pools.has(u.id)) pools.set(u.id, gunPool(lib, era, u, kit)); return pools.get(u.id); };
  // Every sound playing counts against the budget: each one-shot event, each held layer while it sounds, each air strike.
  const streams = () => active.guns + active.naval + active.blasts + active.arms + strikes.size + [...held.values()].filter(H => H.v && H.quiet == null).length;

  async function load() {
    await Promise.all(members.map(async ({ dir: d, m }) => {
      const r = await fetch(`sounds/${d}/${m.file}`).catch(() => null);
      if (r?.ok) bufs.set(m, await c.decodeAudioData(await r.arrayBuffer()).catch(() => null));
    }));
  }
  // The next take of a pool from its shuffle-bag. A take already sounding is passed over, unless `own` holds it: a
  // stream may follow itself (a held layer or an aircraft with one take), but two streams never play one take at once.
  function pick(pool, key, own = null) {
    const ready = pool.filter(m => bufs.get(m));
    if (!ready.length) return null;
    const bag = bags.get(key) ?? bags.set(key, shuffleBag()).get(key);
    return bag(ready, m => (sounding.get(m) ?? 0) > 0 && !own?.has(m));
  }
  // A voice: source, gain, the end fade, the distance filter and the pan, into its layer's bus, with a send to the
  // reverb. `t` carries only the fade at the end of the take (tailFade) or a stop, so it never meets the curves on `g`.
  function voice(layer, m, s, gain, at = c.currentTime, { rate = 1, offset = 0, vary, tail = true } = {}) {
    const src = c.createBufferSource(), g = c.createGain(), t = c.createGain(), lp = c.createBiquadFilter(), p = c.createStereoPanner(), w = c.createGain();
    src.buffer = bufs.get(m); src.playbackRate.value = rate; g.gain.value = gain;
    lp.type = 'lowpass'; lp.frequency.value = s.cutoff; lp.Q.value = 0.5; p.pan.value = s.pan * 0.8; w.gain.value = s.wet;
    const length = Math.max(0, src.buffer.duration - offset) / rate;
    const heard = Math.min(length, s.limit ?? Infinity), f = tail ? tailFade(heard) : 0;
    if (f > 0.02) t.gain.setValueCurveAtTime(FALL, at + heard - f, f);
    src.connect(g); g.connect(t); t.connect(lp); lp.connect(p); p.connect(bus[layer].dry); p.connect(w); w.connect(bus[layer].wet);
    src.start(at, offset);
    if (heard < length) src.stop(at + heard);
    sounding.set(m, (sounding.get(m) ?? 0) + 1);
    src.addEventListener('ended', () => sounding.set(m, sounding.get(m) - 1));
    if (navigator.webdriver || mixer) log.push({ layer, cue: m.cue, take: m.file, pan: +p.pan.value.toFixed(3), cutoff: Math.round(s.cutoff), gain: +gain.toFixed(3), rate: +rate.toFixed(4), ...(vary && { vary: +(20 * Math.log10(vary)).toFixed(2) }), tail: +f.toFixed(3), at: c.currentTime, streams: streams() });
    if (log.length > 400) log.splice(0, 200);
    return { m, src, g, t, lp, p, w };
  }
  function oneShot(layer, v) { active[layer]++; v.src.addEventListener('ended', () => { active[layer]--; }); }

  // A layer of one-shot events (guns, ships, small arms). However many units fire, the layer makes one event at a time
  // when the director allows it, heard from one of the loudest of them (representative), at a rate that does not grow
  // with their number (eventRate).
  function hearLayer(layer, list, dt, { poolFor, gapLabel, rate, gainFloor, pitch }) {
    const heard = list.filter(s => (poolFor(s).length ? true : (gaps.add(gapLabel(s)), false)));
    if (!heard.length) return;
    const now = c.currentTime;
    if (!dir.may(layer, now, streams()) || Math.random() >= eventRate(rate, heard) * dt) return;
    const s = representative(heard), pool = poolFor(s), m = pick(pool, `${layer}|${pool.map(x => x.file).join('+')}`);
    if (!m) return;
    const v = voice(layer, m, s, s.gain * dB(rnd(-2, 2)) * (gainFloor + (1 - gainFloor) * Math.min(1, s.w)), now, { rate: 1 + rnd(-pitch, pitch) });
    oneShot(layer, v);
    dir.fired(layer, now);
  }

  // Big explosions: mine detonations as the clock crosses them (staggered if several fire together), and bombs under
  // active strikes, one at a time through the director.
  function hearBlasts(bombs, mines, dt) {
    const pool = blastPool(lib);
    if (!pool.length) { if (bombs.length || mines.length) gaps.add('blast common'); return; }
    const now = c.currentTime;
    for (let i = 0; i < Math.min(MAX_MINES, mines.length); i++) {
      const m = pick(pool, 'blast');
      if (!m) break;
      const s = mines[i];
      oneShot('blasts', voice('blasts', m, s, s.gain * dB(rnd(-1, 1)), now + i * 0.15, { rate: 1 + rnd(-0.04, 0.04) }));
    }
    if (!bombs.length || !dir.may('blasts', now, streams()) || Math.random() >= mixLevels.rateBlasts * dt) return;
    const s = representative(bombs.map(x => ({ ...x, w: 1 }))), m = pick(pool, 'blast');
    if (!m) return;
    oneShot('blasts', voice('blasts', m, s, s.gain * 0.72 * dB(rnd(-2, 1)), now, { rate: 1 + rnd(-0.05, 0.05) }));
    dir.fired('blasts', now);
  }

  // A drone take is the flight going by in turn: one sweep per crossing of the drawn flight, from one pass before it to
  // one pass after. Its pitch falls through the crossing (Doppler), its level swells to it, and it pans along the
  // strike's heading. Sweeps overlap by half, so the engines never stop. Each reads a fresh span of the take, never
  // `loop = true`: AAC pads its ends, which would click.
  function sweep(S, a, m, tk, lvl) {
    const now = c.currentTime, T0 = Math.max(now, tk - PASS), T1 = tk + PASS, N = 49;
    const closest = Math.max(150, Math.min(600, a.r)), h = ((a.f.h ?? 0) * Math.PI) / 180, R = Math.max(280, (a.f.spread ?? 150) * 8 * a.z);
    const rate = new Float32Array(N), gain = new Float32Array(N), pan = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      const t = T0 + (i / (N - 1)) * (T1 - T0), d = doppler(SPEED * (t - tk), closest);
      rate[i] = d.rate; gain[i] = lvl * d.near * Math.sin((Math.PI * (t - tk + PASS)) / (2 * PASS));
      pan[i] = Math.max(-0.9, Math.min(0.9, (a.sx + Math.sin(h) * (2 * (t - tk) / PASS) * R - a.W2) / a.W2));
    }
    const dur = bufs.get(m).duration, need = (T1 - T0) * Math.max(...rate) + 0.5;
    const v = voice('air', m, a, 0, T0, { rate: rate[0], offset: Math.random() * Math.max(0, dur - need), tail: false });
    v.src.playbackRate.setValueCurveAtTime(rate, T0, T1 - T0);
    v.g.gain.setValueCurveAtTime(gain, T0, T1 - T0);
    v.p.pan.setValueCurveAtTime(pan, T0, T1 - T0);
    v.src.stop(T1 + 0.05);
    S.sweeps.push({ v, at: T0, end: T1 });
  }

  // Aircraft. A flyby take is timed so its loudest moment comes as the drawn flight crosses the target, and pans with
  // the flight along the strike's heading. A drone take sweeps by under the passes (see sweep).
  function hearAir(list, clock) {
    const now = c.currentTime, live = new Set();
    for (const a of list) {
      const pool = airPool(lib, era, a.aircraft);
      if (!pool.length) { gaps.add(`air ${a.aircraft ?? `"${a.f.name}"`}`); continue; }
      live.add(a.f);
      let S = strikes.get(a.f);
      if (!S) strikes.set(a.f, (S = { passes: pool.filter(m => m.kind === 'pass'), drones: pool.filter(m => m.kind !== 'pass'), crossing: -1, scheduled: [], swept: null, sweeps: [] }));
      const phase = clock / PASS + 0.03, n = Math.floor(phase - 0.5) + 1, tc = now + (n + 0.5 - phase) * PASS;
      if (S.passes.length) {
        if (n !== S.crossing) {
          const m = pick(S.passes, `air|${a.aircraft}`, new Set(S.scheduled.map(x => x.v.m)));
          if (m) {
            S.crossing = n;
            const peak = m.peak ?? bufs.get(m).duration / 2, at = Math.max(now, tc - peak), offset = Math.max(0, peak - (tc - now));
            const h = ((a.f.h ?? 0) * Math.PI) / 180, R = Math.max(280, (a.f.spread ?? 150) * 8 * a.z), px = s => (a.sx + Math.sin(h) * (2 * (s - tc) / PASS) * R - a.W2) / a.W2;
            const v = voice('air', m, a, a.gain, at, { offset });
            const end = at + bufs.get(m).duration - offset, pts = Float32Array.from({ length: 9 }, (_, i) => Math.max(-0.9, Math.min(0.9, px(at + (i / 8) * (end - at)))));
            v.p.pan.setValueCurveAtTime(pts, at, Math.max(0.1, end - at));
            S.scheduled.push({ v, at, end });
          }
        }
        S.scheduled = S.scheduled.filter(x => x.end > now);
      }
      if (S.drones.length) {
        // The sweep for this crossing, and the next one ahead, so the overlap is in place before it is needed.
        for (let k = S.swept === null ? n : S.swept + 1; k <= n + 1; k++) {
          const m = pick(S.drones, `drone|${a.aircraft}`, new Set(S.sweeps.map(x => x.v.m)));
          if (!m) break;
          sweep(S, a, m, tc + (k - n) * PASS, a.gain * (S.passes.length ? dB(-6) : 1));
          S.swept = k;
        }
        S.sweeps = S.sweeps.filter(x => x.end > now);
        for (const x of S.sweeps) { x.v.lp.frequency.setTargetAtTime(a.cutoff, now, 0.5); x.v.w.gain.setTargetAtTime(a.wet, now, 0.5); }
      }
    }
    for (const [f, S] of strikes) if (!live.has(f)) endStrike(f, S);
  }
  // The strike is over: a pass already sounding rings out; one not yet begun is called off; the drone sweeps fade.
  // A sweep that starts on this very tick is called off too: the audio clock can stand still for a frame, and Chrome
  // keeps a curve that starts at the cancel time, so a fade set there would throw.
  function endStrike(f, S, hard = false) {
    const now = c.currentTime;
    for (const x of S.scheduled) if (x.at > now + 0.02 || hard) { x.v.g.gain.setTargetAtTime(0, now, 0.15); x.v.src.stop(now + 0.6); }
    for (const x of S.sweeps) {
      if (x.at >= now) { x.v.src.stop(now); continue; }
      const g = x.v.g.gain;
      if (!g.cancelAndHoldAtTime) { x.v.t.gain.setTargetAtTime(0, now, 0.05); x.v.src.stop(now + 0.3); continue; } // no way to break into a running curve: fade on `t`
      g.cancelAndHoldAtTime(now); g.setTargetAtTime(0, now, hard ? 0.15 : 0.6); x.v.src.stop(now + 3);
    }
    strikes.delete(f);
  }
  // A held layer: one take after another from the pool, each fading into the next over XF seconds, at a level that
  // follows the action each frame. When the action stops it fades out over about 3 s; a held take never loops.
  function hold(layer, key, pool, level, s, seen) {
    const now = c.currentTime;
    seen.add(key);
    let H = held.get(key);
    if (!(level > 0.001)) {
      if (!H?.v) return;
      if (H.quiet == null) { H.quiet = now; H.v.g.gain.setTargetAtTime(0, now, 1); }
      if (now - H.quiet > 6) { H.v.src.stop(); held.delete(key); }
      return;
    }
    if (!H) held.set(key, (H = { v: null, end: 0, quiet: null }));
    H.quiet = null;
    if (!H.v || now > H.end - XF) {
      const m = pick(pool, key, new Set(H.v ? [H.v.m] : []));
      if (!m) return;
      const dur = bufs.get(m).duration, offset = H.v ? 0 : Math.random() * Math.max(0, dur - 5 * XF);
      if (H.v) { H.v.g.gain.setTargetAtTime(0, now, XF / 4); H.v.src.stop(now + XF + 0.2); }
      H.v = voice(layer, m, s, 0, now, { rate: 1 + rnd(-0.03, 0.03), offset, tail: false });
      H.v.g.gain.setTargetAtTime(level, now, XF / 4);
      H.end = now + dur - offset;
      return;
    }
    H.v.g.gain.setTargetAtTime(level, now, 0.6);
    H.v.lp.frequency.setTargetAtTime(s.cutoff, now, 0.5);
    H.v.p.pan.setTargetAtTime(s.pan * 0.8, now, 0.5);
  }
  // Sources heard as one: their weighted pan, gain, filter and reverb, and their total weight.
  function blend(list) {
    const g = { w: 0, pan: 0, gain: 0, cutoff: 0, wet: 0 };
    for (const s of list) { g.w += s.w; g.pan += s.w * s.pan; g.gain += s.w * s.gain; g.cutoff += s.w * s.cutoff; g.wet += s.w * s.wet; }
    return { w: g.w, pan: g.pan / g.w, gain: g.gain / g.w, cutoff: g.cutoff / g.w, wet: g.wet / g.w };
  }
  // Cavalry charging, a side at a time; each drop's transports or tugs; and the far rumble while fighting is on screen.
  function hearHeld(heard) {
    const seen = new Set(), sides = new Map();
    for (const s of heard.hooves) sides.set(s.side, [...(sides.get(s.side) ?? []), s]);
    const hooves = hoovesPool(lib);
    for (const [side, list] of sides) {
      if (!hooves.length) { gaps.add('hooves common'); break; }
      const g = blend(list);
      hold('hooves', `hooves|${side}`, hooves, g.gain * (0.5 + 0.5 * Math.min(1, g.w)), g, seen);
    }
    // Every drop of one side in the air at once is one stream of transports: one held take, not one per drop.
    const kits = new Map();
    for (const s of heard.transports) kits.set(s.kit, [...(kits.get(s.kit) ?? []), s]);
    for (const [kit, list] of kits) {
      const pool = transportPool(lib, era, kit);
      if (!pool.length) { gaps.add(`transport ${kit ?? era}`); continue; }
      const g = blend(list);
      hold('transport', `transport|${kit ?? era}`, pool, g.gain * Math.min(1, g.w), g, seen);
    }
    const rumble = rumblePool(lib, era);
    if (rumble.length) hold('rumble', 'rumble', rumble, 0.6 * Math.min(1, heard.fight / RUMBLE_FIGHT), { pan: 0, cutoff: 700, wet: 0.2 }, seen);
    for (const key of held.keys()) if (!seen.has(key)) hold(null, key, [], 0, null, seen);
  }
  function stopHeld() {
    const now = c.currentTime;
    for (const H of held.values()) if (H.v) { H.v.g.gain.setTargetAtTime(0, now, 0.05); H.v.src.stop(now + 0.3); }
    held.clear();
  }
  const apply = () => { if (c) master.gain.setTargetAtTime(level.on ? level.volume ** 2 : 0, c.currentTime, 0.05); };
  const fade = () => { if (c) for (const k in bus) bus[k].dry.gain.setTargetAtTime(dB(mixLevels[k]), c.currentTime, 0.05), bus[k].wet.gain.setTargetAtTime(dB(mixLevels[k]), c.currentTime, 0.05); };
  let mixer = null;

  return {
    // The first Play: browsers allow sound only after a gesture, so the context starts here and the takes load now.
    start() {
      if (!c) {
        c = new AudioContext();
        master = c.createGain(); duck = c.createGain(); battle = c.createGain(); verb = c.createConvolver();
        verb.buffer = impulse(c); master.gain.value = 0; battle.gain.value = 0;
        // The scripted sounds are cued by the narrator's own words, so they go round the duck: `told` joins the master direct.
        told = c.createGain(); told.gain.value = 0;
        for (const k in LAYERS) { bus[k] = { dry: c.createGain(), wet: c.createGain() }; bus[k].dry.connect(k === 'script' ? told : battle); bus[k].wet.connect(verb); }
        verb.connect(battle); battle.connect(duck); duck.connect(master); told.connect(master); master.connect(c.destination);
        apply(); fade();
        loaded = load();
      }
      c.resume?.();
      return loaded;
    },
    resume() { c?.resume?.(); },
    close() { c?.close?.(); c = null; },
    set(on, volume) { level = { on, volume }; apply(); },
    // While narration speaks the battle drops 12 dB. The quieter briefing drops 6 dB and returns more slowly.
    duck(on) { if (c) duck.gain.setTargetAtTime(on ? (briefing ? 0.5 : 0.25) : 1, c.currentTime, on ? 0.05 : briefing ? 0.8 : 0.2); },
    // One-off events from the map (`fieldglass:cue`, ADR-0025): naval gunfire salvos landing at (x, y). They are the
    // ships' chance events, so a battle with scripted sounds keeps them silent too (ADR-0038).
    cue(detail, view) {
      if (!c || c.state !== 'running' || !liveMode || byScript || detail?.kind !== 'salvo') return;
      const pool = salvoPool(lib, era);
      if (!pool.length) { gaps.add(`salvo ${era}`); return; }
      const now = c.currentTime;
      if (!dir.may('naval', now, streams())) return;
      const m = pick(pool, 'salvo');
      if (!m) return;
      const P = placeIn(view), at = P.at(detail.x, detail.y), e = ear(at.h, P.span, false, mixLevels.height);
      const shells = Math.min(1, (detail.shells ?? 4) / 6), gain = e.gain * (at.on ? 1 : 0.5) * dB(rnd(-2, 1)) * (0.65 + 0.35 * shells);
      const v = voice('naval', m, { pan: at.pan, cutoff: e.cutoff, wet: e.wet }, gain, now, { rate: 1 + rnd(-0.06, 0.06) });
      oneShot('naval', v);
      dir.fired('naval', now);
    },
    // A scripted sound (ADR-0038): the take the cue names, once, heard from `at` ({ x, y } on the map) or from the middle
    // of the view. It is a moment of the story, so it skips the director's gap and budget, as a mine does. Each play
    // varies its rate and gain a little; a held one, its gain only (vary, ADR-0043).
    script(cue, at, view) {
      if (!c || c.state !== 'running' || !liveMode) return;
      const m = takeOf(lib, era, cue.take);
      if (!m || !bufs.get(m)) { gaps.add(`script ${cue.take}`); return; }
      const P = placeIn(view), p = at ? P.at(at.x, at.y) : { pan: 0, h: 0, on: true }, e = ear(p.h, P.span, false, mixLevels.height);
      const x = vary(Math.random, cue.hold > 0), now = c.currentTime;
      const s = briefing ? briefingCue(at?.x ?? 0, b.extent, m) : { ...e, pan: p.pan, gain: e.gain * (p.on ? 1 : 0.5) };
      const g = s.gain * x.gain;
      if (!(cue.hold > 0)) {
        const v = voice('script', m, s, g, now, { rate: x.rate, vary: x.gain });
        if (briefing) {
          v.once = true; holding.add(v);
          v.src.addEventListener('ended', () => holding.delete(v));
        }
        return;
      }
      // A held sound (ADR-0040): the take goes round, each repeat fading into the next, until `hold` seconds are up.
      const N = 24, up = Float32Array.from({ length: N }, (_, i) => g * Math.sin((i / (N - 1)) * Math.PI / 2)), down = up.slice().reverse();
      for (const v of loopPlan(bufs.get(m).duration, m, cue.hold)) {
        const o = voice('script', m, s, v.rise ? 0 : g, now + v.at, { offset: v.offset, vary: x.gain, tail: false });
        if (v.rise) o.g.gain.setValueCurveAtTime(up, now + v.at, v.rise);
        if (v.fall) { o.g.gain.setValueAtTime(g, now + v.fall[0]); o.g.gain.setValueCurveAtTime(down, now + v.fall[0], v.fall[1] - v.fall[0]); o.src.stop(now + v.fall[1] + 0.05); }
        holding.add(o); o.src.addEventListener('ended', () => holding.delete(o));
      }
    },
    // Each frame. `mode` is 'play', or 'still' (the opening shot, paused or scrubbing: silent). `view.clock` is the
    // real seconds of play that fly the drawn aircraft (app.js airClock).
    frame(mode, t, units, view, dt) {
      if (!c || c.state !== 'running') return;
      liveMode = mode === 'play';
      battle.gain.setTargetAtTime(liveMode ? 1 : 0, c.currentTime, 0.15); told.gain.setTargetAtTime(liveMode ? 1 : 0, c.currentTime, 0.15);
      if (!liveMode) {
        prevT = null;
        for (const [f, S] of strikes) endStrike(f, S, true);
        stopHeld();
        for (const o of holding) {
          // Avoid scheduling over a crossfade on g or a one-shot's tail on t.
          (o.once ? o.g : o.t).gain.setTargetAtTime(0, c.currentTime, 0.08);
          o.src.stop(c.currentTime + 0.5);
        }
        holding.clear(); return;
      }
      // On the sheet the reader can look away from the fighting without
      // moving the ear. No automatic flyovers or blasts double the script.
      if (briefing) {
        const fight = units.reduce((sum, u) => sum + (u.pose?.state !== 'surrender' ? u.pose?.fire || 0 : 0), 0);
        hearHeld({ fight, hooves: [], transports: [] });
        return void mixer?.show();
      }
      const heard = listen(b, era, t, units, { ...view, height: mixLevels.height, prevT });
      prevT = t;
      // The held layers and aircraft claim their place in the budget first; the events fill what is left.
      hearHeld(heard);
      hearAir(heard.air.map(a => ({ ...a, W2: view.W / 2 })), view.clock ?? 0);
      hearBlasts(heard.bombs, heard.mines, dt);
      const L = mixLevels;
      if (byScript) return void mixer?.show();
      hearLayer('guns', heard.guns, dt, { poolFor: s => gunPoolOf(s.unit, s.kit), gapLabel: s => `gun ${s.kit ?? era} ${s.unit.type}`, rate: L.rateGuns, gainFloor: 0.6, pitch: 0.05 });
      hearLayer('naval', heard.naval, dt, { poolFor: s => navalPool(lib, era, s.kit), gapLabel: s => `naval ${s.kit ?? era} ship`, rate: L.rateNaval, gainFloor: 0.65, pitch: 0.04 });
      if (L.smallArms) hearLayer('arms', heard.arms, dt, { poolFor: s => armsPool(lib, era, s.kit), gapLabel: s => `arms ${s.kit ?? era} ${s.unit ? s.unit.type : 'cave'}`, rate: L.rateArms, gainFloor: 0.55, pitch: 0.04 });
      mixer?.show();
    },
    // ?mixer: a fader per layer, in dB, kept in this browser, and the last takes played, so the mix can be set by ear.
    mixer(host) {
      document.getElementById('fg-mixer')?.remove();
      const el = document.createElement('div');
      el.id = 'fg-mixer';
      el.style.cssText = 'position:fixed;right:12px;top:12px;z-index:99;background:#111d;color:#eee;font:13px/1.4 ui-monospace,monospace;padding:10px 12px;border-radius:6px;min-width:250px';
      const unit = k => (k === 'height' ? '× view' : k.startsWith('gap') ? 's' : k.startsWith('rate') ? '/ s' : k in LAYERS ? 'dB' : ''), row = (k, lo, hi, st) => `<label style="display:flex;gap:8px;align-items:center">${k.padEnd(10)}<input type="range" min="${lo}" max="${hi}" step="${st}" value="${mixLevels[k]}" data-k="${k}" style="flex:1"><output>${mixLevels[k]} ${unit(k)}</output></label>`;
      const tune = k => (k === 'budget' ? row(k, 1, 8, 1) : k === 'smallArms' ? row(k, 0, 1, 1) : k.startsWith('gap') ? row(k, 0, 20, 0.5) : row(k, 0, 1, 0.05));
      el.innerHTML = Object.keys(LAYERS).map(k => row(k, -30, 12, 0.5)).join('') + row('height', 0.1, 1, 0.05) + Object.keys(SPARSE).map(tune).join('') +
        '<button style="margin-top:6px">Reset</button><pre style="margin:6px 0 0;max-height:200px;overflow:hidden;white-space:pre-wrap"></pre>';
      el.addEventListener('input', e => { const k = e.target.dataset.k; mixLevels[k] = +e.target.value; e.target.nextElementSibling.value = `${mixLevels[k]} ${unit(k)}`; try { localStorage.setItem('fieldglass.mix', JSON.stringify(mixLevels)); } catch {} fade(); });
      el.querySelector('button').onclick = () => { mixLevels = { ...LAYERS, height: HEIGHT, ...SPARSE }; try { localStorage.removeItem('fieldglass.mix'); } catch {} el.querySelectorAll('input').forEach(i => { i.value = mixLevels[i.dataset.k]; i.nextElementSibling.value = `${i.value} ${unit(i.dataset.k)}`; }); fade(); };
      const pre = el.querySelector('pre');
      host.append(el);
      mixer = { show: () => { pre.textContent = log.slice(-8).reverse().map(e => `${e.layer.padEnd(7)}${e.take.padEnd(13)}${String(e.cutoff).padStart(5)} Hz`).join('\n') + (gaps.size ? `\nsilent: ${[...gaps].join(', ')}` : ''); } };
    },
    // Journeys only: the master's output as a stream, to record the mix and measure it.
    stream() { const d = c.createMediaStreamDestination(); master.connect(d); return d.stream; },
    // Journeys only (navigator.webdriver): what played, the gains, and what had no take.
    debug: () => ({ log: log.slice(), master: master?.gain.value ?? null, battle: battle?.gain.value ?? null, duck: duck?.gain.value ?? null, state: c?.state ?? 'none', loaded: bufs.size, ...active, streams: c ? streams() : 0, budget: mixLevels.budget, strikes: strikes.size, held: [...held.keys()], holding: holding.size, gaps: [...gaps] }),
  };
}

// The shared and era manifests, small enough to fetch with the battle: Sources lists credits before any sound plays.
export async function library(era) {
  if (!era) return {};
  const get = d => fetch(`sounds/${d}/manifest.json`).then(r => (r.ok ? r.json() : []), () => []);
  const [common, own] = await Promise.all([get('common'), get(era)]);
  return { common, [era]: own };
}
export { LONG };
