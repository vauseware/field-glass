// The studio's waveform editor: decode, scan, draw, mark and play one sound. Grown from tools/sound-review/index.html.
// One editor serves a library take (with the clip it was cut from, and marks in that clip's seconds) or a bare clip.

import { loopPlan, fadeCurve } from '../../sound.js';
export const ac = new AudioContext();
export const FADE = 0.05; // the fades export_pools.prepare() puts on a cut
const dbfs = a => (a > 0 ? 20 * Math.log10(a) : -Infinity);
export const dbtxt = a => (a > 0 ? `${dbfs(a).toFixed(1)} dBFS` : '-inf');
export const fmt = (s, d = 3) => (s < 0 ? '-' : '') + Math.abs(s).toFixed(d);
export const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
export const h = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat(3)) if (k != null && k !== false) e.append(k);
  return e;
};

// ---------- decoding ----------

const decoded = new Map();
export const decode = url => {
  if (!decoded.has(url)) {
    const p = fetch(url).then(r => { if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.arrayBuffer(); }).then(a => ac.decodeAudioData(a)).then(prep);
    p.catch(() => decoded.delete(url));
    decoded.set(url, p);
  }
  return decoded.get(url);
};
export const forget = url => decoded.delete(url); // after the file changes on disk
// A decoded buffer with its mono peak pyramid: the largest sample of any channel, per block of 16, 256 and 4096.
export function prep(buf) {
  const n = buf.length, chans = [...Array(buf.numberOfChannels)].map((_, c) => buf.getChannelData(c));
  const lv = [16, 256, 4096].map(B => ({ B, mn: new Float32Array(Math.ceil(n / B)), mx: new Float32Array(Math.ceil(n / B)) }));
  const l0 = lv[0];
  for (let k = 0; k < l0.mn.length; k++) {
    let a = 1, b = -1;
    for (const d of chans) for (let i = k * 16, e = Math.min(n, i + 16); i < e; i++) { const v = d[i]; if (v < a) a = v; if (v > b) b = v; }
    l0.mn[k] = a; l0.mx[k] = b;
  }
  for (let j = 1; j < lv.length; j++) {
    const lo = lv[j - 1], L = lv[j], r = L.B / lo.B;
    for (let k = 0; k < L.mn.length; k++) {
      let a = 1, b = -1;
      for (let i = k * r, e = Math.min(lo.mn.length, i + r); i < e; i++) { if (lo.mn[i] < a) a = lo.mn[i]; if (lo.mx[i] > b) b = lo.mx[i]; }
      L.mn[k] = a; L.mx[k] = b;
    }
  }
  return { buf, chans, lv, sr: buf.sampleRate, n, dur: buf.duration };
}
// Min and max of samples [s0, s1), from the pyramid where a block fits.
export function range(W, s0, s1) {
  s0 = Math.max(0, Math.floor(s0)); s1 = Math.min(W.n, Math.ceil(s1));
  if (s1 <= s0) return null;
  let a = 1, b = -1;
  const L = [...W.lv].reverse().find(L => L.B * 2 <= s1 - s0);
  if (!L) { for (const d of W.chans) for (let i = s0; i < s1; i++) { if (d[i] < a) a = d[i]; if (d[i] > b) b = d[i]; } return [a, b]; }
  const k0 = Math.ceil(s0 / L.B), k1 = Math.floor(s1 / L.B);
  for (let k = k0; k < k1; k++) { if (L.mn[k] < a) a = L.mn[k]; if (L.mx[k] > b) b = L.mx[k]; }
  for (const [x, y] of [[s0, Math.min(s1, k0 * L.B)], [Math.max(s0, k1 * L.B), s1]]) for (const d of W.chans) for (let i = x; i < y; i++) { if (d[i] < a) a = d[i]; if (d[i] > b) b = d[i]; }
  return [a, b];
}
// Level and edges of a span in seconds: peak, RMS, clipped samples, and how long it sits under -40 dBFS at each end.
export function scan(W, t0 = 0, t1 = W.dur) {
  const s0 = Math.max(0, Math.round(t0 * W.sr)), s1 = Math.min(W.n, Math.round(t1 * W.sr));
  let peak = 0, sum = 0, clip = 0;
  for (const d of W.chans) for (let i = s0; i < s1; i++) { const v = Math.abs(d[i]); if (v > peak) peak = v; sum += v * v; if (v >= 0.999) clip++; }
  const rms = Math.sqrt(sum / Math.max(1, (s1 - s0) * W.chans.length)), q = 10 ** (-40 / 20), win = Math.round(W.sr * 0.01);
  const loud = i => { const r = range(W, i, i + win); return r && Math.max(-r[0], r[1]) > q; };
  let a = s0; while (a < s1 && !loud(a)) a += win;
  let b = s1; while (b > a && !loud(b - win)) b -= win;
  return { peak, rms, clip, lead: (a - s0) / W.sr, tail: (s1 - b) / W.sr };
}
// Loudness of a span in LUFS, near enough to ITU-R BS.1770 to compare takes: K-weighting by two biquads, 400 ms blocks,
// the absolute gate at -70 and the relative gate 10 LU under. The library's takes are cut to -18.
export async function lufs(W, t0 = 0, t1 = W.dur) {
  const s0 = Math.max(0, Math.round(t0 * W.sr)), n = Math.min(W.n, Math.round(t1 * W.sr)) - s0;
  if (n < W.sr * 0.4) return null;
  const oc = new OfflineAudioContext(1, n, W.sr), src = oc.createBufferSource(), mono = oc.createBuffer(1, n, W.sr), d = mono.getChannelData(0);
  for (const c of W.chans) for (let i = 0; i < n; i++) d[i] += c[s0 + i] / W.chans.length;
  const shelf = oc.createBiquadFilter(), hp = oc.createBiquadFilter();
  shelf.type = 'highshelf'; shelf.frequency.value = 1681.97; shelf.gain.value = 4; hp.type = 'highpass'; hp.frequency.value = 38.14; hp.Q.value = 0.5;
  src.buffer = mono; src.connect(shelf); shelf.connect(hp); hp.connect(oc.destination); src.start();
  const y = (await oc.startRendering()).getChannelData(0), B = Math.round(W.sr * 0.4), hop = Math.round(W.sr * 0.1), ms = [];
  for (let i = 0; i + B <= n; i += hop) { let s = 0; for (let j = i; j < i + B; j++) s += y[j] * y[j]; ms.push(s / B); }
  const L = z => -0.691 + 10 * Math.log10(z), mean = a => a.reduce((s, v) => s + v, 0) / a.length;
  const g1 = ms.filter(z => z > 0 && L(z) > -70);
  if (!g1.length) return -Infinity;
  const rel = L(mean(g1)) - 10, g2 = g1.filter(z => L(z) > rel);
  return L(mean(g2.length ? g2 : g1));
}

