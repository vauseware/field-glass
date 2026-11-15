// Battle sound (docs/adr/0021-battle-sound.md): a sparse mood track the replay drives, heard as an observer above the field
// hears it: distant, low and muffled. Each frame app.js hands `listen` the units and the camera; `listen` sums what is in
// view into cues, and the engine plays each cue from its pool of takes, varied and placed in stereo by where it is on screen.

// The library's era for each war (sounds/<era>/manifest.json); `common` holds what no war changes.
export const ERAS = { 'American Revolutionary War': 'flintlock', 'War of 1812': 'flintlock', 'Civil War': 'percussion', 'World War I': 'great-war', 'World War II': 'ww2' };
const WORLD_WARS = new Set(['great-war', 'ww2']);
const FOOT = new Set(['infantry', 'light_infantry', 'militia', 'riflemen']);
const ONE_SHOTS = ['volley', 'scatter', 'gun', 'heavy', 'mg', 'bugle'];
const LOOPS = ['hooves', 'engine', 'air', 'transport'];
// The first guesses the spec asks to be set by ear.
const MAX_SHOTS = 4, MAX_LOOPS = 3, GAP = 1.5, OFF_SCREEN = 0.25, BED = 0.35;
const LONG = new Set(['air', 'transport']); // a pass may run to 30 s and 500 KB; every other take 10 s and 200 KB

// ---------- the mix: pure, so tools/check.mjs can test it ----------

// What the battle sounds like this frame. `units` carry their pose (sim.js unitAt); `view` maps world to screen ({ sx, sy, W, H }).
// `last` is the previous frame's states by unit id, which this updates, so a charge is heard once as it begins.
// Returns { shots: [{ cue, kit, w, pan, d }], loops: [{ cue, kit, w, pan, d }], once: [{ cue, kit, pan, d }] }: w is how much of
// the cue there is, pan -1..1 across the screen, d 0 at the centre to 1 at a corner and beyond off screen.
export function listen(b, era, t, units, view, last) {
  const ww = WORLD_WARS.has(era), kits = b.sound?.kit ?? {}, acc = new Map(), once = [];
  const add = (cue, kit, w, x, y, kind) => {
    const key = `${kind}|${cue}|${kit ?? ''}`;
    let a = acc.get(key);
    if (!a) acc.set(key, (a = { kind, cue, kit, w: 0, px: 0, d: 0 }));
    a.w += w; a.px += w * x; a.d += w * y;
  };
  const place = (wx, wy) => {
    const sx = view.sx(wx), sy = view.sy(wy), hw = view.W / 2, hh = view.H / 2;
    const on = sx >= 0 && sx <= view.W && sy >= 0 && sy <= view.H;
    return { pan: Math.max(-1, Math.min(1, (sx - hw) / hw)), d: Math.min(1.5, Math.hypot(sx - hw, sy - hh) / Math.hypot(hw, hh)), vis: on ? 1 : OFF_SCREEN };
  };
  for (const u of units) {
    const p = u.pose, was = last.get(u.id);
    last.set(u.id, p?.state);
    if (!p || p.state === 'surrender') continue;
    const at = place(p.x, p.y), size = Math.min(1, p.strength / (u.type === 'artillery' || u.type === 'armor' ? 20 : 500)) * at.vis, kit = kits[u.side];
    if (p.fire > 0) {
      if (u.type === 'artillery' || (u.type === 'armor' && ww)) {
        add('gun', kit, p.fire * Math.max(size, 0.3 * at.vis), at.pan, at.d, 'shot');
        if (ww) add('heavy', null, 0.5 * p.fire * Math.max(size, 0.3 * at.vis), at.pan, at.d, 'shot'); // shell bursts out on the field
      } else if (FOOT.has(u.type) || u.type === 'cavalry') {
        const loose = p.state === 'skirmish' || p.fire < 0.5 || u.type === 'cavalry';
        add(loose ? 'scatter' : 'volley', kit, p.fire * size, at.pan, at.d, 'shot');
        if (ww && FOOT.has(u.type)) add('mg', kit, 0.6 * p.fire * size, at.pan, at.d, 'shot');
      }
    }
    if (u.type === 'cavalry' && (p.moving || p.state === 'charge')) add('hooves', null, size, at.pan, at.d, 'loop');
    if (u.type === 'armor' && p.moving) add('engine', kit, size, at.pan, at.d, 'loop');
    if (p.state === 'charge' && was !== undefined && was !== 'charge') {
      // flintlock and percussion: the cavalry's bugle; the First World War: the whistle as the infantry go over
      if ((u.type === 'cavalry' && !ww) || (era === 'great-war' && FOOT.has(u.type))) once.push({ cue: 'bugle', kit, pan: at.pan, d: at.d });
    }
  }
  for (const f of b.features ?? []) {
    if (f.type === 'airstrike' && t >= f.from && t < f.until) {
      const at = place(f.at[0], f.at[1]), kit = f.side ? kits[f.side] : null;
      add('air', kit, at.vis, at.pan, at.d, 'loop'); add('heavy', null, 0.6 * at.vis, at.pan, at.d, 'shot');
    }
    if (f.type === 'drop' && f.air && t >= f.air[0] && t < f.air[1]) {
      const [x, y] = f.zone.reduce((s, q) => [s[0] + q[0] / f.zone.length, s[1] + q[1] / f.zone.length], [0, 0]), at = place(x, y);
      const kit = kits[b.units.find(u => f.units?.includes(u.id))?.side];
      add('transport', kit, at.vis, at.pan, at.d, 'loop');
    }
  }
  const shots = [], loops = [];
  for (const a of acc.values()) {
    if (a.w <= 0) continue;
    (a.kind === 'shot' ? shots : loops).push({ cue: a.cue, kit: a.kit, w: a.w, pan: a.px / a.w, d: a.d / a.w });
  }
  return { shots, loops, once };
}

