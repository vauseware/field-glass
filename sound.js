// Battle sound (docs/specs/battle-sound.md, "The overhead mix"): the battle as an observer above the field hears it.
// The mix is built up a layer at a time, and each layer sounds only while the map shows that action in view. Nothing
// fills the gaps: a quiet stretch is quiet. Eight layers: aircraft, artillery, naval guns, big explosions, small arms,
// cavalry at the gallop, airborne transports and glider tugs, and the far rumble of guns under fighting (ADR-0027).

import { caveAt } from './sim.js';

// The library's era for each war (sounds/<era>/manifest.json).
export const ERAS = { 'American Revolutionary War': 'flintlock', 'War of 1812': 'flintlock', 'Civil War': 'percussion', 'World War I': 'great-war', 'World War II': 'ww2' };
// Each layer is a bus with its own fader, in dB. Set by ear and measured on bounces (?mixer shows the faders).
export const LAYERS = { air: 8, guns: 4, naval: 5, blasts: 6, arms: -2, hooves: 2, transport: 4, rumble: -3 };
const HEIGHT = 0.6; // the listener's height, as a share of the view's width
const LONG = new Set(['air', 'transport']); // an aircraft take may run to 30 s and 500 KB; every other take 10 s and 200 KB
// Older skins still carry ships as artillery units (ADR-0024); match those by name alongside type === 'ship'.
const NAVAL = /^(USS|HMS)\b|gunboat|schooner|sloop|floating batter|^the louisiana|^the transport/i;
const GAP = 1.5, MAX_GUNS = 3; // seconds before a gun pool can fire again; gun voices at once
const NAVAL_GAP = 1.8, SALVO_GAP = 1.4, MAX_NAVAL = 3; // ship guns and naval shell-burst salvos share the naval cap
const BOMB_GAP = 3.5, MAX_BOMBS = 2, MAX_MINES = 3; // bombs under air strikes stay sparse; simultaneous mines stagger
const ARMS_GAP = 2.5, MAX_ARMS = 2; // small arms stay a low distant crackle, never a wall of noise
const XF = 2; // seconds of crossfade from one take to the next in a held layer (hooves, transports, rumble)
const RUMBLE_FIGHT = 1.5; // the weight of fighting on screen at which the far rumble is at its full level
const PASS = 7; // real seconds per pass of a drawn air strike: themes/ww2.js air() flies the flight across the target every 7 s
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
// The far rumble of guns: recordings of distant guns, World Wars only. The audition page's synth rumble never plays.
export function rumblePool(lib, era) {
  if (era !== 'great-war' && era !== 'ww2') return [];
  return (lib[era] ?? []).filter(m => m.cue === 'field' && m.file && !m.parked);
}

