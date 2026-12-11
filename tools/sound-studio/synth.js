// Synth recipes for the studio: sounds made in the page from noise and oscillators, for a scripted cue no recording
// fits. The first nine are the audition page's own (tools/sound-audition/index.html); the rest are for the sounds the
// search list asks for. Each render differs. docs/specs/battle-sound.md keeps synths out of the World Wars' pools:
// a rendered take is a labelled stand-in, to be replaced when a recording is found.

const SR = 48000;
const rnd = (a, b) => a + Math.random() * (b - a);
const gauss = () => (Math.random() + Math.random() + Math.random() - 1.5) / 1.5;

function noiseBuffer(c, kind, secs) {
  const b = c.createBuffer(1, SR * secs, SR), d = b.getChannelData(0);
  let b0 = 0, b1 = 0, b2 = 0, last = 0;
  for (let i = 0; i < d.length; i++) {
    const w = Math.random() * 2 - 1;
    if (kind === 'white') d[i] = w;
    else if (kind === 'pink') { b0 = 0.99765 * b0 + w * 0.0990460; b1 = 0.96300 * b1 + w * 0.2965164; b2 = 0.57000 * b2 + w * 1.0526913; d[i] = (b0 + b1 + b2 + w * 0.1848) * 0.25; }
    else { last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5; }
  }
  return b;
}
function impulse(c) { // open ground: a dark tail with a few far slaps
  const n = SR * 3, b = c.createBuffer(2, n, SR);
  for (let ch = 0; ch < 2; ch++) {
    const d = b.getChannelData(ch); let y = 0;
    for (let i = 0; i < n; i++) { const t = i / SR, a = 0.25 * Math.exp(-t * 1.2) + 0.02; y += a * ((Math.random() * 2 - 1) - y); d[i] = y * Math.exp(-t * 1.8) * Math.min(1, t / 0.02) * 3; }
    for (let k = 0; k < 4; k++) { const at = Math.floor(SR * rnd(0.18, 0.7)); for (let j = 0; j < 500; j++) d[at + j] += (Math.random() * 2 - 1) * 0.3 * Math.exp(-j / 130); }
  }
  return b;
}
function kit(c) {
  const bufs = {}, verb = c.createConvolver(); verb.buffer = impulse(c); verb.connect(c.destination);
  return {
    c,
    nz(kind) { bufs[kind] ??= noiseBuffer(c, kind, 4); const s = c.createBufferSource(); s.buffer = bufs[kind]; s.loop = true; return s; },
    send(node, pan, wet) { const p = c.createStereoPanner(); p.pan.value = pan; node.connect(p); p.connect(c.destination); const w = c.createGain(); w.gain.value = wet; p.connect(w); w.connect(verb); return p; },
    filt(type, f, q) { const b = c.createBiquadFilter(); b.type = type; b.frequency.value = f; if (q) b.Q.value = q; return b; },
    gain(v) { const g = c.createGain(); g.gain.value = v; return g; },
    lfo(f, depth, param) { const o = c.createOscillator(); o.frequency.value = f * rnd(0.8, 1.2); const g = c.createGain(); g.gain.value = depth; o.connect(g); g.connect(param); o.start(0); },
  };
}
const env = (p, t, a, peak, d) => { p.setValueAtTime(0.0001, t); p.exponentialRampToValueAtTime(peak, t + a); p.exponentialRampToValueAtTime(0.0001, t + a + d); };
function boom(k, t, o) {
  const c = k.c, out = k.gain(o.gain ?? 1);
  const s = c.createOscillator(); s.frequency.setValueAtTime(o.f0 ?? 70, t); s.frequency.exponentialRampToValueAtTime(o.f1 ?? 32, t + 0.5);
  const sg = k.gain(0); env(sg.gain, t, 0.015, o.sub ?? 0.9, o.dur * 0.6); s.connect(sg); sg.connect(out); s.start(t); s.stop(t + o.dur + 0.2);
  const n = k.nz('pink'), lp = k.filt('lowpass', o.cut);
  lp.frequency.setValueAtTime(o.cut, t); lp.frequency.exponentialRampToValueAtTime(Math.max(60, o.cut / 5), t + o.dur * 0.7);
  const ng = k.gain(0); env(ng.gain, t, o.att ?? 0.02, 0.9, o.dur); n.connect(lp); lp.connect(ng); ng.connect(out); n.start(t, rnd(0, 3)); n.stop(t + o.dur + 0.3);
  if (o.crack) { const w = k.nz('white'), bp = k.filt('bandpass', 1800, 0.7), wg = k.gain(0); env(wg.gain, t, 0.002, o.crack, 0.06); w.connect(bp); bp.connect(wg); wg.connect(out); w.start(t, rnd(0, 3)); w.stop(t + 0.2); }
  k.send(out, o.pan ?? 0, o.wet ?? 0.5);
}
function pop(k, t, o) {
  const out = k.gain(o.gain);
  const w = k.nz('white'), bp = k.filt('bandpass', o.f, 0.9), wg = k.gain(0);
  env(wg.gain, t, 0.002, 1, o.dec); w.connect(bp); bp.connect(wg); wg.connect(out); w.start(t, rnd(0, 3)); w.stop(t + o.dec + 0.1);
  const n = k.nz('pink'), lp = k.filt('lowpass', 250), ng = k.gain(0);
  env(ng.gain, t, 0.004, 0.8, o.dec * 1.6); n.connect(lp); lp.connect(ng); ng.connect(out); n.start(t, rnd(0, 3)); n.stop(t + o.dec * 1.6 + 0.1);
  k.send(out, o.pan, o.wet ?? 0.45);
}
function musketVolley(k, t0, n, spread) {
  for (let i = 0; i < n; i++) pop(k, t0 + (i < n * 0.7 ? Math.abs(gauss()) * spread * 0.35 : rnd(0.3, spread)), { f: rnd(450, 1000), dec: rnd(0.05, 0.12), gain: rnd(0.3, 1), pan: rnd(-0.6, 0.6) });
  boom(k, t0 + 0.05, { cut: 220, sub: 0.25, dur: 1.2, gain: 0.5, wet: 0.6 });
}
function thud(k, t, gain, pan) {
  const c = k.c, out = k.gain(gain);
  const s = c.createOscillator(); s.frequency.setValueAtTime(110, t); s.frequency.exponentialRampToValueAtTime(55, t + 0.06);
  const sg = k.gain(0); env(sg.gain, t, 0.004, 0.9, 0.07); s.connect(sg); sg.connect(out); s.start(t); s.stop(t + 0.15);
  const n = k.nz('pink'), lp = k.filt('lowpass', 500), ng = k.gain(0);
  env(ng.gain, t, 0.003, 0.7, 0.05); n.connect(lp); lp.connect(ng); ng.connect(out); n.start(t, rnd(0, 3)); n.stop(t + 0.12);
  k.send(out, pan, 0.2);
}
// One stroke on a rope-tension side drum: a tuned skin and the rattle of the snares.
function drum(k, t, gain, pan = 0) {
  const c = k.c, out = k.gain(gain);
  const o = c.createOscillator(); o.type = 'triangle'; o.frequency.setValueAtTime(190, t); o.frequency.exponentialRampToValueAtTime(150, t + 0.08);
  const og = k.gain(0); env(og.gain, t, 0.002, 0.8, 0.11); o.connect(og); og.connect(out); o.start(t); o.stop(t + 0.2);
  const w = k.nz('white'), bp = k.filt('bandpass', 2600, 0.6), wg = k.gain(0); env(wg.gain, t, 0.001, 0.5, 0.09); w.connect(bp); bp.connect(wg); wg.connect(out); w.start(t, rnd(0, 3)); w.stop(t + 0.15);
  k.send(out, pan, 0.35);
}