// The takes a cue plays for a kit: the kit's own, else the era's with no kit, else `common`'s (docs/specs/battle-sound.md).
// A World War `volley`, `mg` or `gun` never falls back to another nation's takes; with none of its own it is silent.
export function poolFor(lib, era, cue, kit) {
  const of = (e, k) => (lib[e] ?? []).filter(m => m.cue === cue && (m.kit ?? null) === (k ?? null));
  return (kit && of(era, kit).length && of(era, kit)) || of(era, null).length && of(era, null) || of('common', null);
}

// Every CC BY or CC BY-SA take the battle can play, for the Sources dialog.
export function credits(lib, era, b) {
  const kits = new Set(Object.values(b.sound?.kit ?? {}));
  return [...(lib.common ?? []), ...(lib[era] ?? [])].filter(m => m.file && /^CC-BY/.test(m.licence) && (!m.kit || kits.has(m.kit)));
}

// ---------- synthesized takes ----------

// Named generators a manifest entry can ask for ({ "cue": "gun", "synth": "cannon" }). Each renders one new take into an
// AudioBuffer, so no two plays of a synth are alike. Ported from the audition page (tools/sound-audition/index.html), where
// Dave chose them. World War eras use none but the wind.
const rnd = (a, b) => a + Math.random() * (b - a);
function noise(c, kind, secs) {
  const n = Math.floor(c.sampleRate * secs), buf = c.createBuffer(1, n, c.sampleRate), d = buf.getChannelData(0);
  let b0 = 0, b1 = 0, b2 = 0, last = 0;
  for (let i = 0; i < n; i++) {
    const w = Math.random() * 2 - 1;
    if (kind === 'white') d[i] = w;
    else if (kind === 'pink') { b0 = 0.99765 * b0 + w * 0.099046; b1 = 0.963 * b1 + w * 0.2965164; b2 = 0.57 * b2 + w * 1.0526913; d[i] = (b0 + b1 + b2 + w * 0.1848) * 0.25; }
    else { last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5; }
  }
  return buf;
}
function kitFor(c) {
  const bufs = {};
  return {
    c,
    nz(kind) { bufs[kind] ??= noise(c, kind, 4); const s = c.createBufferSource(); s.buffer = bufs[kind]; s.loop = true; return s; },
    out(node, pan) { const p = c.createStereoPanner(); p.pan.value = pan; node.connect(p); p.connect(c.destination); return p; },
    filt(type, f, q) { const b = c.createBiquadFilter(); b.type = type; b.frequency.value = f; if (q) b.Q.value = q; return b; },
    gain(v) { const g = c.createGain(); g.gain.value = v; return g; },
    lfo(f, depth, param) { const o = c.createOscillator(); o.frequency.value = f * rnd(0.8, 1.2); const g = c.createGain(); g.gain.value = depth; o.connect(g); g.connect(param); o.start(0); },
  };
}
function env(p, t, a, peak, d) { p.setValueAtTime(0.0001, t); p.exponentialRampToValueAtTime(peak, t + a); p.exponentialRampToValueAtTime(0.0001, t + a + d); }
function boom(k, t, o) {
  const c = k.c, out = k.gain(o.gain ?? 1);
  const s = c.createOscillator(); s.frequency.setValueAtTime(o.f0 ?? 70, t); s.frequency.exponentialRampToValueAtTime(o.f1 ?? 32, t + 0.5);
  const sg = k.gain(0); env(sg.gain, t, 0.015, o.sub ?? 0.9, o.dur * 0.6); s.connect(sg); sg.connect(out); s.start(t); s.stop(t + o.dur + 0.2);
  const n = k.nz('pink'), lp = k.filt('lowpass', o.cut);
  lp.frequency.setValueAtTime(o.cut, t); lp.frequency.exponentialRampToValueAtTime(Math.max(60, o.cut / 5), t + o.dur * 0.7);
  const ng = k.gain(0); env(ng.gain, t, o.att ?? 0.02, 0.9, o.dur); n.connect(lp); lp.connect(ng); ng.connect(out); n.start(t, rnd(0, 3)); n.stop(t + o.dur + 0.3);
  if (o.crack) {
    const w = k.nz('white'), bp = k.filt('bandpass', 1800, 0.7), wg = k.gain(0);
    env(wg.gain, t, 0.002, o.crack, 0.06); w.connect(bp); bp.connect(wg); wg.connect(out); w.start(t, rnd(0, 3)); w.stop(t + 0.2);
  }
  k.out(out, o.pan ?? 0);
}
function pop(k, t, o) {
  const out = k.gain(o.gain);
  const w = k.nz('white'), bp = k.filt('bandpass', o.f, 0.9), wg = k.gain(0);
  env(wg.gain, t, 0.002, 1, o.dec); w.connect(bp); bp.connect(wg); wg.connect(out); w.start(t, rnd(0, 3)); w.stop(t + o.dec + 0.1);
  const n = k.nz('pink'), lp = k.filt('lowpass', 250), ng = k.gain(0);
  env(ng.gain, t, 0.004, 0.8, o.dec * 1.6); n.connect(lp); lp.connect(ng); ng.connect(out); n.start(t, rnd(0, 3)); n.stop(t + o.dec * 1.6 + 0.1);
  k.out(out, o.pan);
}
export const SYNTHS = {
  wind: { secs: 12, build(k) {
    const n = k.nz('pink'), bp = k.filt('bandpass', 420, 0.6), g = k.gain(0.5);
    k.lfo(0.07, 180, bp.frequency); k.lfo(0.11, 120, bp.frequency); k.lfo(0.05, 0.25, g.gain); k.lfo(0.13, 0.15, g.gain);
    n.connect(bp); bp.connect(g); n.start(0, rnd(0, 3)); k.out(g, 0);
    const w = k.nz('white'), b2 = k.filt('bandpass', 1400, 4), g2 = k.gain(0.04);
    k.lfo(0.04, 0.035, g2.gain); k.lfo(0.09, 300, b2.frequency); w.connect(b2); b2.connect(g2); w.start(0, rnd(0, 3)); k.out(g2, 0.3);
  } },
  rumble: { secs: 12, build(k, secs) {
    const n = k.nz('brown'), lp = k.filt('lowpass', 60), g = k.gain(0.3);
    k.lfo(0.08, 0.15, g.gain); n.connect(lp); lp.connect(g); n.start(0, rnd(0, 3)); k.out(g, 0);
    for (let t = rnd(0.3, 1.5); t < secs - 3; t += rnd(0.8, 3)) boom(k, t, { cut: 120, f0: 55, f1: 28, dur: 2.5, gain: rnd(0.3, 0.7), pan: rnd(-0.5, 0.5), att: 0.05 });
  } },
  cannon: { secs: 3, build(k) { boom(k, 0.05, { cut: 500, dur: 2.2, att: 0.03 }); } },
  shell: { secs: 4, build(k) { boom(k, 0.05, { cut: 800, f0: 60, f1: 26, dur: 3, crack: 0.35 }); } },
  scatter: { secs: 8, build(k) { for (let i = 0; i < 9; i++) pop(k, rnd(0.1, 6.5), { f: rnd(450, 1000), dec: rnd(0.06, 0.12), gain: rnd(0.4, 1), pan: rnd(-0.7, 0.7) }); } },
};
async function render(name, rate) {
  const s = SYNTHS[name], c = new OfflineAudioContext(2, Math.floor(rate * s.secs), rate);
  s.build(kitFor(c), s.secs);
  const buf = await c.startRendering();
  let sum = 0, n = 0; // level to the files' loudness, roughly: -20 dBFS RMS
  for (let ch = 0; ch < 2; ch++) { const d = buf.getChannelData(ch); for (let i = 0; i < d.length; i += 8) { sum += d[i] * d[i]; n++; } }
  const k = 0.1 / Math.max(1e-6, Math.sqrt(sum / n));
  for (let ch = 0; ch < 2; ch++) { const d = buf.getChannelData(ch); for (let i = 0; i < d.length; i++) d[i] = Math.max(-1, Math.min(1, d[i] * k)); }
  return buf;
}