// Every take this battle can actually play, with its sounds/<dir> folder. Shared by the loader and by credits(), so
// Sources always matches the library takes the battle loads and plays.
export function playable(lib, era, b) {
  const ww = era === 'great-war' || era === 'ww2', kits = b.sound?.kit ?? {}, seen = new Set(), out = [];
  const add = (dir, list) => { for (const m of list) if (!seen.has(m)) { seen.add(m); out.push({ dir, m }); } };
  for (const u of b.units ?? []) {
    const kit = kits[u.side] ?? null;
    if (isShip(u)) add(era, navalPool(lib, era, kit));
    else if (u.type === 'artillery' || (u.type === 'armor' && ww)) add(era, gunPool(lib, era, u, kit));
    else if (u.type !== 'armor') add(era, armsPool(lib, era, kit));
    if (charges(u)) add('common', hoovesPool(lib));
  }
  for (const f of b.features ?? []) {
    if (f.type === 'airstrike') { add(era, airPool(lib, era, f.aircraft)); add('common', blastPool(lib)); }
    else if (f.type === 'gunfire') add(era, salvoPool(lib, era));
    else if (isMine(f)) add('common', blastPool(lib));
    else if (f.type === 'cave') add(era, armsPool(lib, era, kits[f.side] ?? null));
    else if (f.type === 'drop') add(era, transportPool(lib, era, kits[dropSide(b, f)] ?? null));
  }
  if ((b.units ?? []).length) add(era, rumblePool(lib, era));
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
  if (ww && (b.units ?? []).length) want('rumble', 'far guns', rumblePool(lib, era).length);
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

// Every CC BY or CC BY-SA take the battle can play, for the Sources dialog.
export function credits(lib, era, b) {
  return playable(lib, era, b).map(x => x.m).filter(m => /^CC-BY/.test(m.licence));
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
let mixLevels = { ...LAYERS, height: HEIGHT };
try { Object.assign(mixLevels, JSON.parse(localStorage.getItem('fieldglass.mix') ?? '{}')); } catch {}

// One battle's sound. `lib` is { common: [...], <era>: [...] }; the takes load on start(), which a Play click calls.
export function soundFor(b, era, lib) {
  let c = null, master, duck, battle, verb, loaded = null, level = { on: true, volume: 0.6 }, prevT = null, liveMode = false;
  const bus = {}, bufs = new Map(), lastTake = new Map(), nextAt = new Map(), pools = new Map(), strikes = new Map(), held = new Map(), log = [], gaps = new Set();
  const active = { guns: 0, naval: 0, blasts: 0, arms: 0 };
  const members = playable(lib, era, b);
  const gunPoolOf = (u, kit) => { if (!pools.has(u.id)) pools.set(u.id, gunPool(lib, era, u, kit)); return pools.get(u.id); };

  async function load() {
    await Promise.all(members.map(async ({ dir, m }) => {
      const r = await fetch(`sounds/${dir}/${m.file}`).catch(() => null);
      if (r?.ok) bufs.set(m, await c.decodeAudioData(await r.arrayBuffer()).catch(() => null));
    }));
  }
  function pick(pool, key, skip = null) { // a member of the pool, never the one it played last
    const ready = pool.filter(m => bufs.get(m) && (!skip || !skip.has(m)));
    if (!ready.length) return skip ? pick(pool, key) : null;
    const prev = lastTake.get(key), choice = ready.length > 1 ? ready.filter(m => m !== prev) : ready, m = choice[Math.floor(Math.random() * choice.length)];
    lastTake.set(key, m);
    return m;
  }
  // A voice: source, gain, the distance filter and the pan, into its layer's bus, with a send to the reverb.
  function voice(layer, m, s, gain, at = c.currentTime, { rate = 1, offset = 0 } = {}) {
    const src = c.createBufferSource(), g = c.createGain(), lp = c.createBiquadFilter(), p = c.createStereoPanner(), w = c.createGain();
    src.buffer = bufs.get(m); src.playbackRate.value = rate; g.gain.value = gain;
    lp.type = 'lowpass'; lp.frequency.value = s.cutoff; lp.Q.value = 0.5; p.pan.value = s.pan * 0.8; w.gain.value = s.wet;
    src.connect(g); g.connect(lp); lp.connect(p); p.connect(bus[layer].dry); p.connect(w); w.connect(bus[layer].wet);
    src.start(at, offset);
    if (navigator.webdriver || mixer) log.push({ layer, cue: m.cue, take: m.file, pan: +p.pan.value.toFixed(3), cutoff: Math.round(s.cutoff), gain: +gain.toFixed(3), rate: +rate.toFixed(4), at: c.currentTime });
    if (log.length > 400) log.splice(0, 200);
    return { src, g, lp, p, w };
  }

  // Group firing units by side + take pool, so opposing armies keep their stereo places and each group plays at its own pace.
  function hearGroups(layer, list, dt, { poolFor, gapLabel, gap, cap, rate0, rateW, rateMax, gainFloor, pitch }) {
    const groups = new Map();
    for (const s of list) {
      const pool = poolFor(s);
      if (!pool.length) { gaps.add(gapLabel(s)); continue; }
      const key = `${layer}|${s.side ?? ''}|${pool.map(m => m.file).join('+')}`;
      const g = groups.get(key) ?? { pool, w: 0, pan: 0, gain: 0, cutoff: 0, wet: 0 };
      g.w += s.w; g.pan += s.w * s.pan; g.gain += s.w * s.gain; g.cutoff += s.w * s.cutoff; g.wet += s.w * s.wet;
      groups.set(key, g);
    }
    const now = c.currentTime;
    for (const [key, g] of groups) {
      if (active[layer] >= cap || now < (nextAt.get(key) ?? 0)) continue;
      if (Math.random() >= Math.min(rateMax, rate0 + rateW * g.w) * dt) continue;
      const m = pick(g.pool, key);
      if (!m) continue;
      const s = { pan: g.pan / g.w, cutoff: g.cutoff / g.w, wet: g.wet / g.w };
      const v = voice(layer, m, s, (g.gain / g.w) * dB(rnd(-2, 2)) * (gainFloor + (1 - gainFloor) * Math.min(1, g.w)), now, { rate: 1 + rnd(-pitch, pitch) });
      active[layer]++; v.src.onended = () => { active[layer]--; };
      nextAt.set(key, now + gap);
    }
  }

  // Big explosions: mine detonations as the clock crosses them (staggered if several fire together), and bombs under active strikes.
  function hearBlasts(bombs, mines, dt) {
    const pool = blastPool(lib);
    if (!pool.length) { if (bombs.length || mines.length) gaps.add('blast common'); return; }
    const now = c.currentTime;
    if (mines.length) {
      const used = new Set();
      for (let i = 0; i < Math.min(MAX_MINES, mines.length); i++) {
        const m = pick(pool, 'mine', used);
        if (!m) break;
        used.add(m);
        const s = mines[i], v = voice('blasts', m, s, s.gain * dB(rnd(-1, 1)), now + i * 0.15, { rate: 1 + rnd(-0.04, 0.04) });
        active.blasts++; v.src.onended = () => { active.blasts--; };
      }
    }
    for (const s of bombs) {
      if (active.blasts >= MAX_BOMBS || now < (nextAt.get(s.f) ?? 0)) continue;
      if (Math.random() >= 0.35 * dt) continue;
      const m = pick(pool, 'bomb');
      if (!m) continue;
      const v = voice('blasts', m, s, s.gain * 0.72 * dB(rnd(-2, 1)), now, { rate: 1 + rnd(-0.05, 0.05) });
      active.blasts++; v.src.onended = () => { active.blasts--; };
      nextAt.set(s.f, now + BOMB_GAP);
    }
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
    const v = voice('air', m, a, 0, T0, { rate: rate[0], offset: Math.random() * Math.max(0, dur - need) });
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
          const m = pick(S.passes, `air|${a.aircraft}`);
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
          const m = pick(S.drones, `drone|${a.aircraft}`);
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
  function endStrike(f, S, hard = false) {
    const now = c.currentTime;
    for (const x of S.scheduled) if (x.at > now + 0.02 || hard) { x.v.g.gain.setTargetAtTime(0, now, 0.15); x.v.src.stop(now + 0.6); }
    for (const x of S.sweeps) {
      if (x.at > now + 0.02) { x.v.src.stop(now); continue; }
      const g = x.v.g.gain;
      if (!g.cancelAndHoldAtTime) { x.v.src.stop(now + 0.05); continue; } // no way to break into a running curve: cut it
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
      const m = pick(pool, key);
      if (!m) return;
      const dur = bufs.get(m).duration, offset = H.v ? 0 : Math.random() * Math.max(0, dur - 5 * XF);
      if (H.v) { H.v.g.gain.setTargetAtTime(0, now, XF / 4); H.v.src.stop(now + XF + 0.2); }
      H.v = voice(layer, m, s, 0, now, { rate: 1 + rnd(-0.03, 0.03), offset });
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
        for (const k in LAYERS) { bus[k] = { dry: c.createGain(), wet: c.createGain() }; bus[k].dry.connect(battle); bus[k].wet.connect(verb); }
        verb.connect(battle); battle.connect(duck); duck.connect(master); master.connect(c.destination);
        apply(); fade();
        loaded = load();
      }
      c.resume?.();
      return loaded;
    },
    resume() { c?.resume?.(); },
    close() { c?.close?.(); c = null; },
    set(on, volume) { level = { on, volume }; apply(); },
    // While narration speaks, the whole battle drops about 12 dB over 150 ms and comes back over 600 ms.
    duck(on) { if (c) duck.gain.setTargetAtTime(on ? 0.25 : 1, c.currentTime, on ? 0.05 : 0.2); },
    // One-off events from the map (`fieldglass:cue`, ADR-0025): naval gunfire salvos landing at (x, y).
    cue(detail, view) {
      if (!c || c.state !== 'running' || !liveMode || detail?.kind !== 'salvo') return;
      const pool = salvoPool(lib, era);
      if (!pool.length) { gaps.add(`salvo ${era}`); return; }
      const now = c.currentTime;
      if (active.naval >= MAX_NAVAL || now < (nextAt.get('salvo') ?? 0)) return;
      const m = pick(pool, 'salvo');
      if (!m) return;
      const P = placeIn(view), at = P.at(detail.x, detail.y), e = ear(at.h, P.span, false, mixLevels.height);
      const shells = Math.min(1, (detail.shells ?? 4) / 6), gain = e.gain * (at.on ? 1 : 0.5) * dB(rnd(-2, 1)) * (0.65 + 0.35 * shells);
      const v = voice('naval', m, { pan: at.pan, cutoff: e.cutoff, wet: e.wet }, gain, now, { rate: 1 + rnd(-0.06, 0.06) });
      active.naval++; v.src.onended = () => { active.naval--; };
      nextAt.set('salvo', now + SALVO_GAP);
    },
    // Each frame. `mode` is 'play', or 'still' (the opening shot, paused or scrubbing: silent). `view.clock` is the
    // real seconds of play that fly the drawn aircraft (app.js airClock).
    frame(mode, t, units, view, dt) {
      if (!c || c.state !== 'running') return;
      liveMode = mode === 'play';
      battle.gain.setTargetAtTime(liveMode ? 1 : 0, c.currentTime, 0.15);
      if (!liveMode) { prevT = null; for (const [f, S] of strikes) endStrike(f, S, true); stopHeld(); return; }
      const heard = listen(b, era, t, units, { ...view, height: mixLevels.height, prevT });
      prevT = t;
      hearGroups('guns', heard.guns, dt, { poolFor: s => gunPoolOf(s.unit, s.kit), gapLabel: s => `gun ${s.kit ?? era} ${s.unit.type}`, gap: GAP, cap: MAX_GUNS, rate0: 0.15, rateW: 0.35, rateMax: 0.8, gainFloor: 0.6, pitch: 0.05 });
      hearGroups('naval', heard.naval, dt, { poolFor: s => navalPool(lib, era, s.kit), gapLabel: s => `naval ${s.kit ?? era} ship`, gap: NAVAL_GAP, cap: MAX_NAVAL, rate0: 0.14, rateW: 0.3, rateMax: 0.7, gainFloor: 0.65, pitch: 0.04 });
      hearGroups('arms', heard.arms, dt, { poolFor: s => armsPool(lib, era, s.kit), gapLabel: s => `arms ${s.kit ?? era} ${s.unit ? s.unit.type : 'cave'}`, gap: ARMS_GAP, cap: MAX_ARMS, rate0: 0.12, rateW: 0.3, rateMax: 0.7, gainFloor: 0.55, pitch: 0.04 });
      hearBlasts(heard.bombs, heard.mines, dt);
      hearAir(heard.air.map(a => ({ ...a, W2: view.W / 2 })), view.clock ?? 0);
      hearHeld(heard);
      mixer?.show();
    },
    // ?mixer: a fader per layer, in dB, kept in this browser, and the last takes played, so the mix can be set by ear.
    mixer(host) {
      document.getElementById('fg-mixer')?.remove();
      const el = document.createElement('div');
      el.id = 'fg-mixer';
      el.style.cssText = 'position:fixed;right:12px;top:12px;z-index:99;background:#111d;color:#eee;font:13px/1.4 ui-monospace,monospace;padding:10px 12px;border-radius:6px;min-width:250px';
      const unit = k => (k === 'height' ? '× view' : 'dB'), row = (k, lo, hi, st) => `<label style="display:flex;gap:8px;align-items:center">${k.padEnd(7)}<input type="range" min="${lo}" max="${hi}" step="${st}" value="${mixLevels[k]}" data-k="${k}" style="flex:1"><output>${mixLevels[k]} ${unit(k)}</output></label>`;
      el.innerHTML = Object.keys(LAYERS).map(k => row(k, -30, 12, 0.5)).join('') + row('height', 0.1, 1, 0.05) +
        '<button style="margin-top:6px">Reset</button><pre style="margin:6px 0 0;max-height:200px;overflow:hidden;white-space:pre-wrap"></pre>';
      el.addEventListener('input', e => { const k = e.target.dataset.k; mixLevels[k] = +e.target.value; e.target.nextElementSibling.value = `${mixLevels[k]} ${unit(k)}`; try { localStorage.setItem('fieldglass.mix', JSON.stringify(mixLevels)); } catch {} fade(); });
      el.querySelector('button').onclick = () => { mixLevels = { ...LAYERS, height: HEIGHT }; try { localStorage.removeItem('fieldglass.mix'); } catch {} el.querySelectorAll('input').forEach(i => { i.value = mixLevels[i.dataset.k]; i.nextElementSibling.value = `${i.value} ${unit(i.dataset.k)}`; }); fade(); };
      const pre = el.querySelector('pre');
      host.append(el);
      mixer = { show: () => { pre.textContent = log.slice(-8).reverse().map(e => `${e.layer.padEnd(7)}${e.take.padEnd(13)}${String(e.cutoff).padStart(5)} Hz`).join('\n') + (gaps.size ? `\nsilent: ${[...gaps].join(', ')}` : ''); } };
    },
    // Journeys only: the master's output as a stream, to record the mix and measure it.
    stream() { const d = c.createMediaStreamDestination(); master.connect(d); return d.stream; },
    // Journeys only (navigator.webdriver): what played, the gains, and what had no take.
    debug: () => ({ log: log.slice(), master: master?.gain.value ?? null, battle: battle?.gain.value ?? null, duck: duck?.gain.value ?? null, state: c?.state ?? 'none', loaded: bufs.size, ...active, strikes: strikes.size, held: [...held.keys()], gaps: [...gaps] }),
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