// { id, cue, name, dur, recipe, build(kit, dur) }. `cue` is the library cue a take of it gets by default.
export const RECIPES = [
  { id: 'cannon', cue: 'gun', name: 'Field gun, far', dur: 4, recipe: 'sine 70 to 32 Hz; pink noise, low-pass 500 to 100 Hz, 2.2 s tail',
    build(k) { boom(k, 0.2, { cut: 500, dur: 2.2, att: 0.03, wet: 0.55 }); } },
  { id: 'shell', cue: 'heavy', name: 'Shell burst, far', dur: 5, recipe: 'sine 60 to 26 Hz; crack at 1.8 kHz; pink noise, low-pass 800 to 160 Hz, 3 s tail',
    build(k) { boom(k, 0.2, { cut: 800, f0: 60, f1: 26, dur: 3, crack: 0.35, wet: 0.65 }); } },
  { id: 'grenades', cue: 'grenade', name: 'Hand grenades, a few', dur: 5, recipe: 'four short bursts: crack, pink noise low-pass 1.2 kHz, 0.7 s tail',
    build(k) { for (let i = 0, t = 0.2; i < 4; i++, t += rnd(0.5, 1.3)) boom(k, t, { cut: 1200, f0: 90, f1: 45, dur: 0.7, crack: 0.5, gain: rnd(0.6, 1), pan: rnd(-0.5, 0.5), wet: 0.5 }); } },
  { id: 'volley', cue: 'volley', name: 'Musket volley, far', dur: 6.5, recipe: '40 noise pops per volley, band-pass 450 to 1000 Hz, ragged, with stragglers; two volleys',
    build(k) { musketVolley(k, 0.2, 40, 1.6); musketVolley(k, 3.4, 34, 1.6); } },
  { id: 'scatter', cue: 'scatter', name: 'Skirmish fire, far', dur: 8, recipe: '9 single pops over 7 s',
    build(k) { for (let i = 0; i < 9; i++) pop(k, rnd(0.2, 6.5), { f: rnd(450, 1000), dec: rnd(0.06, 0.12), gain: rnd(0.4, 1), pan: rnd(-0.7, 0.7), wet: 0.55 }); } },
  { id: 'repeaters', cue: 'volley', name: 'Repeating rifles, rapid fire', dur: 7, recipe: 'pops at 0.2 to 0.5 s from six rifles, band-pass 700 to 1200 Hz',
    build(k, dur) { for (let r = 0; r < 6; r++) { const pan = rnd(-0.6, 0.6), f = rnd(700, 1200); for (let t = rnd(0.1, 0.6); t < dur - 1; t += rnd(0.2, 0.5)) pop(k, t, { f, dec: 0.07, gain: rnd(0.4, 0.9), pan, wet: 0.5 }); } } },
  { id: 'mg', cue: 'mg', name: 'Machine gun, far (500 rpm)', dur: 7, recipe: 'pops at 0.12 s spacing, band-pass 800 Hz; bursts of 10, 6 and 14',
    build(k) { for (const [t0, n] of [[0.2, 10], [2.2, 6], [3.6, 14]]) for (let i = 0; i < n; i++) pop(k, t0 + i * 0.12 + rnd(-0.004, 0.004), { f: 800, dec: 0.045, gain: rnd(0.7, 0.9), pan: 0.2, wet: 0.5 }); } },
  { id: 'hooves', cue: 'hooves', name: 'Three horses at the gallop', dur: 5, recipe: 'four-beat gallop, 0.43 s stride; each beat a sine 110 to 55 Hz and a pink thump',
    build(k, dur) { for (let h = 0; h < 3; h++) { const stride = rnd(0.41, 0.46), pan = rnd(-0.5, 0.5), g = rnd(0.5, 1); for (let t = rnd(0.1, 0.4); t < dur - 0.6; t += stride) for (const off of [0, 0.10, 0.17, 0.27]) thud(k, t + off + rnd(-0.008, 0.008), g * rnd(0.7, 1), pan); } } },
  { id: 'running', cue: 'march', name: 'Men running on a road', dur: 7, recipe: 'thirty runners, 0.3 s stride each, soft thumps under 500 Hz',
    build(k, dur) { for (let m = 0; m < 30; m++) { const stride = rnd(0.27, 0.34), pan = rnd(-0.7, 0.7), g = rnd(0.15, 0.4); for (let t = rnd(0, 0.4); t < dur - 0.4; t += stride + rnd(-0.02, 0.02)) thud(k, t, g, pan); } } },
  { id: 'drumroll', cue: 'drum', name: 'Drum roll', dur: 5, recipe: 'side drum strokes at 22 a second, swelling and falling',
    build(k, dur) { for (let t = 0.2; t < dur - 0.8; t += 1 / 22 + rnd(-0.004, 0.004)) drum(k, t, 0.25 + 0.6 * Math.sin((Math.PI * t) / (dur - 0.6)) ** 2 * rnd(0.8, 1)); } },
  { id: 'drummarch', cue: 'drum', name: 'Drums beating a march', dur: 8, recipe: 'three side drums at 108 paces a minute: beat, beat, flam and a short roll',
    build(k, dur) { const beat = 60 / 108; for (let d = 0; d < 3; d++) { const pan = rnd(-0.4, 0.4), late = rnd(0, 0.012); for (let b = 0, t = 0.2; t < dur - 1; b++, t += beat) { drum(k, t + late, 0.8, pan); if (b % 4 === 2) drum(k, t + late - 0.03, 0.4, pan); if (b % 4 === 3) for (let r = 1; r < 6; r++) drum(k, t + late + (r * beat) / 6, 0.35, pan); } } } },
  { id: 'parley', cue: 'drum', name: 'One drum beating a parley', dur: 7, recipe: 'a single side drum: a long roll, then slow single strokes',
    build(k) { for (let t = 0.2; t < 2.6; t += 1 / 20) drum(k, t, rnd(0.4, 0.6)); for (let t = 3.2; t < 6; t += 0.55) drum(k, t, 0.9); } },
  { id: 'whistle', cue: 'bugle', name: 'Trench whistle', dur: 3.2, recipe: 'two sines at 2180 and 2420 Hz, pea warble at 26 Hz, breath noise',
    build(k) {
      const c = k.c, t = 0.2, len = 1.5, g = k.gain(0), amp = k.gain(0.7), lp = k.filt('lowpass', 3500);
      for (const f of [2180, 2420]) { const o = c.createOscillator(); o.frequency.setValueAtTime(f * 0.96, t); o.frequency.linearRampToValueAtTime(f, t + 0.08); o.frequency.setValueAtTime(f, t + len - 0.1); o.frequency.linearRampToValueAtTime(f * 0.97, t + len); k.lfo(26, 35, o.frequency); o.connect(amp); o.start(t); o.stop(t + len + 0.1); }
      const w = k.nz('white'), bp = k.filt('bandpass', 2300, 2), wg = k.gain(0.15); w.connect(bp); bp.connect(wg); wg.connect(amp); w.start(t, rnd(0, 3)); w.stop(t + len + 0.1);
      k.lfo(26, 0.25, amp.gain); amp.connect(g);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(1, t + 0.03); g.gain.setValueAtTime(1, t + len); g.gain.linearRampToValueAtTime(0, t + len + 0.05);
      g.connect(lp); k.send(lp, 0, 0.35);
    } },
  { id: 'rocket', cue: 'rocket', name: 'War rocket going over', dur: 5, recipe: 'white noise through a band-pass sweeping 2.5 kHz down to 500 Hz, a hiss with a flutter, left to right',
    build(k, dur) {
      const n = k.nz('white'), bp = k.filt('bandpass', 2500, 1.4), g = k.gain(0), t = 0.2, len = dur - 1.2;
      bp.frequency.setValueAtTime(900, t); bp.frequency.exponentialRampToValueAtTime(2600, t + 0.5); bp.frequency.exponentialRampToValueAtTime(500, t + len);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.9, t + len * 0.45); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      k.lfo(31, 0.25, g.gain); n.connect(bp); bp.connect(g); n.start(t, rnd(0, 3)); n.stop(t + len + 0.1);
      const p = k.send(g, -0.7, 0.4); p.pan.setValueAtTime(-0.7, t); p.pan.linearRampToValueAtTime(0.7, t + len);
    } },
  { id: 'rain', cue: 'rain', name: 'Heavy rain', dur: 10, recipe: 'white noise above 1.5 kHz with a slow swell, pink noise under it, and drops',
    build(k, dur) {
      const w = k.nz('white'), hp = k.filt('highpass', 1500), g = k.gain(0.22); k.lfo(0.13, 0.05, g.gain); w.connect(hp); hp.connect(g); w.start(0, rnd(0, 3)); k.send(g, 0, 0.1);
      const n = k.nz('pink'), bp = k.filt('bandpass', 600, 0.5), g2 = k.gain(0.3); k.lfo(0.09, 0.08, g2.gain); n.connect(bp); bp.connect(g2); n.start(0, rnd(0, 3)); k.send(g2, 0, 0.1);
      for (let i = 0; i < dur * 25; i++) pop(k, rnd(0, dur - 0.2), { f: rnd(2500, 6000), dec: 0.012, gain: rnd(0.03, 0.12), pan: rnd(-0.9, 0.9), wet: 0.1 });
    } },
  { id: 'storm', cue: 'rain', name: 'Storm: wind, rain and thunder', dur: 10, recipe: 'the rain, a gusting band-passed wind, and one long roll of thunder',
    build(k, dur) {
      RECIPES.find(r => r.id === 'rain').build(k, dur);
      const n = k.nz('pink'), bp = k.filt('bandpass', 420, 0.7), g = k.gain(0.5); k.lfo(0.17, 220, bp.frequency); k.lfo(0.11, 0.35, g.gain); n.connect(bp); bp.connect(g); n.start(0, rnd(0, 3)); k.send(g, 0, 0.15);
      for (const [t, gain] of [[2.2, 1], [2.9, 0.6], [3.7, 0.8], [4.8, 0.4]]) boom(k, t + rnd(-0.1, 0.1), { cut: 300, f0: 50, f1: 24, dur: 3.2, gain, att: 0.08, pan: rnd(-0.4, 0.4), wet: 0.8 });
    } },
  { id: 'thunder', cue: 'rain', name: 'Thunder and a gust of wind', dur: 8, recipe: 'a crack and a long rolling tail under 300 Hz, then a gust',
    build(k) {
      boom(k, 0.3, { cut: 900, f0: 60, f1: 24, dur: 3, crack: 0.25, wet: 0.8 });
      for (const [t, gain] of [[0.9, 0.7], [1.7, 0.8], [2.8, 0.5], [3.9, 0.3]]) boom(k, t, { cut: 280, f0: 48, f1: 24, dur: 3, gain, att: 0.1, pan: rnd(-0.5, 0.5), wet: 0.8 });
      const n = k.nz('pink'), bp = k.filt('bandpass', 500, 0.8), g = k.gain(0); g.gain.setValueAtTime(0.0001, 2.5); g.gain.exponentialRampToValueAtTime(0.6, 4.6); g.gain.exponentialRampToValueAtTime(0.0001, 7.4);
      bp.frequency.setValueAtTime(300, 2.5); bp.frequency.exponentialRampToValueAtTime(800, 4.6); bp.frequency.exponentialRampToValueAtTime(350, 7.4); n.connect(bp); bp.connect(g); n.start(2.5, rnd(0, 3)); k.send(g, 0, 0.2);
    } },
  { id: 'fire', cue: 'fire', name: 'A building on fire', dur: 9, recipe: 'a low roar of brown noise that grows, with crackles and a few timbers going',
    build(k, dur) {
      const n = k.nz('brown'), lp = k.filt('lowpass', 500), g = k.gain(0); g.gain.setValueAtTime(0.15, 0); g.gain.linearRampToValueAtTime(0.8, dur * 0.7); k.lfo(0.7, 0.12, g.gain); k.lfo(2.3, 0.06, g.gain);
      n.connect(lp); lp.connect(g); n.start(0, rnd(0, 3)); k.send(g, 0, 0.15);
      for (let i = 0; i < dur * 14; i++) { const t = rnd(0.1, dur - 0.3); pop(k, t, { f: rnd(1500, 5000), dec: rnd(0.004, 0.02), gain: rnd(0.05, 0.3) * (0.4 + t / dur), pan: rnd(-0.6, 0.6), wet: 0.15 }); }
      for (let i = 0; i < 3; i++) boom(k, rnd(2, dur - 1.5), { cut: 400, f0: 80, f1: 40, dur: 0.6, gain: 0.35, pan: rnd(-0.4, 0.4), wet: 0.3 });
    } },
  { id: 'flame', cue: 'fire', name: 'Flame-thrower, bursts', dur: 7, recipe: 'three roaring bursts: noise band-passed at 700 Hz with a rough flutter, over a low rush',
    build(k) {
      for (const [t, len] of [[0.3, 1.6], [2.6, 1.2], [4.4, 1.9]]) {
        const n = k.nz('white'), bp = k.filt('bandpass', 700, 0.5), g = k.gain(0);
        g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.8, t + 0.12); g.gain.setValueAtTime(0.8, t + len - 0.3); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
        k.lfo(13, 0.3, g.gain); k.lfo(47, 0.15, g.gain); n.connect(bp); bp.connect(g); n.start(t, rnd(0, 3)); n.stop(t + len + 0.1);
        const b = k.nz('brown'), lp = k.filt('lowpass', 220), bg = k.gain(0); env(bg.gain, t, 0.15, 0.7, len); b.connect(lp); lp.connect(bg); b.start(t, rnd(0, 3)); b.stop(t + len + 0.4);
        k.send(g, 0.1, 0.3); k.send(bg, 0.1, 0.3);
      }
    } },
  { id: 'tracks', cue: 'engine', name: 'Tank column, far', dur: 10, recipe: 'three engines as saws near 45 Hz, a low-pass that breathes, and track clatter at 9 a second',
    build(k, dur) {
      const c = k.c, lp = k.filt('lowpass', 320), out = k.gain(0.7); k.lfo(0.15, 80, lp.frequency);
      for (const f of [41, 45.5, 48]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; k.lfo(0.3, 1.5, o.frequency); const g = k.gain(0.3); k.lfo(f / 4, 0.12, g.gain); o.connect(g); g.connect(lp); o.start(0); }
      const n = k.nz('pink'), bp = k.filt('bandpass', 160, 1), ng = k.gain(0.5); n.connect(bp); bp.connect(ng); ng.connect(lp); n.start(0, rnd(0, 3));
      lp.connect(out); k.send(out, 0, 0.2);
      for (let t = 0.1; t < dur - 0.2; t += 1 / 9 + rnd(-0.01, 0.01)) pop(k, t, { f: rnd(1800, 2600), dec: 0.02, gain: rnd(0.03, 0.09), pan: rnd(-0.3, 0.3), wet: 0.2 });
    } },
  { id: 'wind', cue: 'field', name: 'Wind', dur: 10, recipe: 'pink noise, band-pass 420 Hz drifting on two LFOs; a gust band at 1.4 kHz',
    build(k) {
      const n = k.nz('pink'), bp = k.filt('bandpass', 420, 0.6), g = k.gain(0.5);
      k.lfo(0.07, 180, bp.frequency); k.lfo(0.11, 120, bp.frequency); k.lfo(0.05, 0.25, g.gain); k.lfo(0.13, 0.15, g.gain); n.connect(bp); bp.connect(g); n.start(0, rnd(0, 3)); k.send(g, 0, 0.1);
      const w = k.nz('white'), b2 = k.filt('bandpass', 1400, 4), g2 = k.gain(0.04); k.lfo(0.04, 0.035, g2.gain); k.lfo(0.09, 300, b2.frequency); w.connect(b2); b2.connect(g2); w.start(0, rnd(0, 3)); k.send(g2, 0.3, 0.1);
    } },
  { id: 'rumble', cue: 'field', name: 'Far rumble of guns', dur: 10, recipe: 'brown noise under 60 Hz; random guns beyond the horizon, low-pass 120 Hz',
    build(k, dur) {
      const n = k.nz('brown'), lp = k.filt('lowpass', 60), g = k.gain(0.3); k.lfo(0.08, 0.15, g.gain); n.connect(lp); lp.connect(g); n.start(0, rnd(0, 3)); k.send(g, 0, 0.3);
      for (let t = rnd(0.3, 1.5); t < dur - 3; t += rnd(0.8, 3)) boom(k, t, { cut: 120, f0: 55, f1: 28, dur: 2.5, gain: rnd(0.3, 0.7), pan: rnd(-0.5, 0.5), wet: 0.7, att: 0.05 });
    } },
];