// ---------- the engine ----------

// The observer's ear: every source is low-passed and sent to the shared reverb, more so the further it is from the
// centre of the view, so zoomed in the near battery stands out and zoomed out the field blends into one sound.
const cutoff = d => 1400 + 3600 * (1 - Math.min(1, d)) ** 2;
const wetOf = d => 0.15 + 0.45 * Math.min(1, d);
function impulse(c) {
  const n = c.sampleRate * 3, buf = c.createBuffer(2, n, c.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch); let y = 0;
    for (let i = 0; i < n; i++) { const t = i / c.sampleRate; y += (0.25 * Math.exp(-t * 1.2) + 0.02) * ((Math.random() * 2 - 1) - y); d[i] = y * Math.exp(-t * 1.8) * Math.min(1, t / 0.02) * 3; }
  }
  return buf;
}

// One battle's sound. `lib` is { common, <era> } manifests; files load on start(), which a Play click calls.
export function soundFor(b, era, lib) {
  let c = null, master, duck, battle, bed, verb, loaded = null;
  const takes = new Map(), lastTake = new Map(), nextAt = new Map(), loops = new Map(), last = new Map(), log = [];
  let shots = 0, bedLoops = [], level = { on: true, volume: 0.6 };
  const kits = new Set(Object.values(b.sound?.kit ?? {}));
  const wanted = m => !m.kit || kits.has(m.kit);
  const members = [...(lib.common ?? []).map(m => ({ ...m, era: 'common' })), ...(lib[era] ?? []).map(m => ({ ...m, era }))].filter(wanted);
  const byEra = { common: members.filter(m => m.era === 'common'), [era]: members.filter(m => m.era === era) };
  const pools = new Map(), poolOf = (cue, kit) => { const k = `${cue}|${kit ?? ''}`; if (!pools.has(k)) pools.set(k, poolFor(byEra, era, cue, kit)); return pools.get(k); };

  async function load() {
    const one = async m => {
      if (m.synth) { const bufs = []; for (let i = 0; i < 3; i++) bufs.push(await render(m.synth, c.sampleRate)); takes.set(m, bufs); return; }
      const r = await fetch(`sounds/${m.era}/${m.file}`);
      if (r.ok) takes.set(m, [await c.decodeAudioData(await r.arrayBuffer())]);
    };
    await Promise.all(members.map(m => one(m).catch(() => {})));
  }
  // A member's next take: a synth renders a fresh one behind the one it hands out.
  function take(m) {
    const bufs = takes.get(m);
    if (!bufs?.length) return null;
    if (!m.synth) return bufs[0];
    const buf = bufs.shift();
    render(m.synth, c.sampleRate).then(x => bufs.push(x), () => bufs.push(buf));
    return buf;
  }
  // A member of the cue's pool, never the one it played last.
  function pick(cue, kit) {
    const pool = poolOf(cue, kit).filter(m => takes.has(m));
    if (!pool.length) return null;
    const key = `${cue}|${kit ?? ''}`, prev = lastTake.get(key), choice = pool.length > 1 ? pool.filter(m => m !== prev) : pool;
    const m = choice[Math.floor(Math.random() * choice.length)];
    lastTake.set(key, m);
    return m;
  }
  // A voice: source, gain, the distance filter, the pan, and a send to the reverb. Returns its gain to fade.
  function voice(buf, pan, d, gain, at = c.currentTime, rate = 1) {
    const src = c.createBufferSource(), g = c.createGain(), lp = c.createBiquadFilter(), p = c.createStereoPanner(), w = c.createGain();
    src.buffer = buf; src.playbackRate.value = rate; g.gain.value = gain; lp.type = 'lowpass'; lp.frequency.value = cutoff(d); p.pan.value = pan * 0.8; w.gain.value = wetOf(d);
    src.connect(g); g.connect(lp); lp.connect(p); p.connect(battle); p.connect(w); w.connect(verb);
    src.start(at);
    return { src, g, lp, p, w };
  }
  function shoot(cue, kit, pan, d, w) {
    const m = pick(cue, kit), buf = m && take(m);
    if (!buf) return;
    const rate = 1 + rnd(-0.05, 0.05), gain = 10 ** (rnd(-2, 2) / 20) * Math.min(1, 0.45 + 0.35 * w) * (1 - 0.4 * Math.min(1, d));
    const v = voice(buf, pan, d, gain, c.currentTime, rate);
    shots++; v.src.onended = () => { shots--; };
    nextAt.set(`${cue}|${kit ?? ''}`, c.currentTime + GAP);
    if (navigator.webdriver) log.push({ cue, kit: kit ?? null, take: m.file ?? `synth:${m.synth}`, pan: v.p.pan.value, cutoff: v.lp.frequency.value, rate, at: c.currentTime });
  }
  // A loop plays two overlapping takes that crossfade, never `loop = true`: AAC pads its ends, which would click.
  function runLoop(L) {
    const m = pick(L.cue, L.kit), buf = m && take(m);
    if (!buf) return;
    const at = Math.max(c.currentTime, L.until - 2), v = voice(buf, L.pan, L.d, 0, at);
    v.g.gain.setValueAtTime(0, at); v.g.gain.linearRampToValueAtTime(1, at + 2);
    if (L.v) { L.v.g.gain.setValueAtTime(1, at); L.v.g.gain.linearRampToValueAtTime(0, at + 2); L.v.src.stop(at + 2.1); }
    L.v = v; L.until = at + buf.duration;
    if (navigator.webdriver) log.push({ cue: L.cue, kit: L.kit ?? null, take: m.file ?? `synth:${m.synth}`, pan: v.p.pan.value, cutoff: v.lp.frequency.value, rate: 1, at: c.currentTime, loop: true });
  }
  function startBed() { // wind and the far rumble under everything, layered, each its own crossfading loop
    for (const L of bedLoops) L.v?.src.stop();
    bedLoops = [];
    const common = members.filter(m => m.era === 'common' && m.cue === 'field'), here = members.filter(m => m.era === era && m.cue === 'field');
    for (const pool of [common, here]) if (pool.some(m => takes.has(m))) bedLoops.push({ pool, until: 0, v: null, out: bed });
  }
  function tickBed() {
    for (const L of bedLoops) {
      if (c.currentTime < L.until - 2.5) continue;
      const ready = L.pool.filter(m => takes.has(m) && m !== L.m), m = ready[Math.floor(Math.random() * ready.length)] ?? L.m, buf = m && take(m);
      if (!buf) continue;
      const at = Math.max(c.currentTime, L.until - 2), src = c.createBufferSource(), g = c.createGain();
      src.buffer = buf; g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(1, at + 2); src.connect(g); g.connect(L.out); src.start(at);
      if (L.v) { L.v.g.gain.setValueAtTime(1, at); L.v.g.gain.linearRampToValueAtTime(0, at + 2); L.v.src.stop(at + 2.1); }
      L.v = { src, g }; L.m = m; L.until = at + buf.duration;
    }
  }
  const apply = () => { if (c) master.gain.setTargetAtTime(level.on ? level.volume ** 2 : 0, c.currentTime, 0.05); };

  return {
    // The first Play: browsers allow sound only after a gesture, so the context starts here and the files load now.
    start() {
      if (!c) {
        c = new AudioContext();
        master = c.createGain(); duck = c.createGain(); battle = c.createGain(); bed = c.createGain(); verb = c.createConvolver();
        verb.buffer = impulse(c); master.gain.value = 0; battle.gain.value = 0; bed.gain.value = 0;
        battle.connect(duck); bed.connect(duck); verb.connect(battle); duck.connect(master); master.connect(c.destination);
        apply();
        loaded = load().then(startBed);
      }
      c.resume?.();
      return loaded;
    },
    resume() { c?.resume?.(); },
    set(on, volume) { level = { on, volume }; apply(); },
    // While narration (issue #88) speaks, the whole battle drops about 12 dB over 150 ms and comes back over 600 ms.
    duck(on) { if (c) duck.gain.setTargetAtTime(on ? 0.25 : 1, c.currentTime, on ? 0.05 : 0.2); },
    // Each frame. `mode` is 'play', 'opening' (the bed fading up, no battle yet) or 'still' (paused or scrubbing: silent).
    frame(mode, t, units, view, dt) {
      if (!c || c.state !== 'running') return;
      const now = c.currentTime;
      bed.gain.setTargetAtTime(mode === 'still' ? 0 : BED, now, mode === 'opening' ? 1.2 : 0.15);
      battle.gain.setTargetAtTime(mode === 'play' ? 1 : 0, now, 0.15);
      tickBed();
      const heard = listen(b, era, t, units, view, last);
      if (mode !== 'play') { for (const L of loops.values()) { L.v?.g.gain.setTargetAtTime(0, now, 0.2); L.v?.src.stop(now + 1); } loops.clear(); return; }
      for (const o of heard.once) if (shots < MAX_SHOTS) shoot(o.cue, o.kit, o.pan, o.d, 1);
      for (const s of heard.shots) { // a cue plays at its own pace, after a gap, at a rate set by how much of it is in view
        const key = `${s.cue}|${s.kit ?? ''}`;
        if (shots >= MAX_SHOTS || now < (nextAt.get(key) ?? 0)) continue;
        if (Math.random() < Math.min(0.6, 0.1 + 0.4 * s.w) * dt) shoot(s.cue, s.kit, s.pan, s.d, s.w);
      }
      const live = heard.loops.filter(l => poolOf(l.cue, l.kit).length)
        .sort((p, q) => q.w - p.w).slice(0, MAX_LOOPS), keep = new Set();
      for (const l of live) {
        const key = `${l.cue}|${l.kit ?? ''}`; keep.add(key);
        let L = loops.get(key);
        if (!L) loops.set(key, (L = { cue: l.cue, kit: l.kit, until: 0, v: null }));
        L.pan = l.pan; L.d = l.d;
        if (now > L.until - 2.5) runLoop(L);
        if (L.v) { L.v.p.pan.setTargetAtTime(l.pan * 0.8, now, 0.3); L.v.lp.frequency.setTargetAtTime(cutoff(l.d), now, 0.3); L.v.w.gain.setTargetAtTime(wetOf(l.d), now, 0.3);
          L.v.g.gain.setTargetAtTime(Math.min(1, 0.4 + 0.4 * l.w) * (1 - 0.4 * Math.min(1, l.d)), now + 0.05, 0.4); }
      }
      for (const [key, L] of loops) if (!keep.has(key)) { L.v?.g.gain.setTargetAtTime(0, now, 0.4); L.v?.src.stop(now + 2); loops.delete(key); }
    },
    // Journeys only (navigator.webdriver): what played, the master gain, and how many voices are live.
    debug: () => ({ log: log.slice(), master: master?.gain.value ?? null, state: c?.state ?? 'none', shots, loops: [...loops.keys()], bed: bedLoops.length, loaded: takes.size }),
  };
}

// The manifests, small enough to fetch with the battle: the Sources dialog lists the credits before any sound plays.
export async function library(era) {
  const get = e => fetch(`sounds/${e}/manifest.json`).then(r => (r.ok ? r.json() : []), () => []);
  const [common, here] = await Promise.all([get('common'), era ? get(era) : []]);
  return era ? { common, [era]: here } : { common };
}
export { LOOPS, ONE_SHOTS, LONG };