export function thumb(cv, W, col = css('--wave')) {
  const dpr = devicePixelRatio, w = Math.max(1, cv.clientWidth * dpr), ht = Math.max(1, cv.clientHeight * dpr), g = cv.getContext('2d');
  cv.width = w; cv.height = ht; g.fillStyle = col;
  for (let x = 0; x < w; x++) {
    const r = range(W, (x / w) * W.n, ((x + 1) / w) * W.n);
    if (r) { const y0 = ht / 2 - r[1] * ht / 2, y1 = ht / 2 - r[0] * ht / 2; g.fillRect(x, y0, 1, Math.max(1, y1 - y0)); }
  }
}

// A spectrogram of [t0, t1) as an ImageBitmap-ready canvas, 0 to 8 kHz: a voice shows as stacked wavy bands.
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = -2 * Math.PI / len, wr = Math.cos(ang), wi = Math.sin(ang);
    for (let i = 0; i < n; i += len) {
      let cr = 1, ci = 0;
      for (let k = 0; k < len / 2; k++) {
        const a = i + k, b = a + len / 2, xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
        re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
        const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t;
      }
    }
  }
}
const HANN = new Float32Array(1024).map((_, i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / 1023));
export function spectrogram(W, t0, t1, cols, rows, top = 8000) {
  const N = 1024, cv = new OffscreenCanvas(cols, rows), g = cv.getContext('2d'), img = g.createImageData(cols, rows), re = new Float32Array(N), im = new Float32Array(N);
  const bins = Math.min(N / 2, Math.floor((top / W.sr) * N)), d = W.chans[0];
  for (let x = 0; x < cols; x++) {
    const c = Math.round((t0 + ((x + 0.5) / cols) * (t1 - t0)) * W.sr) - N / 2;
    for (let i = 0; i < N; i++) { const s = c + i; re[i] = s >= 0 && s < W.n ? d[s] * HANN[i] : 0; im[i] = 0; }
    fft(re, im);
    for (let y = 0; y < rows; y++) {
      const b = Math.min(bins - 1, Math.floor(((rows - 1 - y) / rows) * bins)), db = 10 * Math.log10(re[b] * re[b] + im[b] * im[b] + 1e-12);
      const v = Math.max(0, Math.min(1, (db + 50) / 75)), o = (y * cols + x) * 4;
      img.data[o] = 255 * Math.min(1, v * 1.6); img.data[o + 1] = 255 * v * v; img.data[o + 2] = 255 * Math.max(0, 0.35 - Math.abs(v - 0.35)) * 1.2; img.data[o + 3] = 255 * Math.min(1, v * 2.2);
    }
  }
  g.putImageData(img, 0, 0);
  return cv;
}

// ---------- the editor ----------

const KEYS = [
  ['Space', 'play or stop from the playhead'], ['P', 'play the selection'], ['I O', 'in or out at the playhead'], ['L', 'loop the selection'],
  ['D', 'far filter'], ['T', 'take or source'], ['H', 'spectrum, to see a voice'], ['= - 0 S', 'zoom in, out, fit, to the selection'],
  ['← →', 'nudge the last mark 1 ms (Shift 10 ms, Alt one sample)'], ['Drag', 'a flag moves a mark; the wave selects; a click moves the playhead'],
  ['⌘/Ctrl + wheel', 'zoom at the pointer; the wheel alone scrolls'], ['Shift Space', 'play the take round its loop'],
];

