// Battle sound (docs/specs/battle-sound.md, "The overhead mix"): the battle as an observer above the field hears it.
// The mix is built up a layer at a time, and each layer sounds only while the map shows that action in view. Nothing
// fills the gaps: a quiet stretch is quiet. Layers so far: aircraft and artillery. Small arms, naval guns and the
// biggest explosions come next, once these two are set by ear.

// The library's era for each war (sounds/<era>/manifest.json).
export const ERAS = { 'American Revolutionary War': 'flintlock', 'War of 1812': 'flintlock', 'Civil War': 'percussion', 'World War I': 'great-war', 'World War II': 'ww2' };
// Each layer is a bus with its own fader, in dB. First guesses, to be set by ear (?mixer shows the faders).
export const LAYERS = { air: 8, guns: 4 };
const HEIGHT = 0.6; // the listener's height, as a share of the view's width
const LONG = new Set(['air', 'transport']); // an aircraft take may run to 30 s and 500 KB; every other take 10 s and 200 KB
// Ships are artillery units in the data. Until the naval layer gives them their own takes, they are not heard as field guns.
const NAVAL = /^(USS|HMS)\b|gunboat|schooner|sloop|floating batter|^the louisiana|^the transport/i;
const GAP = 1.5, MAX_GUNS = 3; // seconds before a pool can fire again; gun voices at once
const PASS = 7; // real seconds per pass of a drawn air strike: themes/ww2.js air() flies the flight across the target every 7 s
// The Doppler shift of a drone take: each aircraft of the flight passes at SPEED m/s, CLOSEST m from the listener at
// the most, so its pitch falls as it goes by. Pass takes were recorded going by and keep their own shift.
const SOUND = 343, SPEED = 110;
export function doppler(x, closest) { // x: the aircraft's distance along its track past the crossing, in metres
  const r = Math.hypot(x, closest);
  return { rate: SOUND / (SOUND + (SPEED * x) / r), near: closest / r };
}

// ---------- the ear: pure, so tools/check.mjs can test it ----------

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

// What the battle sounds like this frame. `units` carry their pose (sim.js unitAt); `view` maps world to screen
// ({ sx, sy, W, H, height }). Returns the guns firing, one entry per unit, and the air strikes over the field.
export function listen(b, era, t, units, view) {
  const ww = era === 'great-war' || era === 'ww2', kits = b.sound?.kit ?? {};
  const z = view.sx(1) - view.sx(0), span = view.W / z, cx = view.W / 2, cy = view.H / 2;
  const place = (wx, wy) => {
    const sx = view.sx(wx), sy = view.sy(wy), on = sx >= 0 && sx <= view.W && sy >= 0 && sy <= view.H;
    return { pan: Math.max(-1, Math.min(1, (sx - cx) / cx)), h: Math.hypot(sx - cx, sy - cy) / z, on };
  };
  const guns = [], air = [];
  for (const u of units) {
    const p = u.pose;
    if (!p || p.state === 'surrender' || !(p.fire > 0)) continue;
    if (!(u.type === 'artillery' || (u.type === 'armor' && ww)) || NAVAL.test(u.name ?? '')) continue;
    const at = place(p.x, p.y);
    guns.push({ unit: u, kit: kits[u.side] ?? null, w: p.fire * Math.min(1, Math.max(0.3, p.strength / 20)) * (at.on ? 1 : 0.5), pan: at.pan, ...ear(at.h, span, false, view.height) });
  }
  for (const f of b.features ?? []) {
    if (f.type !== 'airstrike' || !(t >= f.from && t < f.until)) continue;
    const at = place(f.at[0], f.at[1]);
    air.push({ f, aircraft: f.aircraft ?? null, pan: at.pan, sx: view.sx(f.at[0]), z, span, ...ear(at.h, span, true, view.height) });
  }
  return { guns, air };
}