// Render one recipe: an AudioBuffer, peak at -1 dBFS, with short fades.
export async function render(recipe) {
  const c = new OfflineAudioContext(2, SR * recipe.dur, SR);
  recipe.build(kit(c), recipe.dur);
  const buf = await c.startRendering();
  let peak = 1e-9;
  for (let ch = 0; ch < 2; ch++) for (const v of buf.getChannelData(ch)) if (Math.abs(v) > peak) peak = Math.abs(v);
  const scale = 0.89 / peak, fade = SR * 0.02;
  for (let ch = 0; ch < 2; ch++) { const d = buf.getChannelData(ch); for (let i = 0; i < d.length; i++) d[i] *= scale * Math.min(1, i / fade, (d.length - i) / fade); }
  return buf;
}

// An AudioBuffer as a 16-bit WAV file.
export function wav(buf) {
  const ch = buf.numberOfChannels, n = buf.length, out = new DataView(new ArrayBuffer(44 + n * ch * 2)), str = (o, s) => [...s].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
  str(0, 'RIFF'); out.setUint32(4, 36 + n * ch * 2, true); str(8, 'WAVEfmt '); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, ch, true);
  out.setUint32(24, buf.sampleRate, true); out.setUint32(28, buf.sampleRate * ch * 2, true); out.setUint16(32, ch * 2, true); out.setUint16(34, 16, true); str(36, 'data'); out.setUint32(40, n * ch * 2, true);
  const d = [...Array(ch)].map((_, c) => buf.getChannelData(c));
  for (let i = 0, o = 44; i < n; i++) for (let c = 0; c < ch; c++, o += 2) out.setInt16(o, Math.max(-1, Math.min(1, d[c][i])) * 32767, true);
  return new Blob([out], { type: 'audio/wav' });
}