// createEditor(root, { onMarks, onEdit }) builds the editor inside `root` and returns its handle. load() takes a subject:
//   { key, url, src?, lo, hi, limit, peak?, heard?, fade?, loop?, m? }
// `fade` is the take's [in, out] fade in seconds (50 ms each when it has none); `loop` its { a, b, x } in seconds of the
// take (ADR-0040). Both are edited here and kept with the marks, so Undo takes them back too; the page saves them.
// `url` is the sound as it plays; `src` the clip it was cut from, in whose seconds `lo`, `hi` and the marks are counted.
// With no `src` the marks are seconds of `url` itself. `heard` is [{ s, e, text }] in `url`'s seconds: words whisper heard.
export function createEditor(root, { onMarks = () => {}, onEdit = () => {}, onSeek = () => {}, onSaveLoop = async () => {}, toast = null } = {}) {
  const el = {};
  const seg = (id, items) => (el[id] = h('div', { class: 'seg' }, items.map(([v, text, title, on]) => h('button', { 'data-v': v, text, title, class: on ? 'on' : null }))));
  const chk = (id, text, title, on) => h('label', { title }, (el[id] = h('input', { type: 'checkbox', checked: on })), ` ${text}`);
  root.replaceChildren(
    h('div', { class: 'toolbar' },
      seg('view', [['take', 'Take', 'The shipped file, as the game plays it (T)', true], ['source', 'Source', 'The whole clip the take was cut from, before levelling (T)']]),
      (el.play = h('button', { text: '▶ Play', title: 'Space' })), (el.playSel = h('button', { text: 'Play selection', title: 'P' })),
      chk('loop', 'Loop', 'L'), chk('fades', 'Fades', 'Preview the fades a cut adds: the Fade in and Fade out below', true), chk('far', 'Far', 'D: a 1.4 kHz low-pass, roughly the far observer'),
      h('span', { class: 'sep' }), chk('spec', 'Spectrum', 'H: frequency against time, 0 to 8 kHz. A voice shows as stacked wavy bands'),
      seg('scale', [['lin', 'Linear', '', true], ['db', 'dB', 'Log amplitude, -60 to 0 dBFS']]), chk('snap', 'Snap to zero', 'Dropped marks move to the nearest zero crossing within 5 ms'),
      h('span', { class: 'sep' }),
      h('div', { class: 'seg' }, (el.zout = h('button', { text: '−', title: '-' })), (el.zin = h('button', { text: '+', title: '=' })), (el.zsel = h('button', { text: 'Selection', title: 'S' })), (el.zfit = h('button', { text: 'Fit', title: '0' }))),
      (el.zoom = h('span', { class: 'muted' }))),
    (el.over = h('canvas', { class: 'over', 'aria-label': 'Overview: click or drag to move the view' })),
    (el.wave = h('canvas', { class: 'wave', 'aria-label': 'Waveform' })),
    h('div', { class: 'readouts' },
      h('label', {}, 'In ', (el.in = h('input', { inputmode: 'decimal' }))), h('label', {}, 'Out ', (el.out = h('input', { inputmode: 'decimal' }))),
      h('label', {}, 'Length ', (el.len = h('span', { class: 'val' }))), h('label', {}, 'Playhead ', (el.ph = h('span', { class: 'val' }))),
      (el.setIn = h('button', { text: 'In at playhead', title: 'I' })), (el.setOut = h('button', { text: 'Out at playhead', title: 'O' })), (el.reset = h('button', { text: 'Reset marks', title: 'Back to the shipped span' })),
      h('label', { title: 'Seconds the cut fades in over. Cut to the marks bakes it into the take' }, 'Fade in ', (el.fi = h('input', { inputmode: 'decimal', class: 'short' })), ' s'),
      h('label', { title: 'Seconds the cut fades out over. Cut to the marks bakes it into the take' }, 'Fade out ', (el.fo = h('input', { inputmode: 'decimal', class: 'short' })), ' s')),
    (el.loopRow = h('div', { class: 'readouts loop' },
      h('b', { text: 'Loop' }),
      (el.loopA = h('button', { text: 'Loop start at playhead', title: '[ in the Take view: where each pass round the loop begins' })),
      (el.loopB = h('button', { text: 'Loop end at playhead', title: '] in the Take view: where each pass crossfades back to the start' })),
      h('label', { title: 'Seconds the end of each pass overlaps the start of the next' }, 'Crossfade ', (el.lx = h('input', { inputmode: 'decimal', class: 'short' })), ' s'),
      h('label', { title: 'How long the audition keeps it going' }, 'For ', (el.lhold = h('input', { inputmode: 'decimal', class: 'short', value: '20' })), ' s'),
      (el.loopPlay = h('button', { class: 'primary', text: '▶ Play looped', title: 'Shift+Space: the take from its start, round the loop for that long, then out through its tail' })),
      (el.loopSave = h('button', { class: 'primary', text: 'Save loop', title: 'Write the loop to the take in the library, so a cue can hold it' })),
      (el.loopClear = h('button', { text: 'No loop', title: 'Take the loop off this take' })),
      (el.loopSt = h('span', { class: 'muted' })))),
    (el.stats = h('div', { class: 'stats' })),
    h('details', { class: 'keys' }, h('summary', { text: 'Editor keys and mouse' }), h('table', {}, KEYS.map(([k, t]) => h('tr', {}, h('td', {}, k.split(' ').map(x => [h('kbd', { text: x }), ' '])), h('td', { text: t }))))));
  const { wave, over } = el;
  const E = { it: null, view: 'take', W: null, off: 0, t0: 0, t1: 1, ph: 0, last: 'in', scale: 'lin', play: null, spec: null, loud: null };
  const kept = new Map(); // marks by subject key, so a sound keeps its marks while you look at another
  const mk = () => { const m = kept.get(E.it.key); return { in: (m?.in ?? E.it.lo) - E.off, out: (m?.out ?? E.it.hi) - E.off }; };
  const fadeOf = (it = E.it) => kept.get(it.key)?.fade ?? it.fade ?? [FADE, FADE];
  const loopOf = (it = E.it) => { const m = kept.get(it.key); return m && 'loop' in m ? m.loop : it.loop ?? null; };
  const same = (p, q) => JSON.stringify(p ?? null) === JSON.stringify(q ?? null);
  // The cut differs from the take: its marks moved, or its fades changed. A changed loop is saved on its own (loopChanged).
  const changed = (it = E.it) => { const m = it && kept.get(it.key); return !!m && ((m.in != null && (Math.abs(m.in - it.lo) > 5e-4 || Math.abs(m.out - it.hi) > 5e-4)) || !same(fadeOf(it), it.fade ?? [FADE, FADE])); };
  const loopChanged = (it = E.it) => !!it && !same(loopOf(it), it.loop ?? null);
  const put = (patch, it = E.it) => kept.set(it.key, { ...kept.get(it.key), ...patch });
  function setMk(which, t, quiet) {
    const k = mk();
    k[which] = Math.max(0, Math.min(E.W.dur, t));
    if (k.in > k.out) [k.in, k.out] = which === 'in' ? [k.out, k.out] : [k.in, k.in];
    put({ in: +(k.in + E.off).toFixed(5), out: +(k.out + E.off).toFixed(5) });
    E.last = which;
    if (!quiet) { readouts(); onMarks(E.it); }
    draw();
  }
  // Tell the page what the marks were before one edit of them, so it can undo it. `before` is null for the shipped span.
  const was = () => kept.get(E.it.key) ?? null;
  const edit = (before = was()) => onEdit(E.it, before && { ...before });
  function snap(t) {
    if (!el.snap.checked) return t;
    const d = E.W.chans[0], s = Math.round(t * E.W.sr), R = Math.round(E.W.sr * 0.005);
    for (let k = 0; k <= R; k++) for (const i of [s - k, s + k]) if (i > 0 && i < E.W.n && (d[i - 1] <= 0) !== (d[i] <= 0)) return i / E.W.sr;
    return t;
  }

  async function load(it, view = 'take') {
    stop();
    E.it = it; E.W = null; E.spec = null; E.loud = null;
    el.view.hidden = !it.src;
    await show(view);
  }
  async function show(view) {
    stop();
    const it = E.it, url = view === 'source' && it.src ? it.src : it.url;
    E.view = url === it.url ? 'take' : 'source';
    E.off = E.view === 'take' && it.src ? it.lo : 0;
    for (const b of el.view.children) b.classList.toggle('on', b.dataset.v === E.view);
    E.W = null; E.spec = null; draw();
    const W = await decode(url).catch(e => { el.stats.textContent = String(e.message ?? e); return null; });
    if (E.it !== it || !W) return;
    E.W = W; E.ph = 0;
    const k = mk();
    if (E.view === 'source') { const pad = Math.max(0.5, (k.out - k.in) * 0.15); zoomTo(k.in - pad, k.out + pad); } else zoomTo(0, W.dur);
    readouts();
  }

  function zoomTo(t0, t1) {
    const W = E.W; if (!W) return;
    const minSpan = Math.max(64 / W.sr, wave.clientWidth / W.sr / 40), span = Math.min(W.dur, Math.max(minSpan, t1 - t0));
    t0 = Math.max(0, Math.min(W.dur - span, t0));
    if (t0 !== E.t0 || t0 + span !== E.t1) E.spec = null;
    E.t0 = t0; E.t1 = t0 + span;
    el.zoom.textContent = `${fmt(span, span < 1 ? 4 : 2)} s on screen`;
    draw();
  }
  const zoomBy = (f, at = (E.t0 + E.t1) / 2) => zoomTo(at - (at - E.t0) * f, at + (E.t1 - at) * f);
  const tx = t => ((t - E.t0) / (E.t1 - E.t0)) * wave.clientWidth;
  const xt = x => E.t0 + (x / wave.clientWidth) * (E.t1 - E.t0);

  const RULER = 22;
  function draw() {
    const dpr = devicePixelRatio, Wd = wave.clientWidth, Ht = wave.clientHeight;
    if (!Wd) return;
    wave.width = Wd * dpr; wave.height = Ht * dpr;
    const g = wave.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, Wd, Ht);
    const W = E.W;
    if (!W) { g.fillStyle = css('--muted'); g.font = '13px system-ui'; g.fillText(E.it ? 'Decoding…' : '', 12, 40); drawOver(); return; }
    const top = RULER, H = Ht - top, mid = top + H / 2, k = mk(), spec = el.spec.checked;
    const y = v => {
      if (E.scale === 'db') { const a = Math.abs(v), d = a > 0 ? Math.max(0, (dbfs(a) + 60) / 60) : 0; return mid - Math.sign(v) * d * (H / 2 - 2); }
      return mid - v * (H / 2 - 2);
    };
    const xi = tx(k.in), xo = tx(k.out);
    if (spec) {
      if (!E.spec) E.spec = spectrogram(W, E.t0, E.t1, Math.min(1400, Math.round(Wd)), 160);
      g.fillStyle = '#0b0d0a'; g.fillRect(0, top, Wd, H); g.imageSmoothingEnabled = true; g.drawImage(E.spec, 0, top, Wd, H);
      g.fillStyle = 'rgba(255,255,255,.55)'; g.font = '12px ui-monospace, Menlo, monospace';
      for (const f of [1000, 2000, 4000, 6000]) { const yy = top + H * (1 - f / 8000); g.fillRect(0, yy, 6, 1); g.fillText(`${f / 1000} kHz`, 9, yy + 3); }
      g.fillStyle = 'rgba(0,0,0,.5)'; g.fillRect(0, top, Math.max(0, xi), H); g.fillRect(xo, top, Math.max(0, Wd - xo), H);
    } else {
      g.fillStyle = css('--sel'); g.fillRect(xi, top, xo - xi, H);
      g.fillStyle = css('--shade'); g.fillRect(0, top, Math.max(0, xi), H); g.fillRect(xo, top, Math.max(0, Wd - xo), H);
      g.strokeStyle = css('--line'); g.lineWidth = 1; g.setLineDash([2, 3]);
      for (const d of [-6, -12, -24]) for (const s of [1, -1]) { const yy = Math.round(y(s * 10 ** (d / 20))) + 0.5; g.beginPath(); g.moveTo(0, yy); g.lineTo(Wd, yy); g.stroke(); }
      g.setLineDash([]); g.beginPath(); g.moveTo(0, Math.round(mid) + 0.5); g.lineTo(Wd, Math.round(mid) + 0.5); g.stroke();
      g.fillStyle = css('--muted'); g.font = '12px ui-monospace, Menlo, monospace';
      for (const d of [-6, -12, -24]) g.fillText(`${d}`, 3, y(10 ** (d / 20)) - 2);
      const spp = ((E.t1 - E.t0) * W.sr) / Wd, wc = css('--wave'), dc = css('--dim');
      if (spp > 1) {
        for (let x = 0; x < Wd; x++) {
          const t = xt(x), r = range(W, t * W.sr, t * W.sr + spp);
          if (!r) continue;
          g.fillStyle = t >= k.in && t <= k.out ? wc : dc;
          const ya = E.scale === 'db' ? y(Math.max(r[1], -r[0])) : y(r[1]), yb = E.scale === 'db' ? y(-Math.max(r[1], -r[0])) : y(r[0]);
          g.fillRect(x, ya, 1, Math.max(1, yb - ya));
        }
      } else {
        const s0 = Math.max(0, Math.floor(E.t0 * W.sr) - 1), s1 = Math.min(W.n, Math.ceil(E.t1 * W.sr) + 2);
        for (const [ci, d] of W.chans.entries()) {
          g.strokeStyle = wc; g.globalAlpha = ci ? 0.45 : 1; g.lineWidth = 1.2; g.beginPath();
          for (let i = s0; i < s1; i++) { const X = tx(i / W.sr), Y = y(d[i]); i === s0 ? g.moveTo(X, Y) : g.lineTo(X, Y); }
          g.stroke();
          if (spp < 0.25) { g.fillStyle = wc; for (let i = s0; i < s1; i++) { g.beginPath(); g.arc(tx(i / W.sr), y(d[i]), 2, 0, 7); g.fill(); } }
        }
        g.globalAlpha = 1;
      }
    }
    // words whisper heard, as bars along the foot
    g.font = '12px system-ui';
    for (const v of (E.view === 'take' && E.it.heard) || []) {
      const a = tx(v.s), b = tx(v.e);
      g.fillStyle = css('--bad'); g.globalAlpha = 0.25; g.fillRect(a, top, Math.max(2, b - a), H); g.globalAlpha = 1;
      g.fillRect(a, Ht - 16, Math.max(2, b - a), 16); g.fillStyle = '#fff'; g.fillText(v.text.slice(0, Math.max(3, (b - a) / 6)), a + 3, Ht - 4);
    }
    // ruler
    g.fillStyle = css('--panel'); g.fillRect(0, 0, Wd, top);
    g.strokeStyle = css('--line'); g.beginPath(); g.moveTo(0, top - 0.5); g.lineTo(Wd, top - 0.5); g.stroke();
    const steps = [1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 5e-3, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 30, 60, 120, 300];
    const step = steps.find(s => (s / (E.t1 - E.t0)) * Wd >= 80) ?? 300, dig = Math.max(0, Math.ceil(-Math.log10(step) - 1e-9));
    g.fillStyle = css('--muted'); g.strokeStyle = css('--muted'); g.font = '12px ui-monospace, Menlo, monospace';
    for (let t = Math.ceil(E.t0 / step) * step; t <= E.t1; t += step) {
      const X = Math.round(tx(t)) + 0.5; g.beginPath(); g.moveTo(X, top - 6); g.lineTo(X, top); g.stroke();
      g.fillText(`${t.toFixed(dig)} s`, X + 4, 15);
    }
    if (E.view === 'source') { // the shipped span, seen from the source
      g.strokeStyle = css('--brass'); g.setLineDash([4, 4]);
      for (const t of [E.it.lo, E.it.hi]) { const X = Math.round(tx(t)) + 0.5; g.beginPath(); g.moveTo(X, top); g.lineTo(X, Ht); g.stroke(); }
      g.setLineDash([]); g.fillStyle = css('--brass'); g.fillText('shipped', tx(E.it.lo) + 4, Ht - 20);
    }
    if (E.it.peak != null) { // an aircraft pass take's loudest moment, which the game times to the crossing
      const X = Math.round(tx(E.it.peak + E.it.lo - E.off)) + 0.5;
      g.strokeStyle = css('--warn'); g.setLineDash([1, 3]); g.beginPath(); g.moveTo(X, top); g.lineTo(X, Ht); g.stroke(); g.setLineDash([]);
      g.fillStyle = css('--warn'); g.fillText('peak', X + 3, top + 12);
    }
    { // the fades the cut will have, as ramps from the marks
      const [fi, fo] = fadeOf();
      g.strokeStyle = css('--brass'); g.fillStyle = css('--mark'); g.lineWidth = 1.5;
      for (const [x0, x1, up] of [[xi, tx(k.in + fi), true], [tx(k.out - fo), xo, false]]) {
        g.beginPath(); g.moveTo(x0, up ? Ht : top); g.lineTo(x1, up ? top : Ht); g.lineTo(up ? x0 : x1, top); g.closePath(); g.fill();
        g.beginPath(); g.moveTo(x0, up ? Ht : top); g.lineTo(x1, up ? top : Ht); g.stroke();
      }
      g.lineWidth = 1;
    }
    const L = loopOf();
    if (L && (E.view === 'take' || E.it.src)) { // the loop, in the take's seconds; in the Source view, from where the take begins
      const o = E.view === 'take' ? 0 : E.it.lo, xa = tx(L.a + o), xb = tx(L.b + o);
      g.fillStyle = 'rgba(120, 170, 230, .16)'; g.fillRect(xa, top, tx(L.a + L.x + o) - xa, H); g.fillRect(tx(L.b - L.x + o), top, xb - tx(L.b - L.x + o), H);
      g.strokeStyle = '#78aae6'; g.lineWidth = 2; g.setLineDash([6, 4]);
      for (const X of [xa, xb]) { g.beginPath(); g.moveTo(Math.round(X) + 0.5, top); g.lineTo(Math.round(X) + 0.5, Ht); g.stroke(); }
      g.setLineDash([]); g.lineWidth = 1; g.fillStyle = '#78aae6'; g.font = '600 12px system-ui';
      g.fillText('LOOP START', xa + 5, Ht - 8); g.fillText('LOOP END', xb - g.measureText('LOOP END').width - 5, Ht - 8);
    }
    for (const [which, X, col] of [['in', xi, css('--in')], ['out', xo, css('--out')]]) {
      g.strokeStyle = col; g.lineWidth = E.last === which ? 2 : 1.5; g.beginPath(); g.moveTo(X, 0); g.lineTo(X, Ht); g.stroke();
      g.fillStyle = col; const fw = 36;
      g.fillRect(which === 'in' ? X : X - fw, 0, fw, 18);
      g.fillStyle = css('--panel'); g.font = '600 12px system-ui'; g.fillText(which.toUpperCase(), (which === 'in' ? X : X - fw) + 6, 13);
    }
    g.lineWidth = 1;
    const P = Math.round(tx(E.ph)) + 0.5;
    g.strokeStyle = spec ? '#fff' : css('--ink'); g.beginPath(); g.moveTo(P, 0); g.lineTo(P, Ht); g.stroke();
    drawOver();
  }
  function drawOver() {
    const dpr = devicePixelRatio, Wd = over.clientWidth, Ht = over.clientHeight, W = E.W;
    if (!Wd) return;
    over.width = Wd * dpr; over.height = Ht * dpr;
    const g = over.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, Wd, Ht);
    if (!W) return;
    const k = mk(), X = t => (t / W.dur) * Wd;
    g.fillStyle = css('--wave');
    for (let x = 0; x < Wd; x++) {
      const r = range(W, (x / Wd) * W.n, ((x + 1) / Wd) * W.n);
      if (r) { const a = Ht / 2 - r[1] * (Ht / 2 - 1), b = Ht / 2 - r[0] * (Ht / 2 - 1); g.fillRect(x, a, 1, Math.max(1, b - a)); }
    }
    g.fillStyle = css('--shade'); g.fillRect(0, 0, X(k.in), Ht); g.fillRect(X(k.out), 0, Wd - X(k.out), Ht);
    g.strokeStyle = css('--brass'); g.lineWidth = 2; g.strokeRect(X(E.t0) + 1, 1, Math.max(3, X(E.t1) - X(E.t0) - 2), Ht - 2);
    g.lineWidth = 1;
    for (const [t, c] of [[k.in, '--in'], [k.out, '--out'], [E.ph, '--ink']]) { g.strokeStyle = css(c); g.beginPath(); g.moveTo(Math.round(X(t)) + 0.5, 0); g.lineTo(Math.round(X(t)) + 0.5, Ht); g.stroke(); }
  }

  let loudJob = 0;
  function readouts() {
    if (!E.W) return;
    const k = mk(), W = E.W, f = fadeOf(), L = loopOf();
    if (document.activeElement !== el.fi) el.fi.value = fmt(f[0], 3);
    if (document.activeElement !== el.fo) el.fo.value = fmt(f[1], 3);
    el.loopRow.hidden = !E.it.m; // a library take; a clip being cut has no loop yet
    for (const b of [el.loopA, el.loopB]) b.disabled = E.view !== 'take';
    if (document.activeElement !== el.lx) el.lx.value = L ? fmt(L.x, 2) : '';
    el.loopClear.disabled = !L; el.loopSave.hidden = !loopChanged(); el.loopSave.disabled = false;
    el.loopSt.textContent = L ? `${fmt(L.a, 2)} to ${fmt(L.b, 2)} s of the take${loopChanged() ? ' · not saved' : ''}` : 'none: the take plays once';
    el.loopSt.className = loopChanged() ? 'warn' : 'muted';
    if (document.activeElement !== el.in) el.in.value = fmt(k.in, 4);
    if (document.activeElement !== el.out) el.out.value = fmt(k.out, 4);
    el.len.textContent = `${fmt(k.out - k.in)} s`; el.ph.textContent = `${fmt(E.ph)} s`;
    const s = scan(W, k.in, k.out), stat = (l, v, cls) => h('span', {}, `${l} `, h('b', { text: v, class: cls }));
    const loud = (el.loudEl = h('b', { text: '…' }));
    el.stats.replaceChildren(h('span', {}, 'Selection loudness ', loud), stat('peak', dbtxt(s.peak)), stat('RMS', dbtxt(s.rms)), stat('clipped', String(s.clip), s.clip ? 'bad' : null),
      stat('quiet at start', `${s.lead.toFixed(2)} s`), stat('at end', `${s.tail.toFixed(2)} s`),
      stat('file', `${W.sr} Hz, ${W.chans.length === 1 ? 'mono' : `${W.chans.length} ch`}, ${W.dur.toFixed(3)} s`),
      ...(E.view === 'source' || !E.it.src ? [h('span', { text: 'not levelled: a cut sets the take to -18 LUFS' })] : []));
    const job = ++loudJob;
    lufs(W, k.in, k.out).then(v => {
      if (job !== loudJob) return;
      E.loud = v;
      loud.textContent = v == null ? 'too short to measure' : `${v.toFixed(1)} LUFS`;
      if (v != null && E.view === 'take' && E.it.src && Math.abs(v + 18) > 2.5) loud.className = 'warn';
    });
  }
  const parseT = v => { const n = parseFloat(String(v).replace(',', '.')); return Number.isFinite(n) ? n : null; };
  for (const which of ['in', 'out']) el[which].addEventListener('change', e => { const t = parseT(e.target.value); if (t != null) { edit(); setMk(which, t); } e.target.blur(); });
  el.setIn.onclick = () => { edit(); setMk('in', snap(E.ph)); };
  el.setOut.onclick = () => { edit(); setMk('out', snap(E.ph)); };
  el.reset.onclick = () => { if (!E.it) return; if (was()) edit(); const { in: _i, out: _o, ...rest } = kept.get(E.it.key) ?? {}; kept.set(E.it.key, rest); readouts(); draw(); onMarks(E.it); };
  // Fades: seconds, each from 5 ms to 5 s, together no longer than the cut.
  for (const [i, inp] of [[0, el.fi], [1, el.fo]]) inp.addEventListener('change', e => {
    const v = parseT(e.target.value), k = mk(), f = [...fadeOf()];
    if (v != null) { f[i] = Math.round(Math.max(0.005, Math.min(5, v, k.out - k.in - f[1 - i])) * 1000) / 1000; edit(); put({ fade: f }); onMarks(E.it); }
    readouts(); draw(); e.target.blur();
  });
  // The loop, in seconds of the take as it is now: set in the Take view.
  function setLoop(patch) {
    if (E.view !== 'take') return toast?.('Loop points are set in the Take view (T)');
    const L = { ...(loopOf() ?? { a: 0, b: E.W.dur, x: 0.5 }), ...patch };
    if (L.a > L.b) [L.a, L.b] = [L.b, L.a];
    L.x = Math.max(0.02, Math.min(L.x, (L.b - L.a) / 2));
    for (const k of ['a', 'b', 'x']) L[k] = Math.round(L[k] * 1000) / 1000;
    edit(); put({ loop: L }); readouts(); draw();
  }
  el.loopA.onclick = () => setLoop({ a: snap(E.ph) });
  el.loopB.onclick = () => setLoop({ b: snap(E.ph) });
  el.lx.addEventListener('change', e => { const v = parseT(e.target.value); if (v != null && loopOf()) setLoop({ x: v }); else readouts(); e.target.blur(); });
  el.loopClear.onclick = () => { if (!loopOf()) return; edit(); put({ loop: null }); readouts(); draw(); };
  el.loopPlay.onclick = () => (E.play?.plan ? stop() : playLooped());
  el.loopSave.onclick = async () => { const it = E.it; el.loopSave.disabled = true; try { await onSaveLoop(it, loopOf(it)); } finally { if (E.it === it) readouts(); } };
  el.view.addEventListener('click', e => { if (e.target.dataset?.v) show(e.target.dataset.v); });
  el.scale.addEventListener('click', e => { if (!e.target.dataset?.v) return; E.scale = e.target.dataset.v; for (const b of el.scale.children) b.classList.toggle('on', b.dataset.v === E.scale); draw(); });
  el.spec.addEventListener('change', draw);
  el.zin.onclick = () => zoomBy(0.5); el.zout.onclick = () => zoomBy(2); el.zfit.onclick = () => zoomTo(0, E.W?.dur ?? 1);
  el.zsel.onclick = () => { const k = mk(), p = (k.out - k.in) * 0.05; zoomTo(k.in - p, k.out + p); };

  let drag = null;
  wave.addEventListener('pointerdown', e => {
    if (!E.W) return;
    const x = e.offsetX, k = mk(), near = w => Math.abs(tx(k[w]) - x) <= 7 || (e.offsetY < 16 && (w === 'in' ? x >= tx(k.in) && x <= tx(k.in) + 30 : x <= tx(k.out) && x >= tx(k.out) - 30));
    const which = near('in') && near('out') ? (x < tx(k.in) ? 'in' : 'out') : near('in') ? 'in' : near('out') ? 'out' : null;
    drag = which ? { mark: which, before: was() } : { x0: x, t0: xt(x), sel: false, before: was() };
    wave.setPointerCapture(e.pointerId);
  });
  wave.addEventListener('pointermove', e => {
    if (!E.W) return;
    const x = e.offsetX, k = mk();
    wave.style.cursor = drag?.mark || [k.in, k.out].some(t => Math.abs(tx(t) - x) <= 7) ? 'ew-resize' : 'crosshair';
    if (!drag) return;
    if (drag.mark) { setMk(drag.mark, xt(x), true); return; }
    if (Math.abs(x - drag.x0) > 6) drag.sel = true;
    if (drag.sel) {
      const a = Math.min(drag.t0, xt(x)), b = Math.max(drag.t0, xt(x));
      put({ in: +(Math.max(0, a) + E.off).toFixed(5), out: +(Math.min(E.W.dur, b) + E.off).toFixed(5) }); E.last = x < drag.x0 ? 'in' : 'out';
      draw();
    }
  });
  wave.addEventListener('pointerup', e => {
    if (!drag) return;
    if (drag.mark || drag.sel) edit(drag.before);
    if (drag.mark) setMk(drag.mark, snap(xt(e.offsetX)));
    else if (drag.sel) { const k = mk(); setMk('in', snap(k.in), true); setMk('out', snap(k.out)); }
    else { onSeek(E.it, E.ph); seek(xt(e.offsetX)); }
    drag = null;
  });
  wave.addEventListener('wheel', e => {
    if (!E.W) return;
    e.preventDefault();
    if (e.ctrlKey || e.metaKey) zoomBy(Math.exp(e.deltaY * 0.005), xt(e.offsetX));
    else { const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY, span = E.t1 - E.t0; zoomTo(E.t0 + (d / wave.clientWidth) * span, E.t1 + (d / wave.clientWidth) * span); }
  }, { passive: false });
  let overDrag = false;
  const overMove = e => { if (!E.W) return; const t = (e.offsetX / over.clientWidth) * E.W.dur, half = (E.t1 - E.t0) / 2; zoomTo(t - half, t + half); };
  over.addEventListener('pointerdown', e => { overDrag = true; over.setPointerCapture(e.pointerId); overMove(e); });
  over.addEventListener('pointermove', e => { if (overDrag) overMove(e); });
  over.addEventListener('pointerup', () => { overDrag = false; });
  new ResizeObserver(() => { if (E.W) { E.spec = null; zoomTo(E.t0, E.t1); } }).observe(wave);

  // ---------- playback ----------
  function seek(t) {
    const was = E.play && !E.play.sel;
    stop(); E.ph = Math.max(0, Math.min(E.W.dur, t)); el.ph.textContent = `${fmt(E.ph)} s`; draw();
    if (was) play();
  }
  function play(sel = false) {
    if (!E.W) return;
    stop(); ac.resume();
    const k = mk(), loop = sel && el.loop.checked;
    let a = sel ? k.in : E.ph, b = sel ? k.out : E.W.dur;
    if (!sel && a >= b - 0.01) a = E.ph = 0;
    const src = ac.createBufferSource(), g = ac.createGain(), lp = ac.createBiquadFilter(), now = ac.currentTime + 0.02;
    src.buffer = E.W.buf; lp.type = 'lowpass'; lp.frequency.value = el.far.checked ? 1400 : 22000; lp.Q.value = 0.5;
    src.connect(g); g.connect(lp); lp.connect(ac.destination);
    const [FI, FO] = fadeOf();
    if (sel && el.fades.checked && b - a > FI + FO) {
      if (loop) { src.loop = true; src.loopStart = a; src.loopEnd = b; }
      const len = b - a, reps = loop ? 200 : 1;
      g.gain.setValueAtTime(0, now);
      for (let r = 0; r < reps; r++) { const s = now + r * len; g.gain.linearRampToValueAtTime(1, s + FI); g.gain.setValueAtTime(1, s + len - FO); g.gain.linearRampToValueAtTime(0, s + len); }
    } else if (loop) { src.loop = true; src.loopStart = a; src.loopEnd = b; }
    src.start(now, a, loop ? undefined : b - a);
    E.play = { src, at: now, a, b, sel, loop };
    src.onended = () => { if (E.play?.src === src) { E.play = null; el.play.textContent = '▶ Play'; draw(); } };
    el.play.textContent = '■ Stop';
    requestAnimationFrame(tick);
  }
  function stop() {
    if (!E.play) return;
    const p = E.play; E.play = null;
    for (const x of p.srcs ?? [p.src]) try { x.stop(); } catch {}
    el.play.textContent = '▶ Play'; el.loopPlay.textContent = '▶ Play looped';
  }
  // The take as the game holds it (sound.js loopPlan, ADR-0040): from its start, round the loop, out through its tail.
  function playLooped() {
    if (!E.W) return;
    if (E.view !== 'take') return show('take').then(playLooped);
    const L = loopOf();
    if (!L) { el.loopSt.textContent = 'set a loop start and end first'; el.loopSt.className = 'warn'; return; }
    stop(); ac.resume();
    const hold = Math.max(2, Math.min(120, parseT(el.lhold.value) ?? 20)), plan = loopPlan(E.W.dur, L, hold), now = ac.currentTime + 0.05;
    const lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = el.far.checked ? 1400 : 22000; lp.Q.value = 0.5; lp.connect(ac.destination);
    const srcs = plan.map(p => {
      const src = ac.createBufferSource(), g = ac.createGain(); src.buffer = E.W.buf; src.connect(g); g.connect(lp);
      g.gain.value = p.fin ? 0 : 1;
      if (p.fin) g.gain.setValueCurveAtTime(fadeCurve(true), now + p.at, p.fin);
      if (p.fout) g.gain.setValueCurveAtTime(fadeCurve(false), now + p.at + (p.to - p.from) - p.fout, p.fout);
      src.start(now + p.at, p.from, p.to - p.from); return src;
    });
    const last = plan.at(-1);
    E.play = { srcs, src: srcs[0], at: now, a: 0, b: E.W.dur, plan, end: last.at + last.to - last.from };
    el.loopPlay.textContent = '■ Stop'; el.play.textContent = '■ Stop';
    requestAnimationFrame(tick);
  }
  function tick() {
    const p = E.play; if (!p) return;
    const t = Math.max(0, ac.currentTime - p.at), len = p.b - p.a;
    if (p.plan) { // a looped audition: the playhead is in the pass now sounding, the newest that has started
      const g = [...p.plan].reverse().find(g => g.at <= t) ?? p.plan[0];
      if (t > p.end) { stop(); draw(); return; }
      E.ph = Math.min(g.to, g.from + (t - g.at));
      el.loopSt.textContent = `${fmt(t, 1)} of ${fmt(p.end, 1)} s · pass ${p.plan.indexOf(g) + 1} of ${p.plan.length}`;
    } else
    E.ph = p.loop ? p.a + (t % len) : Math.min(p.b, p.a + t);
    if (E.ph > E.t1 || E.ph < E.t0) { const span = E.t1 - E.t0; zoomTo(E.ph - span * 0.1, E.ph + span * 0.9); } else draw();
    el.ph.textContent = `${fmt(E.ph)} s`;
    requestAnimationFrame(tick);
  }
  el.play.onclick = () => (E.play ? stop() : play());
  el.playSel.onclick = () => play(true);
  el.far.addEventListener('change', () => { if (E.play) play(E.play.sel); });

  // A key press the page did not use itself. True when the editor took it.
  function key(e) {
    if (!E.W) return false;
    const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    if (k === ' ' && e.shiftKey) E.play ? stop() : playLooped();
    else if (k === ' ') E.play ? stop() : play();
    else if (k === 'p') play(true);
    else if (k === 'i') { edit(); setMk('in', snap(E.ph)); }
    else if (k === 'o') { edit(); setMk('out', snap(E.ph)); }
    else if (k === 'l') el.loop.checked = !el.loop.checked;
    else if (k === 'd') { el.far.checked = !el.far.checked; el.far.dispatchEvent(new Event('change')); }
    else if (k === 'h') { el.spec.checked = !el.spec.checked; draw(); }
    else if (k === 't') { if (E.it.src) show(E.view === 'take' ? 'source' : 'take'); }
    else if (k === '=' || k === '+') zoomBy(0.5);
    else if (k === '-' || k === '_') zoomBy(2);
    else if (k === '0') zoomTo(0, E.W.dur);
    else if (k === 's') el.zsel.click();
    else if (k === 'ArrowLeft' || k === 'ArrowRight') { edit(); setMk(E.last, mk()[E.last] + (k === 'ArrowLeft' ? -1 : 1) * (e.altKey ? 1 / E.W.sr : e.shiftKey ? 0.01 : 0.001)); }
    else return false;
    e.preventDefault();
    return true;
  }
  return {
    load, show, play, stop, key, changed, draw, E,
    marks: (it = E.it) => { const m = kept.get(it.key); return { in: m?.in ?? it.lo, out: m?.out ?? it.hi, fade: fadeOf(it) }; },
    loopOf, loopChanged, playLooped,
    setHold: v => { if (v) el.lhold.value = String(v); },
    clearMarks: it => kept.delete(it.key),
    seek: t => { if (E.W) seek(t); },
    setMarks: (it, m) => { if (m) kept.set(it.key, m); else kept.delete(it.key); if (E.it?.key === it.key && E.W) { readouts(); draw(); onMarks(E.it); } },
    setHeard: heard => { if (E.it) { E.it.heard = heard; draw(); } },
    get playing() { return !!E.play; },
  };
}