// The takes a gun plays: its kit's own, else the era's with no kit. A take may name the unit types it suits (`units`)
// and a pattern the unit's name must hold (`match`, such as "155 mm"); a unit whose name no pattern fits plays any take
// for its type. A World War gun never falls back to another nation's takes: with none of its own it is silent.
export function gunPool(lib, era, u, kit) {
  const all = (lib[era] ?? []).filter(m => m.cue === 'gun' && m.file && !m.parked && (!m.units || m.units.includes(u.type)));
  const mine = (kit && all.filter(m => m.kit === kit).length) ? all.filter(m => m.kit === kit) : all.filter(m => !m.kit);
  const named = mine.filter(m => m.match && (u.name ?? '').includes(m.match));
  return named.length ? named : mine;
}
// The takes of one aircraft type. No take of that exact type means silence: an aircraft never plays as another.
export function airPool(lib, era, aircraft) {
  return aircraft ? (lib[era] ?? []).filter(m => m.cue === 'air' && m.file && !m.parked && m.aircraft === aircraft) : [];
}

// Every CC BY or CC BY-SA take the battle can play, for the Sources dialog.
export function credits(lib, era, b) {
  const kits = new Set(Object.values(b.sound?.kit ?? {})), planes = new Set((b.features ?? []).map(f => f.aircraft).filter(Boolean));
  const playable = m => m.file && !m.parked && (m.cue === 'air' ? planes.has(m.aircraft) : m.cue === 'gun' && (!m.kit || kits.has(m.kit)));
  return (lib[era] ?? []).filter(m => playable(m) && /^CC-BY/.test(m.licence));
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

// One battle's sound. `lib` is { <era>: manifest }; the takes load on start(), which a Play click calls.
export function soundFor(b, era, lib) {
  let c = null, master, duck, battle, verb, loaded = null, level = { on: true, volume: 0.6 };
  const bus = {}, bufs = new Map(), lastTake = new Map(), nextAt = new Map(), pools = new Map(), strikes = new Map(), log = [], gaps = new Set();
  let guns = 0;
  const kits = new Set(Object.values(b.sound?.kit ?? {})), planes = new Set((b.features ?? []).map(f => f.aircraft).filter(Boolean));
  const members = (lib[era] ?? []).filter(m => m.file && !m.parked && (m.cue === 'air' ? planes.has(m.aircraft) : m.cue === 'gun' && (!m.kit || kits.has(m.kit))));
  const poolOf = (u, kit) => { if (!pools.has(u.id)) pools.set(u.id, gunPool(lib, era, u, kit)); return pools.get(u.id); };

  async function load() {
    await Promise.all(members.map(async m => {
      const r = await fetch(`sounds/${era}/${m.file}`).catch(() => null);
      if (r?.ok) bufs.set(m, await c.decodeAudioData(await r.arrayBuffer()).catch(() => null));
    }));
  }
  function pick(pool, key) { // a member of the pool, never the one it played last
    const ready = pool.filter(m => bufs.get(m));
    if (!ready.length) return null;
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

  // Artillery: the guns in view, grouped by the takes they play, each group at its own pace.
  function hearGuns(list, dt) {
    const groups = new Map();
    for (const s of list) {
      const pool = poolOf(s.unit, s.kit);
      if (!pool.length) { gaps.add(`gun ${s.kit ?? era} ${s.unit.type}`); continue; }
      const key = pool.map(m => m.file).join('+');
      const g = groups.get(key) ?? { pool, w: 0, pan: 0, gain: 0, cutoff: 0, wet: 0 };
      g.w += s.w; g.pan += s.w * s.pan; g.gain += s.w * s.gain; g.cutoff += s.w * s.cutoff; g.wet += s.w * s.wet;
      groups.set(key, g);
    }
    const now = c.currentTime;
    for (const [key, g] of groups) {
      if (guns >= MAX_GUNS || now < (nextAt.get(key) ?? 0)) continue;
      if (Math.random() >= Math.min(0.8, 0.15 + 0.35 * g.w) * dt) continue;
      const m = pick(g.pool, key);
      if (!m) continue;
      const s = { pan: g.pan / g.w, cutoff: g.cutoff / g.w, wet: g.wet / g.w };
      const v = voice('guns', m, s, (g.gain / g.w) * dB(rnd(-2, 2)) * (0.6 + 0.4 * Math.min(1, g.w)), now, { rate: 1 + rnd(-0.05, 0.05) });
      guns++; v.src.onended = () => { guns--; };
      nextAt.set(key, now + GAP);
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
    set(on, volume) { level = { on, volume }; apply(); },
    // While narration speaks, the whole battle drops about 12 dB over 150 ms and comes back over 600 ms.
    duck(on) { if (c) duck.gain.setTargetAtTime(on ? 0.25 : 1, c.currentTime, on ? 0.05 : 0.2); },
    // Each frame. `mode` is 'play', or 'still' (the opening shot, paused or scrubbing: silent). `view.clock` is the
    // real seconds of play that fly the drawn aircraft (app.js airClock).
    frame(mode, t, units, view, dt) {
      if (!c || c.state !== 'running') return;
      battle.gain.setTargetAtTime(mode === 'play' ? 1 : 0, c.currentTime, 0.15);
      if (mode !== 'play') { for (const [f, S] of strikes) endStrike(f, S, true); return; }
      const heard = listen(b, era, t, units, { ...view, height: mixLevels.height });
      hearGuns(heard.guns, dt);
      hearAir(heard.air.map(a => ({ ...a, W2: view.W / 2 })), view.clock ?? 0);
      mixer?.show();
    },
    // ?mixer: a fader per layer, in dB, kept in this browser, and the last takes played, so the mix can be set by ear.
    mixer(host) {
      document.getElementById('fg-mixer')?.remove();
      const el = document.createElement('div');
      el.id = 'fg-mixer';
      el.style.cssText = 'position:fixed;right:12px;top:12px;z-index:99;background:#111d;color:#eee;font:13px/1.4 ui-monospace,monospace;padding:10px 12px;border-radius:6px;min-width:240px';
      const unit = k => (k === 'height' ? '× view' : 'dB'), row = (k, lo, hi, st) => `<label style="display:flex;gap:8px;align-items:center">${k.padEnd(6)}<input type="range" min="${lo}" max="${hi}" step="${st}" value="${mixLevels[k]}" data-k="${k}" style="flex:1"><output>${mixLevels[k]} ${unit(k)}</output></label>`;
      el.innerHTML = Object.keys(LAYERS).map(k => row(k, -30, 12, 0.5)).join('') + row('height', 0.1, 1, 0.05) +
        '<button style="margin-top:6px">Reset</button><pre style="margin:6px 0 0;max-height:180px;overflow:hidden;white-space:pre-wrap"></pre>';
      el.addEventListener('input', e => { const k = e.target.dataset.k; mixLevels[k] = +e.target.value; e.target.nextElementSibling.value = `${mixLevels[k]} ${unit(k)}`; try { localStorage.setItem('fieldglass.mix', JSON.stringify(mixLevels)); } catch {} fade(); });
      el.querySelector('button').onclick = () => { mixLevels = { ...LAYERS, height: HEIGHT }; try { localStorage.removeItem('fieldglass.mix'); } catch {} el.querySelectorAll('input').forEach(i => { i.value = mixLevels[i.dataset.k]; i.nextElementSibling.value = `${i.value} ${unit(i.dataset.k)}`; }); fade(); };
      const pre = el.querySelector('pre');
      host.append(el);
      mixer = { show: () => { pre.textContent = log.slice(-6).reverse().map(e => `${e.layer.padEnd(5)}${e.take.padEnd(12)}${String(e.cutoff).padStart(5)} Hz`).join('\n') + (gaps.size ? `\nsilent: ${[...gaps].join(', ')}` : ''); } };
    },
    // Journeys only: the master's output as a stream, to record the mix and measure it.
    stream() { const d = c.createMediaStreamDestination(); master.connect(d); return d.stream; },
    // Journeys only (navigator.webdriver): what played, the gains, and what had no take.
    debug: () => ({ log: log.slice(), master: master?.gain.value ?? null, battle: battle?.gain.value ?? null, duck: duck?.gain.value ?? null, state: c?.state ?? 'none', loaded: bufs.size, guns, strikes: strikes.size, gaps: [...gaps] }),
  };
}

// The battle's era manifest, small enough to fetch with the battle: the Sources dialog lists the credits before any sound plays.
export async function library(era) {
  if (!era) return {};
  return { [era]: await fetch(`sounds/${era}/manifest.json`).then(r => (r.ok ? r.json() : []), () => []) };
}
export { LONG };
