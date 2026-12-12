// The sound studio page. Four tabs over one bench: Scripted (every sound a narrator's words call for), Gaps (the ones
// with nothing to play), Background (every take in the library, and the clips downloaded but never cut) and Finish.
// What the page changes it changes through the server beside it (server.mjs). See README.md.

import { ERAS, LAYERS, LOOP, loopPlan, playable, audit } from '../../sound.js';
import { ac, h, fmt, decode, forget, scan, lufs, thumb, createEditor } from './wave.js';
import { RECIPES, render as renderSynth, wav } from './synth.js';

const ROOT = '../../', TARGET = 6;
const $ = s => document.querySelector(s);
const ERA_NAMES = { common: 'Every war', flintlock: 'Flintlock', percussion: 'Percussion', 'great-war': 'World War I', ww2: 'World War II' };
const HELD = new Set(['air', 'blast', 'hooves', 'transport', 'field']); // cues the map still plays by itself in a scripted battle
const REASONS = ['voice audible', 'wrong sound', 'background noise', 'recorded too close', 'poor quality', 'modern sound in it'];
const CUE_NAMES = ['volley', 'scatter', 'mg', 'gun', 'heavy', 'blast', 'grenade', 'rocket', 'drum', 'bugle', 'cheer', 'march', 'hooves', 'engine', 'wheels', 'rain', 'fire', 'field', 'air', 'transport'];

// ---------- talking to the server ----------

async function call(name, body) {
  const r = await fetch(`/api/${name}`, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: `${name}: ${r.status}` }));
  if (!r.ok) throw new Error(j.error ?? `${name}: ${r.status}`);
  return j;
}
const getJSON = async url => { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.json(); };
let toastTimer;
function toast(text, err = false, hold = false) {
  const t = $('#toast'); t.textContent = text; t.className = err ? 'err' : ''; t.hidden = false; t.onclick = null;
  clearTimeout(toastTimer); if (!hold) toastTimer = setTimeout(() => { t.hidden = true; }, err ? 9000 : 2600);
}
// Run a change, say what happened, and never leave a failure unseen.
async function act(label, fn) {
  toast(`${label}…`, false, true);
  try { const r = await fn(); toast(`${label}: done`); return r; } catch (e) { toast(`${label}: ${e.message}`, true); return null; }
}

// ---------- what is on disk ----------

const D = { index: [], lib: {}, sources: {}, battles: [], spoken: [], state: { cues: {}, takes: {} }, clips: [], cues: [], takes: [], byKey: new Map() };
const eras = ['common', ...new Set(Object.values(ERAS))];
const loadLib = async () => { D.lib = Object.fromEntries(await Promise.all(eras.map(async e => [e, await getJSON(`${ROOT}sounds/${e}/manifest.json`).catch(() => [])]))); D.sources = await getJSON(`${ROOT}tools/sound-review/sources.json`).catch(() => ({})); };
const loadBattle = async i => { D.battles[i] = { ...D.index[i], b: await getJSON(`${ROOT}battles/${D.index[i].id}/battle.json`) }; };

async function loadAll() {
  D.index = await getJSON(`${ROOT}battles/index.json`);
  await Promise.all([loadLib(), ...D.index.map((_, i) => loadBattle(i)),
    (async () => { D.spoken = await Promise.all(D.index.map(e => fetch(`${ROOT}battles/${e.id}/audio/manifest.json`).then(r => (r.ok ? r.json() : null)).catch(() => null))); })(),
    (async () => { D.state = await call('state'); D.state.cues ??= {}; D.state.takes ??= {}; })(),
    (async () => { D.clips = (await call('clips')).clips; })()]);
  derive();
}
const sameTrim = (a, b) => !!a && !!b && Math.abs(a[0] - b[0]) < 1e-3 && Math.abs(a[1] - b[1]) < 1e-3;

// The rows the page works on, from what was read: every take, and every scripted sound with its standing.
function derive() {
  const old = new Map(D.takes.map(t => [t.key, t]));
  D.takes = []; D.byKey = new Map();
  for (const era of eras) for (const m of D.lib[era]) {
    if (!m.file) continue;
    const key = `${era}/${m.file}`, clip = D.sources[key] ?? null;
    const it = { key, era, m, clip, url: `${ROOT}sounds/${key}`, src: clip ? `${ROOT}tools/sound-audition/${clip}` : null, lo: m.trim?.[0] ?? 0, hi: m.trim?.[1] ?? m.seconds,
      limit: m.cue === 'air' || m.cue === 'transport' ? 30 : 10, peak: m.peak, fade: m.fade ?? null, loop: m.loop ?? null, cues: [], layers: [], flags: old.get(key)?.flags ?? null,
      what: [m.kit?.toUpperCase(), m.aircraft ?? m.equipment ?? m.title].filter(Boolean).join(' · ') };
    it.heard = D.state.takes[key]?.heard ?? null;
    D.takes.push(it); D.byKey.set(key, it);
  }
  for (const { id, war, b } of D.battles) for (const { dir, m } of playable(D.lib, ERAS[war], b)) { const it = D.byKey.get(`${dir}/${m.file}`); if (it && HELD.has(m.cue)) it.layers.push(id); }
  D.cues = [];
  D.battles.forEach((e, bi) => (e.b.events ?? []).forEach((ev, i) => (ev.cues ?? []).forEach((c, k) => {
    if (!c.sound && !c.take) return;
    const row = { id: `${e.id}|${i}|${c.at}`, bi, battle: e, era: ERAS[e.war], i, k, c, ev, take: c.take ? D.byKey.get(c.take) ?? null : null };
    row.s = D.spoken[bi]?.chapters?.[i]?.cues?.[k]?.at === c.at ? D.spoken[bi].chapters[i].cues[k].s : null;
    const rec = D.state.cues[row.id];
    row.status = !c.take ? 'gap' : !row.take ? 'missing' : row.take.m.parked ? 'parked' : rec?.final === c.take && sameTrim(rec.trim, row.take.m.trim) && (rec.shift ?? 0) === (c.shift ?? 0) ? 'final' : rec?.final ? 'lapsed' : 'open';
    row.text = [e.name, ev.title, c.at, c.sound, c.take, row.take?.what].join(' ').toLowerCase();
    if (row.take) row.take.cues.push(row);
    D.cues.push(row);
  })));
  for (const it of D.takes) {
    const rec = D.state.takes[it.key];
    it.role = it.cues.length ? 'scripted' : it.layers.length ? 'layer' : 'idle';
    it.status = it.m.parked ? 'parked' : rec?.verdict === 'keep' && sameTrim(rec.trim, it.m.trim) ? 'kept' : 'open';
    it.text = [it.key, it.m.equipment, it.m.title, it.m.author, it.m.aircraft, it.m.kit, it.m.cue, it.m.note, it.m.parked, it.clip].join(' ').toLowerCase();
  }
  clipText(D.clips);
  overall();
}
// The server lists clips oldest first (refs, refs2 … refs9, each in the order it was filed); the lists show the newest
// first, so a clip just filed is at the top.
const newestFirst = clips => [...clips].reverse();
function clipText(clips) {
  const used = new Set(Object.values(D.sources));
  for (const c of clips) { c.used = used.has(c.clip); c.text = [c.clip, c.title, c.name, c.author, c.username, c.equipment, c.family, c.note, c.row].join(' ').toLowerCase(); }
}
function overall() {
  const n = D.cues.length, f = D.cues.filter(r => r.status === 'final').length, g = D.cues.filter(r => ['gap', 'missing', 'parked'].includes(r.status)).length;
  const bg = D.takes.filter(t => t.role !== 'scripted'), done = bg.filter(t => t.status !== 'open').length;
  $('#overall').replaceChildren(h('span', {}, h('b', { text: `${f}` }), ` of ${n} scripted sounds final`), h('span', { class: 'bar' }, h('i', { style: `width:${(100 * f) / Math.max(1, n)}%` })),
    h('span', { class: g ? 'bad' : 'good', text: g ? `${g} gaps` : 'no gaps' }), h('span', { text: `· background ${done} of ${bg.length} heard` }));
}
// After a change on disk: read again what it touched, and draw again.
async function refresh({ battles = [], lib = false } = {}) {
  await Promise.all([lib ? loadLib() : null, ...battles.map(id => loadBattle(D.index.findIndex(e => e.id === id))), (async () => { D.state = await call('state'); })()]);
  const cueId = S.cue?.id, takeKey = S.take?.key;
  derive();
  S.cue = D.cues.find(r => r.id === cueId) ?? null;
  S.take = D.byKey.get(takeKey) ?? null;
  renderBattles(); renderList(); renderBench();
}
// A clip filed while the page is open, by another session or by studio.py, shows up without a reload: a reload would
// empty the list of steps Undo takes back. The page asks again every few seconds while it is seen, and when it is
// looked at again, and draws only the clip lists, so a span being marked on the bench is not disturbed.
let askingClips = false;
async function newClips() {
  if (askingClips || document.hidden) return;
  askingClips = true;
  try {
    const had = new Map(D.clips.map(c => [c.clip, c])), clips = (await call('clips')).clips, fresh = clips.filter(c => !had.has(c.clip));
    if (!fresh.length) return;
    clipText(fresh);
    D.clips = clips.map(c => had.get(c.clip) ?? c); // the clips already shown keep their objects, and the bench its open clip
    if (S.tab === 'background' && S.bgRole === 'clips') renderList();
    P.refill?.();
    // The notice stays a while and opens the newest clip on the bench, as a click on its row would: new clips sit at
    // the end of a long list.
    const name = c => c.title ?? c.name ?? c.clip, last = D.clips.find(c => c.clip === fresh.at(-1).clip);
    toast(`${fresh.length === 1 ? `New clip: ${name(fresh[0])}` : `${fresh.length} new clips: ${fresh.map(name).join(' · ')}`} · click to open${fresh.length > 1 ? ' the last' : ''}`);
    const t = $('#toast');
    t.classList.add('link'); t.onclick = () => { t.hidden = true; openClip(last); };
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 15000);
  } catch { /* the server is away for a moment: the next ask tries again */ } finally { askingClips = false; }
}

// ---------- state of the page ----------

const S = { tab: 'scripted', battle: null, filter: 'all', q: '', bgRole: 'background', bgStatus: '', bgEra: '', cue: null, take: null, cand: null, clip: null, swap: 'library', rejecting: false, shown: [], search: { q: '', results: [], busy: false }, synth: null };
const edRoot = h('div'), editor = createEditor(edRoot, { onEdit: markEdit, onSeek: (it, t) => did('the click on the waveform', () => { if (subject()?.key === it.key) editor.seek(t); }), onLoop: saveLoop }), editorNodes = [...edRoot.childNodes]; // one editor, whose nodes move with the bench
let edHost = null;

// The sound on the bench: a clip being cut, else a take being tried, else the cue's own take (or the take picked on Background).
const subject = () => S.clip ?? S.cand ?? (S.tab === 'background' ? S.take : S.cue?.take) ?? null;

// ---------- undo ----------

// Each change the page makes leaves the way back here. Undo takes the last one. Reloading the page empties the list.
const U = [];
let undoing = false;
function did(label, undo, tag = null) { U.push({ label, undo, tag, at: Date.now() }); if (U.length > 60) U.shift(); undoBtn(); }
function undoBtn() { const b = $('#undo'), last = U.at(-1); b.disabled = !last && N.id == null; b.title = last ? `Z: undo “${last.label}”` : 'Z: nothing to undo'; }
async function undo() {
  if (undoing) return;
  if (N.id != null) { clearTimeout(N.timer); N.id = null; renderBench(); undoBtn(); return toast('Undone: the move against the words'); } // a nudge not saved yet
  const u = U.pop(); undoBtn();
  if (!u) return toast('Nothing to undo');
  undoing = true;
  try { await u.undo(); toast(`Undone: ${u.label}`); } catch (e) { toast(`Could not undo “${u.label}”: ${e.message}`, true); } finally { undoing = false; }
}
// A run of small moves of the same sound's marks, by the arrow keys say, is one step back.
function markEdit(it, before) {
  const last = U.at(-1), tag = `marks ${it.key}`;
  if (last?.tag === tag && Date.now() - last.at < 700) { last.at = Date.now(); return; }
  did(`the marks on ${it.key ?? 'the clip'}`, () => { editor.setMarks(it, before); if (subject()?.key === it.key) renderBench(); }, tag);
}
// The loop overlap is the take's own, kept in its manifest as soon as it is set. A clip has to be cut into a take first.
async function saveLoop(it, x) {
  if (!it.m) return toast('The overlap is kept once the clip is a take: cut it first, then set it');
  const before = it.m.loop ?? null; if ((x ?? null) === before) return;
  const put = async v => { await call('loop', { key: it.key, loop: v }); editor.setMarks(it, (({ x, ...m }) => (Object.keys(m).length ? m : null))(editor.kept(it) ?? {})); await refresh({ lib: true }); return true; };
  if (await act(x == null ? `No loop overlap on ${it.key}` : `Loop overlap ${x} s on ${it.key}`, () => put(x))) did(`the loop overlap on ${it.key}`, () => put(before));
}
const rowOf = id => D.cues.find(r => r.id === id);
const inverse = pairs => pairs.map(([r, set]) => [r.id, Object.fromEntries(Object.keys(set).map(k => [k, r.c[k] ?? null]))]);
const putBack = (label, inv) => editCues(label, inv.map(([id, set]) => [rowOf(id), set]).filter(([r]) => r), false);

// ---------- a scripted sound's place against its words (ADR-0039) ----------

// The shift on the bench: the cue's own until a nudge, then the nudged one, saved a moment after the last nudge.
const N = { id: null, v: 0, timer: null };
const shiftOf = r => (N.id === r.id ? N.v : r.c.shift ?? 0);
function nudge(d, abs = false) {
  const r = S.cue; if (!r?.take) return toast('A sound with no take has nothing to move', true);
  const v = Math.max(-5, Math.min(5, +((abs ? 0 : shiftOf(r)) + d).toFixed(2)));
  N.id = r.id; N.v = v; clearTimeout(N.timer); N.timer = setTimeout(saveShift, 1500); undoBtn();
  const el = $('#shift-val'); if (el) { el.textContent = shiftText(v); el.className = 'val pending'; }
  if (r.s != null) inContext();
}
const shiftText = v => (v === 0 ? 'on its words' : `${Math.abs(v).toFixed(2)} s ${v > 0 ? 'after' : 'before'} its words`);
async function saveShift() {
  clearTimeout(N.timer);
  const r = D.cues.find(x => x.id === N.id), v = N.v; N.id = null; undoBtn();
  if (!r || v === (r.c.shift ?? 0)) return;
  await editCues('Move the sound', [[r, { shift: v || null }]]);
}

// ---------- quick listening ----------

let quick = null;
function hush() { if (quick) { for (const n of quick.nodes) try { n.stop(); } catch {} quick = null; } editor.stop(); if (previewEl) previewEl.pause(); }
async function listen(url, { a = 0, b, gainDb = 0, far = false } = {}) {
  hush(); await ac.resume();
  const W = await decode(url), src = ac.createBufferSource(), g = ac.createGain(), lp = ac.createBiquadFilter();
  src.buffer = W.buf; g.gain.value = 10 ** (gainDb / 20); lp.type = 'lowpass'; lp.frequency.value = far ? 1400 : 22000;
  src.connect(g); g.connect(lp); lp.connect(ac.destination); src.start(0, a, b != null ? b - a : undefined);
  quick = { nodes: [src] };
}
// A scripted sound as the viewer meets it: the narrator's line from a few seconds before the cue's words, with the take
// coming in on them at the scripted layer's level. The level a clip not yet cut would get is worked out from its loudness.
async function inContext() {
  const row = S.cue, sub = subject();
  if (!row || !sub) return toast('Nothing to play here yet: pick a take first', true);
  const line = D.spoken[row.bi]?.chapters?.[row.i];
  if (!line || row.s == null) { toast('This line has no recorded narration yet, so the take plays alone'); return listenSubject(); }
  hush(); await ac.resume();
  const [N, W] = await Promise.all([decode(`${ROOT}battles/${row.battle.id}/audio/${line.file}`), decode(sub.url)]);
  const mk = editor.marks(sub), isTake = !!sub.m, a = isTake ? (editor.changed(sub) && sub.src ? null : 0) : mk.in;
  let buf = W, off = a ?? 0, len = isTake ? W.dur : mk.out - mk.in, gain = LAYERS.script;
  if (a == null) { buf = await decode(sub.src); off = mk.in; len = mk.out - mk.in; }
  if (buf !== W || !isTake) { const l = await lufs(buf, off, off + len); gain += l != null && Number.isFinite(l) ? Math.min(30, -18 - l) : 0; }
  const at = Math.max(0, row.s + shiftOf(row)), lead = Math.min(Math.min(row.s, at), 3.5), t0 = ac.currentTime + 0.05, from = Math.min(row.s, at) - lead; // the take comes in `shift` seconds from its words
  const hold = row.c.hold ?? null, f = editor.fx(sub), plan = hold ? loopPlan(len, { fade: [f.fi, f.fo], loop: f.x ?? LOOP }, hold) : [{ at: 0, offset: 0, rise: 0, fall: null }];
  const n = ac.createBufferSource(); n.buffer = N.buf; n.connect(ac.destination); n.start(t0, from, at - from + (hold ?? len) + 2.5);
  const lp = ac.createBiquadFilter(), G = 10 ** (gain / 20), T = t0 + at - from; lp.type = 'lowpass'; lp.frequency.value = 5000; lp.connect(ac.destination);
  const K = 24, up = Float32Array.from({ length: K }, (_, i) => G * Math.sin((i / (K - 1)) * Math.PI / 2)), down = up.slice().reverse();
  const voices = plan.map(v => { // a held sound goes round as the game plays it (ADR-0040)
    const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = buf.buf; g.gain.value = v.rise ? 0 : G; s.connect(g); g.connect(lp);
    if (v.rise) g.gain.setValueCurveAtTime(up, T + v.at, v.rise);
    if (v.fall) { g.gain.setValueAtTime(G, T + v.fall[0]); g.gain.setValueCurveAtTime(down, T + v.fall[0], v.fall[1] - v.fall[0]); }
    s.start(T + v.at, off + v.offset, v.fall ? v.fall[1] - v.at + 0.05 : len - v.offset);
    return s;
  });
  quick = { nodes: [n, ...voices] };
}
function listenSubject() {
  const sub = subject(); if (!sub) return;
  if (editor.E.it === sub && editor.E.W) { editor.playing ? editor.stop() : editor.play(sub.m ? false : true); } else listen(sub.url);
}
let previewEl = null;
function preview(url, btn) {
  hush();
  if (previewEl?.src === url && !previewEl.ended && btn.textContent === '■') { btn.textContent = '▶'; return; }
  previewEl ??= new Audio(); previewEl.src = url; previewEl.play().catch(e => toast(`Cannot play the preview: ${e.message}`, true));
  for (const b of document.querySelectorAll('.cand button.pv')) b.textContent = '▶';
  btn.textContent = '■'; previewEl.onended = previewEl.onpause = () => { btn.textContent = '▶'; };
}

// ---------- the battle column ----------

function tally(rows) { return { n: rows.length, f: rows.filter(r => r.status === 'final').length, g: rows.filter(r => ['gap', 'missing', 'parked'].includes(r.status)).length }; }
function renderBattles() {
  const nav = $('#battles'), all = tally(D.cues), kids = [];
  const entry = (id, name, t) => h('div', { class: `battle${S.battle === id ? ' cur' : ''}${t.n && t.f === t.n ? ' done' : ''}`, onclick: () => { S.battle = id; S.cue = null; S.cand = S.clip = null; renderBattles(); renderList(); renderBench(); } },
    h('span', { text: name }), h('span', { class: 'n', title: `${t.f} of ${t.n} scripted sounds final${t.g ? `, ${t.g} with nothing to play` : ''}` }, t.g ? h('span', { class: 'gaps', text: `${t.g} ●` }) : null, `${t.f}/${t.n}`),
    h('span', { class: 'bar' }, h('i', { style: `width:${(100 * t.f) / Math.max(1, t.n)}%` })));
  kids.push(entry(null, 'Every battle', all));
  let war = null;
  for (const e of D.index) {
    if (e.war !== war) { war = e.war; kids.push(h('div', { class: 'war', text: war })); }
    kids.push(entry(e.id, e.name.replace(/,[^,]*$/, ''), tally(D.cues.filter(r => r.battle.id === e.id))));
  }
  nav.replaceChildren(...kids);
}

// ---------- the list ----------

const listEl = $('#list');
const thumbs = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { thumbs.unobserve(e.target); drawThumb(e.target); } }, { root: listEl, rootMargin: '300px' });
async function drawThumb(row) {
  const it = row._take; if (!it) return;
  const W = await decode(it.url).catch(() => null); if (!W) return;
  if (!it.flags) { it.flags = scan(W); row.querySelector('.chips')?.replaceWith(row._chips()); }
  thumb(row.querySelector('canvas'), W);
}
const battlesOf = it => new Set(it.cues.map(r => r.battle.id)).size;
const chip = (cls, text, title) => h('span', { class: `chip ${cls}`, text, title });
function takeChips(it, forCue = false) {
  const out = [], m = it.m, f = it.flags;
  if (m.parked) out.push(chip('bad', 'rejected', m.parked));
  else if (!forCue && it.status === 'kept') out.push(chip('good solid', 'kept'));
  if (!forCue) out.push(it.role === 'scripted' ? chip('info', `${it.cues.length} cue${it.cues.length > 1 ? 's' : ''} · ${battlesOf(it)} battle${battlesOf(it) > 1 ? 's' : ''}`, 'named by scripted cues') : it.role === 'layer' ? chip('dim', 'layer', `the ${m.cue} layer plays it in ${it.layers.length} battles`) : chip('dim', 'unused', 'no cue names it and no held layer plays it'));
  if (m.standIn) out.push(chip('dim', 'stand-in', 'not a recording of the exact equipment'));
  if (it.heard?.length) out.push(chip('bad', 'voice?', it.heard.map(v => `${v.s.toFixed(1)} s: ${v.text}`).join('\n')));
  else if (it.heard) out.push(chip('good', 'no voice', 'whisper heard no words in it'));
  if (f?.clip) out.push(chip('bad', 'clips', `${f.clip} samples at full scale`));
  if (f?.lead > 0.25) out.push(chip('warn', `lead ${f.lead.toFixed(1)} s`, 'quiet under -40 dBFS at the start'));
  if (f?.tail > 0.5) out.push(chip('warn', `tail ${f.tail.toFixed(1)} s`, 'quiet under -40 dBFS at the end'));
  return out;
}
function cueChips(r) {
  const out = [];
  if (r.status === 'final') out.push(chip('good solid', 'final'));
  else if (r.status === 'gap') out.push(chip('bad', 'gap', 'no take: on the search list'));
  else if (r.status === 'missing') out.push(chip('bad', 'missing', `${r.c.take} is not in the library`));
  else if (r.status === 'parked') out.push(chip('bad', 'rejected take', r.take.m.parked));
  else if (r.status === 'lapsed') out.push(chip('warn', 'changed', 'the take changed after you marked this final'));
  if (r.c.shift) out.push(chip('info', `${r.c.shift > 0 ? '+' : '−'}${Math.abs(r.c.shift).toFixed(2)} s`, r.c.shift > 0 ? 'sounds after its words' : 'sounds before its words'));
  if (D.state.cues[r.id]?.note) out.push(chip('info', 'note', D.state.cues[r.id].note));
  if (r.take) out.push(...takeChips(r.take, true));
  return out;
}
const CUE_FILTERS = { all: () => true, open: r => r.status !== 'final', gaps: r => ['gap', 'missing', 'parked'].includes(r.status), final: r => r.status === 'final', noted: r => !!D.state.cues[r.id]?.note, voice: r => !!r.take?.heard?.length };
const words = q => q.trim().toLowerCase().split(/\s+/).filter(Boolean);

function renderFilters() {
  const f = $('#filters'), sel = (val, opts, on) => h('select', { onchange: e => { on(e.target.value); renderList(); } }, opts.map(([v, t]) => h('option', { value: v, text: t, selected: v === val })));
  const q = h('input', { type: 'search', placeholder: S.tab === 'background' ? 'Filter by file, gun, aircraft, author' : 'Filter by words, sound, take', value: S.q, oninput: e => { S.q = e.target.value; renderList(); } });
  if (S.tab === 'background') f.replaceChildren(q,
    sel(S.bgRole, [['background', 'Not scripted'], ['types', 'By type, most cues first'], ['all', 'Every take'], ['scripted', 'Named by a cue'], ['layer', 'Played by a held layer'], ['idle', 'Unused'], ['clips', 'Downloaded, never cut']], v => { S.bgRole = v; }),
    sel(S.bgStatus, [['', 'Any standing'], ['open', 'Not heard yet'], ['kept', 'Kept'], ['parked', 'Rejected'], ['flagged', 'Flagged by the scan'], ['voice', 'Voice heard'], ['unscanned', 'Not scanned for voices']], v => { S.bgStatus = v; }),
    sel(S.bgEra, [['', 'Every era'], ...eras.map(e => [e, ERA_NAMES[e]])], v => { S.bgEra = v; }),
    h('button', { class: 'small', text: 'Scan these for voices', title: 'whisper listens to each take in this list for words', onclick: scanShown }));
  else f.replaceChildren(q, sel(S.filter, [['all', 'Every scripted sound'], ['open', 'Not final yet'], ['gaps', 'Gaps'], ['final', 'Final'], ['noted', 'With a note'], ['voice', 'Voice heard in the take']], v => { S.filter = v; }));
}

function renderList() {
  const qs = words(S.q), match = t => qs.every(w => t.includes(w));
  listEl.replaceChildren();
  let n = 0;
  const group = (name, sub) => { const small = h('small', { text: sub }); listEl.append(h('div', { class: 'group' }, h('span', { text: name }), small)); return small; };
  S.typeHeads = null;
  if (S.tab === 'background' && S.bgRole === 'clips') {
    const rows = newestFirst(D.clips).filter(c => !c.used && match(c.text)); S.shown = rows;
    group('Downloaded, never cut', `${rows.length} clips in tools/sound-audition/refs*`);
    for (const c of rows.slice(0, 400)) {
      const row = h('div', { class: `item${S.clip?.clip === c.clip ? ' cur' : ''}`, onclick: () => openClip(c) }, h('canvas'), h('span', { class: 'name mono', text: c.clip }), h('span', { class: 'secs', text: c.duration_s ? `${(+c.duration_s).toFixed(1)} s` : '' }),
        h('span', { class: 'what', text: [c.equipment ?? c.family, c.title ?? c.name].filter(Boolean).join(' · ') }));
      c.row = row; listEl.append(row);
    }
    n = rows.length;
  } else if (S.tab === 'background') {
    const ok = it => (S.bgRole === 'all' || (S.bgRole === 'background' ? it.role !== 'scripted' : S.bgRole === 'types' ? it.role === 'scripted' : it.role === S.bgRole)) && (!S.bgEra || it.era === S.bgEra) && match(it.text)
      && (!S.bgStatus || (S.bgStatus === 'flagged' ? it.flags && (it.flags.clip || it.flags.lead > 0.25 || it.flags.tail > 0.5) : S.bgStatus === 'voice' ? it.heard?.length : S.bgStatus === 'unscanned' ? !it.heard : it.status === S.bgStatus));
    const rows = D.takes.filter(ok); S.shown = [];
    // By type: the files the scripted cues name, grouped by era and kind, the type with the most cues first and, in a
    // type, the file with the most cues first. Keeping or rejecting a file here judges it for every cue that names it.
    const types = S.bgRole === 'types';
    const groups = types
      ? Object.values(Object.groupBy(rows, it => `${it.era}/${it.m.cue}`)).map(list => ({ list: list.sort((a, b) => b.cues.length - a.cues.length), n: list.reduce((a, it) => a + it.cues.length, 0) })).sort((a, b) => b.n - a.n)
      : [...new Set(rows.map(it => it.m.cue))].sort().map(cue => ({ cue, list: rows.filter(it => it.m.cue === cue) }));
    // The counts are drawn again after each keep or reject (S.typeHeads), so the progress moves as Dave works.
    const heads = [], cues = n => n.reduce((a, it) => a + it.cues.length, 0), decided = n => n.filter(it => it.status !== 'open');
    if (types) heads.push([group('Every type', ''), () => `${decided(rows).length} of ${rows.length} files decided · ${cues(decided(rows))} of ${cues(rows)} cues covered`]);
    for (const g of groups) {
      const list = g.list;
      if (types) heads.push([group(`${ERA_NAMES[list[0].era]} ${list[0].m.cue}`, ''), () => `${g.n} cues · ${decided(list).length} of ${list.length} files decided`]);
      else group(g.cue, `${list.length} takes${HELD.has(g.cue) ? ' · a held layer plays these by itself' : ''}`);
      for (const it of list) {
        const row = h('div', { class: `item${it.m.parked ? ' off' : ''}${S.take === it ? ' cur' : ''}`, title: it.key, onclick: () => pickTake(it) }, h('canvas'), h('span', { class: 'name mono', text: it.key }), h('span', { class: 'secs', text: `${(it.m.seconds ?? 0).toFixed(1)} s` }));
        row._take = it; row._chips = () => h('span', { class: 'chips' }, takeChips(it));
        row.append(h('span', { class: 'what' }, row._chips(), ' ', it.what));
        it.row = row; listEl.append(row); thumbs.observe(row); S.shown.push(it);
      }
    }
    if (types) (S.typeHeads = () => heads.forEach(([el, text]) => { el.textContent = text(); }))();
    n = rows.length;
  } else {
    const rows = D.cues.filter(r => (S.battle == null || r.battle.id === S.battle) && CUE_FILTERS[S.filter](r) && match(r.text));
    S.shown = rows; n = rows.length;
    let last = null;
    for (const r of rows.slice(0, 1500)) {
      const g = `${r.battle.id}|${r.i}`;
      if (g !== last) { last = g; group(`${S.battle == null ? `${r.battle.name.replace(/,[^,]*$/, '')} · ` : ''}${r.i + 1}. ${r.ev.title}`, ''); }
      const row = h('div', { class: `item${S.cue === r ? ' cur' : ''}`, onclick: () => pickCue(r) }, h('canvas'), h('span', { class: 'name', text: `“${r.c.at}”` }), h('span', { class: 'secs', text: r.take ? r.c.take.replace('.m4a', '') : '' }));
      row._take = r.take; row._chips = () => h('span', { class: 'chips' }, cueChips(r));
      row.append(h('span', { class: 'what' }, row._chips(), ' ', r.c.sound ?? ''));
      r.row = row; listEl.append(row); if (r.take) thumbs.observe(row);
    }
    if (rows.length > 1500) listEl.append(h('p', { class: 'muted', style: 'padding:12px', text: `${rows.length - 1500} more: pick a battle or filter.` }));
  }
  if (!n) listEl.append(h('p', { class: 'muted', style: 'padding: 12px', text: S.tab === 'gaps' || S.filter === 'gaps' ? 'No gaps here.' : 'Nothing matches.' }));
}
const mark = (el, on) => { el?.classList.toggle('cur', on); if (on) el?.scrollIntoView({ block: 'nearest' }); };
function pickCue(r) { if (N.id && N.id !== r.id) saveShift(); hush(); mark(S.cue?.row, false); S.cue = r; S.cand = S.clip = null; S.rejecting = false; mark(r.row, true); S.search.q = ''; S.search.results = []; if (!r.take && S.swap === 'library') S.swap = 'library'; renderBench(); }
function pickTake(it) { hush(); mark(S.take?.row, false); S.take = it; S.cand = S.clip = null; S.rejecting = false; mark(it.row, true); renderBench(); }

// ---------- the bench ----------

const bench = $('#bench');
function renderBench() {
  const row = S.tab === 'background' ? null : S.cue, sub = subject(), kids = [];
  if (S.tab === 'finish') return;
  if (!row && !sub) {
    bench.replaceChildren(h('div', { id: 'empty' }, S.tab === 'background' ? 'Pick a take from the list. K keeps it and moves on, X rejects it.' : 'Pick a scripted sound from the list. Enter plays it under the narrator, F marks it final and moves on, ? lists every key.'));
    return;
  }
  if (row) kids.push(cueHead(row));
  if (S.clip) kids.push(clipBox(row));
  else if (S.cand) kids.push(h('div', { class: 'box alert' }, h('div', { class: 'row' }, h('b', { text: `Trying ${S.cand.key}` }), h('span', { class: 'muted', text: S.cand.what }), h('span', { class: 'spacer' }),
    row ? h('button', { class: 'primary', text: 'Use it for this cue', title: 'U', onclick: useCand }) : null, h('button', { text: 'Back', title: 'Esc', onclick: back }))));
  if (sub?.m) kids.push(takeHead(sub, row));
  if (!sub && row) kids.push(h('div', { class: 'box alert' }, h('b', { text: row.status === 'missing' ? `${row.c.take} is not in the library.` : 'No take plays for this sound yet.' }), h('span', { class: 'muted', text: 'Pick one below: from the library, from the clips already downloaded, from a search, or a synth.' })));
  edHost = h('div', { id: 'editor', hidden: !sub });
  kids.push(actions(sub, row), S.rejecting && sub?.m ? rejectBox(sub) : null, edHost, row || sub?.m ? noteBox(row, sub) : null);
  if (S.tab !== 'background' || S.clip) kids.push(swapBox(row));
  bench.replaceChildren(...kids.filter(Boolean));
  edHost.append(...editorNodes);
  if (sub && editor.E.it !== sub) editor.load(sub); else editor.draw();
}

function cueHead(r) {
  const line = r.ev.narration ?? r.ev.text ?? '', at = line.indexOf(r.c.at), rec = D.state.cues[r.id];
  const sound = h('input', { type: 'text', value: r.c.sound ?? '', title: 'What is heard. Enter saves it to make.py', onkeydown: e => { if (e.key === 'Enter') e.target.blur(); },
    onchange: e => { const v = e.target.value.trim(); if (v && v !== r.c.sound) editCues('Sound', [[r, { sound: v }]]); } });
  return h('div', { class: 'head' }, h('div', {},
    h('div', { class: 'path', text: `${r.battle.name} · chapter ${r.i + 1}, ${r.ev.title} · cue ${r.k + 1}${r.s != null ? ` · ${r.s.toFixed(1)} s into the line` : ''}` }),
    h('p', { class: 'line' }, at < 0 ? line : [line.slice(0, at), h('mark', { text: r.c.at }), line.slice(at + r.c.at.length)]),
    h('div', { class: 'row' }, h('label', { text: 'Heard' }), sound, h('span', { class: 'chips' }, cueChips(r).slice(0, 2))),
    r.take ? h('div', { class: 'row', title: 'Move the sound against the narrator: it plays again under the line after each nudge, and saves itself. The clock still follows the words.' }, h('label', { text: 'Timing' }),
      h('div', { class: 'seg' }, [[-0.5, '◀◀ 0.5'], [-0.1, '◀ 0.1']].map(([d, t]) => h('button', { text: t, title: d === -0.1 ? ', (comma): earlier' : 'Shift + comma', onclick: () => nudge(d) })),
        [[0.1, '0.1 ▶'], [0.5, '0.5 ▶▶']].map(([d, t]) => h('button', { text: t, title: d === 0.1 ? '. (full stop): later' : 'Shift + full stop', onclick: () => nudge(d) }))),
      h('span', { id: 'shift-val', class: 'val', text: shiftText(shiftOf(r)) }), shiftOf(r) ? h('button', { class: 'small', text: 'Back on its words', onclick: () => nudge(0, true) }) : null) : null,
    r.take ? h('div', { class: 'row', title: 'How long the sound goes on. Empty: the take plays once. With seconds, the take goes round, each repeat fading into the next over its loop overlap, and fades out at the end (ADR-0040).' }, h('label', { text: 'Lasts' }),
      h('input', { type: 'text', inputmode: 'decimal', class: 'short', placeholder: 'once', value: r.c.hold ?? '', onkeydown: e => { if (e.key === 'Enter') e.target.blur(); },
        onchange: e => { const v = parseFloat(e.target.value.replace(',', '.')), hold = v > 0 ? Math.min(120, +v.toFixed(1)) : null; if (hold !== (r.c.hold ?? null)) editCues(hold ? `Hold the sound ${hold} s` : 'Play the sound once', [[r, { hold }]]); } }),
      h('span', { class: 'muted', text: r.c.hold ? `s · the take is ${fmt(r.take.m.seconds, 1)} s, so it goes round` : `s · the take is ${fmt(r.take.m.seconds, 1)} s` })) : null),
    h('div', { class: 'row' },
      h('button', { class: r.status === 'final' ? 'on' : 'primary', text: r.status === 'final' ? '✓ Final' : 'Mark final', title: 'F: final, and on to the next one', disabled: !r.take || !!r.take.m.parked, onclick: () => setFinal(r, r.status !== 'final') }),
      rec?.at ? h('span', { class: 'muted', text: `${r.status === 'final' ? 'since' : 'was final'} ${rec.at.slice(0, 10)}` }) : null));
}
function takeHead(it, row) {
  const m = it.m, others = it.cues.filter(c => c !== row), meta = [];
  meta.push(`${m.seconds} s · cue ${m.cue}${m.kind ? ` (${m.kind})` : ''}${m.kit ? ` · kit ${m.kit}` : ''}${m.units ? ` · ${m.units.join(', ')}` : ''}${m.match ? ` · matches “${m.match}”` : ''} · gain ${m.gainDb > 0 ? '+' : ''}${m.gainDb} dB`);
  meta.push(h('span', {}, m.source ? h('a', { href: m.source, target: '_blank', rel: 'noopener', text: m.title || 'source' }) : (m.title || 'no source'), ` by ${m.author || 'unknown'}, `, h('b', { text: m.licence })));
  if (others.length) meta.push(h('span', { title: others.slice(0, 40).map(c => `${c.battle.id}: “${c.c.at}”`).join('\n'), text: `${row ? 'also ' : ''}named by ${others.length} cue${others.length > 1 ? 's' : ''} in ${new Set(others.map(c => c.battle.id)).size} battle${new Set(others.map(c => c.battle.id)).size > 1 ? 's' : ''}` }));
  if (it.layers.length) meta.push(h('span', { title: it.layers.join(', '), text: `the ${m.cue} layer plays it in ${it.layers.length} battle${it.layers.length > 1 ? 's' : ''}` }));
  if (it.role === 'idle') meta.push('nothing plays it now');
  if (m.parked) meta.push(h('b', { class: 'bad', text: `Rejected: ${m.parked}` }));
  if (m.note) meta.push(`Note in the library: ${m.note}`);
  if (it.heard?.length) meta.push(h('b', { class: 'bad', text: `Whisper heard: ${it.heard.map(v => `“${v.text}” at ${v.s.toFixed(1)} s`).join(', ')}` }));
  return h('div', {}, h('div', { class: 'path', text: `sounds/${it.key}${it.clip ? `  ←  ${it.clip}` : '  (no source clip: it cannot be cut again)'}` }),
    h('h2', { text: m.aircraft ? `${m.aircraft} (${m.equipment ?? m.title})` : m.equipment ?? m.title ?? it.key }, m.standIn ? [' ', chip('dim', 'stand-in')] : null), h('div', { class: 'meta' }, meta.map(x => h('span', {}, x))));
}
function actions(sub, row) {
  if (!sub) return null;
  const it = sub.m ? sub : null, kids = [];
  if (row) kids.push(h('button', { class: 'primary', text: '▶ Under the narrator', title: 'Enter: the line from a few seconds before the words, with this sound coming in on them', onclick: inContext }));
  if (it) {
    kids.push(h('button', { text: 'Cut to the marks', title: 'Cut the take again from its source clip at the marks, levelled to -18 LUFS', disabled: !it.src, onclick: () => recut(it) }),
      h('button', { text: 'Level again', title: 'Cut the same span again, to bring it back to -18 LUFS', disabled: !it.src, onclick: () => recut(it, true) }),
      h('button', { text: 'Scan for voices', title: 'V: whisper listens for words in it', onclick: () => voices(it) }));
    if (S.tab === 'background' || !row) kids.push(h('button', { class: it.status === 'kept' ? 'on' : '', text: it.status === 'kept' ? '✓ Kept' : 'Keep', title: 'K: heard and good, on to the next', disabled: !!it.m.parked, onclick: () => setKept(it, it.status !== 'kept') }));
    kids.push(it.m.parked ? h('button', { text: 'Restore', title: 'Bring the rejected take back', onclick: () => restore(it) }) : h('button', { class: 'danger', text: 'Reject…', title: 'X: take it out of play. The file stays, so it can come back', onclick: () => { S.rejecting = !S.rejecting; renderBench(); } }));
  }
  return h('div', { class: 'row' }, kids);
}
function rejectBox(it) {
  const reason = h('input', { type: 'text', placeholder: 'Why (kept in the library with the take)', value: it.heard?.length ? `voice audible: “${it.heard[0].text}” at ${it.heard[0].s.toFixed(1)} s` : '' });
  const live = it.cues.filter(c => c.c.take), clear = h('input', { type: 'checkbox', checked: true });
  const go = () => reject(it, reason.value.trim() || 'rejected on review', live.length && clear.checked);
  reason.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
  setTimeout(() => reason.focus(), 0);
  return h('div', { class: 'box reject' }, h('div', { class: 'row' }, h('b', { text: `Reject ${it.key}` }), reason, h('button', { class: 'danger', text: 'Reject', onclick: go }), h('button', { text: 'Cancel', onclick: () => { S.rejecting = false; renderBench(); } })),
    h('div', { class: 'row' }, REASONS.map(r => h('button', { class: 'small', text: r, onclick: () => { reason.value = r; reason.focus(); } }))),
    live.length ? h('label', { style: 'white-space:normal' }, clear, ` Send the ${live.length} cue${live.length > 1 ? 's' : ''} that name it to the gap list (else the check fails until each gets another take)`) : null,
    it.layers.length ? h('span', { class: 'muted', text: `The ${it.m.cue} layer loses this take in ${it.layers.length} battle${it.layers.length > 1 ? 's' : ''}.` }) : null);
}
function noteBox(row, sub) {
  const kind = row ? 'cues' : 'takes', key = row ? row.id : sub.key, rec = D.state[kind][key];
  return h('textarea', { placeholder: row ? 'Note on this scripted sound' : 'Note on this take', onchange: async e => {
    const v = e.target.value.trim(), next = { ...D.state[kind][key] }; if (v) next.note = v; else delete next.note;
    await call('state', { kind, key, value: Object.keys(next).length ? next : null }).catch(err => toast(err.message, true)); D.state[kind][key] = next;
  } }, rec?.note ?? '');
}

// ---------- changing things ----------

async function editCues(label, pairs, record = true) { // pairs: [[row, { take?, sound?, shift? }]]
  const by = new Map(), inv = inverse(pairs);
  for (const [r, set] of pairs) (by.get(r.battle.id) ?? by.set(r.battle.id, []).get(r.battle.id)).push({ chapter: r.i, k: r.k, at: r.c.at, set });
  const ok = await act(label, async () => { let n = 0; for (const [battle, edits] of by) { toast(`${label}: ${battle} (${++n} of ${by.size})…`, false, true); await call('cue', { battle, edits }); } return true; });
  await refresh({ battles: [...by.keys()] });
  if (ok && record) did(label, () => putBack(`Undo: ${label}`, inv));
  return ok;
}
async function setFinal(r, on, next = false) {
  if (on && (!r.take || r.take.m.parked)) return toast('A sound with no take, or a rejected one, cannot be final', true);
  const before = D.state.cues[r.id] ?? null, rec = { ...before }; if (on) { Object.assign(rec, { final: r.c.take, trim: r.take.m.trim, at: new Date().toISOString() }); if (r.c.shift) rec.shift = r.c.shift; else delete rec.shift; } else { delete rec.final; delete rec.trim; delete rec.shift; }
  try { await call('state', { kind: 'cues', key: r.id, value: Object.keys(rec).length ? rec : null }); } catch (e) { return toast(e.message, true); }
  D.state.cues[r.id] = rec; r.status = on ? 'final' : 'open';
  did(`${on ? 'final' : 'not final'} on ${r.battle.name}, ${r.c.at}`, async () => { await call('state', { kind: 'cues', key: r.id, value: before }); await refresh(); if (rowOf(r.id)) pickCue(rowOf(r.id)); });
  overall(); renderBattles(); r.row?.querySelector('.chips')?.replaceWith(r.row._chips());
  if (next && on) step(1, x => x.status !== 'final'); else renderBench();
}
async function setKept(it, on, next = false) {
  const before = D.state.takes[it.key] ?? null, rec = { ...before }; if (on) Object.assign(rec, { verdict: 'keep', trim: it.m.trim, at: new Date().toISOString() }); else { delete rec.verdict; delete rec.trim; }
  try { await call('state', { kind: 'takes', key: it.key, value: Object.keys(rec).length ? rec : null }); } catch (e) { return toast(e.message, true); }
  D.state.takes[it.key] = rec; it.status = on ? 'kept' : 'open';
  did(`${on ? 'keep' : 'not kept'} on ${it.key}`, async () => { await call('state', { kind: 'takes', key: it.key, value: before }); await refresh(); if (S.tab === 'background' && D.byKey.get(it.key)) pickTake(D.byKey.get(it.key)); });
  overall(); S.typeHeads?.(); it.row?.querySelector('.chips')?.replaceWith(it.row._chips());
  if (next && on) step(1, x => x.status === 'open'); else renderBench();
}
async function reject(it, reason, clearCues) {
  const cues = it.cues.filter(c => c.c.take);
  S.rejecting = false;
  if (!await act(`Reject ${it.key}`, () => call('park', { key: it.key, reason }))) return;
  const pairs = clearCues ? cues.map(r => [r, { take: null, ...(r.c.shift ? { shift: null } : {}) }]) : [], inv = inverse(pairs);
  const cleared = clearCues && await editCues('Send its cues to the gap list', pairs, false);
  await refresh({ lib: true });
  did(`reject ${it.key}`, async () => { await call('park', { key: it.key, reason: null }); if (cleared) await putBack('Undo: give its cues the take back', inv); await refresh({ lib: true }); });
  if (S.tab === 'background') step(1, x => x.status === 'open');
}
async function restore(it) {
  const reason = it.m.parked;
  if (!await act(`Restore ${it.key}`, () => call('park', { key: it.key, reason: null }))) return;
  await refresh({ lib: true });
  did(`restore ${it.key}`, async () => { await call('park', { key: it.key, reason }); await refresh({ lib: true }); });
}
async function recut(it, same = false) {
  const mk = same ? { in: it.lo, out: it.hi } : editor.marks(it), newFade = !same && editor.fadeChanged(it), f = editor.fx(it), fade = newFade ? [f.fi, f.fo] : null;
  if (!same && !editor.changed(it) && !newFade) return toast('Move a mark or a fade handle first: T shows the source, where the take can grow as well as shrink');
  if (mk.out - mk.in > it.limit + 0.005) return toast(`${fmt(mk.out - mk.in, 2)} s is longer than the ${it.limit} s a ${it.m.cue} take may run`, true);
  if (same) { await call('state', { kind: 'takes', key: it.key, value: { ...D.state.takes[it.key] } }).catch(() => {}); }
  // apply_trims.py skips a span that has not moved, so "level again" nudges the end by a millisecond.
  const r = await act(same ? `Level ${it.key}` : `Cut ${it.key}`, () => call('recut', { key: it.key, in: mk.in, out: same ? mk.out - 0.001 : mk.out, ...(fade ? { fade } : {}) }));
  if (!r) return;
  forget(it.url); editor.clearMarks(it); editor.E.it = null;
  await refresh({ lib: true });
  if (!same) { const [lo, hi] = [it.lo, it.hi], was = it.fade ?? [0.05, 0.05]; did(`cut ${it.key}`, async () => { await call('recut', { key: it.key, in: lo, out: hi, fade: was }); forget(it.url); editor.clearMarks(it); editor.E.it = null; await refresh({ lib: true }); }); }
  if (it.cues.length > 1 || it.layers.length) toast(`Cut. ${it.cues.length} cues and ${it.layers.length} layer battles now play the new cut.`);
}
async function voices(it, quiet = false) {
  const run = () => call('voices', { key: it.key });
  const r = quiet ? await run() : await act(`Listen for voices in ${it.key}`, run);
  if (!r) return null;
  const rec = { ...D.state.takes[it.key], heard: r.heard };
  await call('state', { kind: 'takes', key: it.key, value: rec }); D.state.takes[it.key] = rec; it.heard = r.heard;
  it.row?.querySelector('.chips')?.replaceWith(it.row._chips());
  if (!quiet) { if (subject() === it) editor.setHeard(r.heard); renderBench(); toast(r.heard.length ? `Whisper heard: ${r.heard.map(v => `“${v.text}”`).join(' ')}` : 'Whisper heard no words in it'); }
  return r;
}
let scanning = false;
async function scanShown() {
  if (scanning) { scanning = false; return; }
  const todo = S.shown.filter(it => it.m && !it.heard); scanning = true; let n = 0, hits = 0;
  for (const it of todo) {
    if (!scanning) break;
    toast(`Listening for voices: ${++n} of ${todo.length} (${hits} with words). Click the button again to stop.`, false, true);
    try { const r = await voices(it, true); if (r.heard.length) hits++; } catch (e) { toast(`Voice scan stopped: ${e.message}`, true); scanning = false; return; }
  }
  scanning = false; toast(`Voice scan: ${n} takes heard, ${hits} with words. Filter by "Voice heard" to see them.`); renderList();
}
async function useCand() {
  const row = S.cue, it = S.cand; if (!row || !it) return;
  S.cand = null;
  await editCues(`Use ${it.key}`, [[row, { take: `${it.key}` }]]);
}
function back() { hush(); S.cand = S.clip = null; renderBench(); }

// ---------- swapping: the library, the downloads, a search, a synth ----------

function swapBox(row) {
  const tabs = [['library', 'Library'], ['clips', 'Downloaded clips'], ['search', 'Search online'], ['bring', 'Add a file'], ['synth', 'Synthesize']];
  const body = S.swap === 'library' ? libraryPane(row) : S.swap === 'clips' ? clipsPane() : S.swap === 'search' ? searchPane() : S.swap === 'bring' ? bringPane() : synthPane();
  return h('div', { id: 'swap', class: 'box' }, h('div', { class: 'row tabs' }, h('b', { text: row?.take ? 'Change it for' : 'Find a sound' }),
    h('div', { class: 'seg' }, tabs.map(([v, t]) => h('button', { class: S.swap === v ? 'on' : '', text: t, onclick: () => { S.swap = v; renderBench(); } }))),
    row?.take ? h('button', { class: 'small', text: 'No take: send to the gap list', onclick: () => editCues('Clear the take', [[row, { take: null, ...(row.c.shift ? { shift: null } : {}) }]]) }) : null), body);
}
const P = { libQ: '', libCue: null, clipQ: '', clipAll: false };
function libraryPane(row) {
  const era = row?.era, pool = D.takes.filter(it => (!era || it.era === era || it.era === 'common') && !it.m.parked);
  const cues = [...new Set(pool.map(it => it.m.cue))].sort(), cur = row?.take;
  if (P.libCue == null || P.libFor !== row?.id) { P.libCue = cur?.m.cue ?? ''; P.libFor = row?.id; P.libQ = ''; }
  const list = h('div', { class: 'cands' });
  const fill = () => {
    const qs = words(P.libQ), rows = pool.filter(it => (!P.libCue || it.m.cue === P.libCue) && qs.every(w => it.text.includes(w)));
    list.replaceChildren(...rows.slice(0, 300).map(it => {
      const el = h('div', { class: `cand${S.cand === it ? ' cur' : ''}`, title: 'Click to try it on the bench', onclick: () => tryCand(it) },
        h('button', { class: 'small', text: '▶', title: 'Hear it', onclick: e => { e.stopPropagation(); listen(it.url); } }),
        h('span', { class: 't' }, h('b', { text: it.key.replace('.m4a', '') }), ' ', h('small', { text: it.what }), ' ', h('span', { class: 'chips' }, it === cur ? chip('good', 'current') : null, takeChips(it).filter(c => /voice|stand|kept/.test(c.textContent)))),
        h('span', { class: 's', text: `${it.m.seconds.toFixed(1)} s` }),
        row && it !== cur ? h('button', { class: 'small', text: 'Use', onclick: e => { e.stopPropagation(); S.cand = it; useCand(); } }) : h('span'));
      el._cand = it; return el;
    }), rows.length ? '' : h('p', { class: 'muted', style: 'padding:8px', text: 'No take matches.' }));
  };
  fill();
  return [h('div', { class: 'row' }, h('input', { type: 'search', placeholder: `Filter the ${era ? `${ERA_NAMES[era]} and shared` : 'library'} takes`, value: P.libQ, oninput: e => { P.libQ = e.target.value; fill(); } }),
    h('select', { onchange: e => { P.libCue = e.target.value; fill(); } }, h('option', { value: '', text: 'Every kind' }), cues.map(c => h('option', { value: c, text: c, selected: c === P.libCue }))),
    h('span', { class: 'muted', text: '[ and ] step through and play; U uses the one on the bench' })), list];
}
function tryCand(it) { hush(); S.clip = null; S.cand = it === S.cue?.take ? null : it; renderBench(); listen(it.url); }
function stepCand(d) {
  const els = [...document.querySelectorAll('#swap .cand')].filter(e => e._cand), i = els.findIndex(e => e._cand === (S.cand ?? S.cue?.take)), n = els[Math.max(0, Math.min(els.length - 1, i + d))];
  if (n) { const y = $('#swap .cands').scrollTop; tryCand(n._cand); const c = $('#swap .cands'); if (c) { c.scrollTop = y; c.querySelector('.cand.cur')?.scrollIntoView({ block: 'nearest' }); } }
}
function clipsPane() {
  const list = h('div', { class: 'cands' });
  const fill = () => {
    const qs = words(P.clipQ), rows = newestFirst(D.clips).filter(c => (P.clipAll || !c.used) && qs.every(w => c.text.includes(w)));
    list.replaceChildren(...rows.slice(0, 300).map(c => h('div', { class: `cand${S.clip?.clip === c.clip ? ' cur' : ''}`, onclick: () => openClip(c) },
      h('button', { class: 'small', text: '▶', onclick: e => { e.stopPropagation(); listen(`${ROOT}tools/sound-audition/${c.clip}`); } }),
      h('span', { class: 't' }, h('b', { text: c.clip }), ' ', h('small', { text: [c.equipment ?? c.family, c.title ?? c.name].filter(Boolean).join(' · ') }), c.used ? [' ', chip('dim', 'in the library')] : null),
      h('span', { class: 's', text: c.duration_s ? `${(+c.duration_s).toFixed(1)} s` : '' }), h('span', { class: 's', text: c.licence ?? '' }))), rows.length ? '' : h('p', { class: 'muted', style: 'padding:8px', text: 'No clip matches.' }));
  };
  fill();
  P.refill = () => { if (list.isConnected) fill(); };
  return [h('div', { class: 'row' }, h('input', { type: 'search', placeholder: 'Filter the clips the audition passes downloaded', value: P.clipQ, oninput: e => { P.clipQ = e.target.value; fill(); } }),
    h('label', {}, h('input', { type: 'checkbox', checked: P.clipAll, onchange: e => { P.clipAll = e.target.checked; fill(); } }), ' also the ones already cut into takes')), list];
}
function searchPane() {
  const X = S.search, on = X.sources ??= { freesound: true, commons: true, archive: false };
  const go = async () => {
    if (!X.q.trim() || X.busy) return;
    X.busy = true; X.results = []; X.notes = []; renderBench();
    await Promise.all(Object.keys(on).filter(s => on[s]).map(async source => {
      try { const r = await call('search', { q: X.q, source }); X.results.push(...r.results); X.notes.push(`${source}: ${r.results.length}`); } catch (e) { X.notes.push(`${source}: ${e.message}`); }
      if (S.swap === 'search') renderBench();
    }));
    X.busy = false; if (S.swap === 'search') renderBench();
  };
  const list = h('div', { class: 'cands' }, X.results.map(c => h('div', { class: 'cand wide' },
    h('button', { class: 'small pv', text: '▶', title: 'Hear the source’s own preview', onclick: e => preview(c.download, e.target) }),
    h('span', { class: 't' }, h('a', { href: c.page, target: '_blank', rel: 'noopener', text: c.title }), ' ', h('small', { text: `by ${c.author || 'unknown'} · ${c.source}` }), ' ',
      h('span', { class: 'chips' }, c.hard.map(w => chip('bad', w, 'the spec rules this out: check the recording')), c.soft.slice(0, 4).map(w => chip('warn', w))), h('br'), h('small', { text: c.text.slice(0, 220) })),
    h('span', { class: 's' }, c.duration ? `${(+c.duration).toFixed(1)} s` : '', h('br'), c.licence),
    h('button', { class: 'small', text: c.clip ? 'Open' : 'Download', onclick: () => pull(c) }))),
    X.results.length ? '' : h('p', { class: 'muted', style: 'padding:8px', text: X.busy ? 'Searching… freesound answers in a few seconds, Commons in about ten.' : 'Only CC0, public domain, CC BY and CC BY-SA recordings are listed: the fetch scripts’ own licence rule.' }));
  return [h('div', { class: 'row' }, h('input', { type: 'search', placeholder: 'One or two words work best, every word must match: "musket volley"', value: X.q, oninput: e => { X.q = e.target.value; }, onkeydown: e => { if (e.key === 'Enter') go(); } }),
    Object.keys(on).map(s => h('label', {}, h('input', { type: 'checkbox', checked: on[s], onchange: e => { on[s] = e.target.checked; } }), ` ${s}`)),
    h('button', { class: 'primary', text: X.busy ? 'Searching…' : 'Search', disabled: X.busy, onclick: go })),
    X.notes?.length ? h('span', { class: 'muted', text: X.notes.join(' · ') }) : null, list];
}
// A sound file downloaded by hand from a site the searches do not reach. It needs the page it came from, its author and
// its licence, read off that page: the library holds only CC0, public domain, CC BY and CC BY-SA sound.
const BRING = ['CC0 1.0', 'Public domain', 'CC BY 4.0', 'CC BY 3.0', 'CC BY-SA 4.0', 'CC BY-SA 3.0'];
function bringPane() {
  const Y = (S.bring ??= { page: '', title: '', author: '', licence: '' });
  const file = h('input', { type: 'file', accept: 'audio/*,video/*,.wav,.mp3,.flac,.ogg,.oga,.m4a,.aiff,.aif,.opus' });
  const field = (k, label, ph) => h('div', { class: 'row' }, h('label', { text: label }), h('input', { type: 'text', placeholder: ph, value: Y[k], oninput: e => { Y[k] = e.target.value; } }));
  const go = async () => {
    const f = file.files[0];
    if (!f) return toast('Choose the sound file first', true);
    if (!Y.licence) return toast('Choose its licence, as the page it came from states it', true);
    const res = await act(`Add “${Y.title || f.name}”`, async () => {
      const q = new URLSearchParams({ name: f.name, page: Y.page.trim(), title: Y.title.trim() || f.name.replace(/\.[^.]+$/, ''), author: Y.author.trim(), licence: Y.licence, note: S.cue ? `For ${S.cue.battle.id}: ${S.cue.c.sound}` : '' });
      const x = await fetch(`/api/bring?${q}`, { method: 'POST', body: f }), j = await x.json().catch(() => ({ error: `${x.status}` }));
      if (!x.ok) throw new Error(j.error); return j;
    });
    if (!res) return;
    S.bring = null; D.clips = (await call('clips')).clips; derive(); openClip(D.clips.find(x => x.clip === res.clip));
  };
  return [h('span', { class: 'muted', text: 'For a sound you downloaded yourself from a site the searches do not reach. Read its licence on the page it came from. A licence that is not in the list, such as Pixabay’s own, a non-commercial one or “royalty-free”, cannot go in the library.' }),
    h('div', { class: 'row' }, h('label', { text: 'File' }), file),
    field('page', 'Page', 'https://… the page the sound came from'), field('title', 'Title', 'its title on that page'), field('author', 'Author', 'who made or uploaded it'),
    h('div', { class: 'row' }, h('label', { text: 'Licence' }), h('select', { onchange: e => { Y.licence = e.target.value; } }, h('option', { value: '', text: 'Choose…' }), BRING.map(l => h('option', { value: l, text: l, selected: Y.licence === l }))),
      h('button', { class: 'primary', text: 'Add it to the downloaded clips', onclick: go }))];
}
async function pull(c) {
  let clip = c.clip;
  if (!clip) { const r = await act(`Download “${c.title}”`, () => call('pull', { cand: c, note: S.cue ? `For ${S.cue.battle.id}: ${S.cue.c.sound}` : '' })); if (!r) return; clip = c.clip = r.clip; D.clips = (await call('clips')).clips; derive(); }
  openClip(D.clips.find(x => x.clip === clip));
}
function synthPane() {
  const Y = (S.synth ??= { id: null, buf: null });
  const make = async r => { hush(); Y.id = r.id; Y.buf = await renderSynth(r); renderBench(); await ac.resume(); const s = ac.createBufferSource(); s.buffer = Y.buf; s.connect(ac.destination); s.start(); quick = { nodes: [s] }; };
  const keep = async r => {
    const res = await act(`Keep the ${r.name} render`, async () => { const q = new URLSearchParams({ recipe: r.id, title: `${r.name} (synth)`, note: r.recipe }); const x = await fetch(`/api/keep?${q}`, { method: 'POST', body: wav(Y.buf) }); const j = await x.json(); if (!x.ok) throw new Error(j.error); return j; });
    if (!res) return; D.clips = (await call('clips')).clips; derive(); openClip(D.clips.find(x => x.clip === res.clip), r.cue);
  };
  const ww = S.cue && (S.cue.era === 'great-war' || S.cue.era === 'ww2');
  return [h('span', { class: ww ? 'warn' : 'muted', text: ww ? 'The sound spec keeps synths out of the World Wars: real recordings only. A synth here is a labelled stand-in until a recording is found.' : 'Made in the page from noise and oscillators. Each render differs: render until one sounds right, then keep it and cut a take from it.' }),
    h('div', { class: 'cands' }, RECIPES.map(r => h('div', { class: `cand wide${Y.id === r.id ? ' cur' : ''}` },
      h('button', { class: 'small', text: Y.id === r.id ? '↻ Again' : '▶ Render', onclick: () => make(r) }), h('span', { class: 't' }, h('b', { text: r.name }), h('br'), h('small', { text: r.recipe })),
      h('span', { class: 's', text: `${r.dur} s` }), Y.id === r.id && Y.buf ? h('button', { class: 'small primary', text: 'Keep this render', onclick: () => keep(r) }) : h('span'))))];
}

// A clip on the bench, to cut a new take from.
function openClip(c, cue) {
  if (!c) return;
  hush();
  const dur = +c.duration_s || 10, era = S.cue?.era ?? (c.era && eras.includes(c.era) ? c.era : 'common');
  S.clip = { key: `clip:${c.clip}`, clip: c.clip, c, url: `${ROOT}tools/sound-audition/${c.clip}`, src: null, lo: 0, hi: Math.min(dur, 10), limit: 10,
    form: { era, cue: cue ?? S.cue?.take?.m.cue ?? '', kit: '', equipment: c.equipment ?? c.title ?? c.name ?? '', standIn: c.from === 'synth' || !!c.standIn, aircraft: c.aircraft ?? '', kind: 'pass' } };
  S.cand = null; renderBench();
}
function clipBox(row) {
  const s = S.clip, f = s.form, c = s.c, inp = (k, ph, w) => h('input', { type: 'text', placeholder: ph, value: f[k], style: `flex:${w}`, oninput: e => { f[k] = e.target.value.trim(); s.limit = f.cue === 'air' || f.cue === 'transport' ? 30 : 10; }, list: k === 'cue' ? 'cue-names' : null });
  const cut = async use => {
    const mk = editor.marks(s);
    if (!f.cue) return toast('Name the kind of sound first: volley, drum, rain…', true);
    const meta = { kit: f.kit || undefined, equipment: f.equipment || undefined, standIn: f.standIn || undefined, ...(f.cue === 'air' ? { aircraft: f.aircraft, kind: f.kind } : {}), ...(c.from === 'synth' ? { note: `synth: ${c.note}` } : {}) };
    const r = await act('Cut a take', () => call('add', { clip: s.clip, era: f.era, cue: f.cue, span: [mk.in, mk.out], meta }));
    if (!r) return;
    S.clip = null; await refresh({ lib: true });
    toast(`${r.key} is in the library${r.notes.length ? ` (${r.notes.join('; ')})` : ''}`);
    if (use && S.cue) await editCues(`Use ${r.key}`, [[S.cue, { take: r.key }]]); else if (S.tab === 'background') { S.bgRole = 'all'; renderFilters(); renderList(); pickTake(D.byKey.get(r.key)); }
  };
  return h('div', { class: 'box alert' },
    h('div', { class: 'row' }, h('b', { text: `New take from ${s.clip}` }), h('span', { class: 'muted' }, c.page || c.url ? h('a', { href: c.page ?? c.url, target: '_blank', rel: 'noopener', text: c.title ?? c.name ?? 'source' }) : (c.title ?? ''), ` by ${c.author ?? c.username ?? 'unknown'}, `, h('b', { text: c.licence })), h('span', { class: 'spacer' }), h('button', { text: 'Back', title: 'Esc', onclick: back })),
    h('span', { class: 'muted', text: 'Drag on the wave to mark the span (at most 10 s; 30 s for air and transport). P plays it. The cut is made mono, levelled to -18 LUFS and faded, like every take.' }),
    h('div', { class: 'row' }, h('select', { onchange: e => { f.era = e.target.value; } }, eras.map(e => h('option', { value: e, text: `sounds/${e}`, selected: e === f.era }))), inp('cue', 'kind: volley, drum, rain…', '0 0 150px'), inp('kit', 'kit (us, uk, de…)', '0 0 110px'), inp('equipment', 'what it is a recording of', 1),
      f.cue === 'air' ? inp('aircraft', 'aircraft type', '0 0 120px') : null, h('label', {}, h('input', { type: 'checkbox', checked: f.standIn, onchange: e => { f.standIn = e.target.checked; } }), ' stand-in')),
    h('div', { class: 'row' }, row ? h('button', { class: 'primary', text: 'Cut the take and use it for this cue', onclick: () => cut(true) }) : null, h('button', { text: 'Cut the take into the library', onclick: () => cut(false) }),
      h('datalist', { id: 'cue-names' }, CUE_NAMES.map(n => h('option', { value: n })))));
}

// ---------- finish ----------

async function renderFinish() {
  const sec = $('#finish'), rows = D.index.map(e => ({ e, ...tally(D.cues.filter(r => r.battle.id === e.id)) })), all = tally(D.cues);
  const bg = D.takes.filter(t => t.role !== 'scripted'), kept = bg.filter(t => t.status === 'kept').length, parked = D.takes.filter(t => t.m.parked).length;
  const go = (id, filter) => { S.battle = id; S.filter = filter; setTab(filter === 'gaps' ? 'gaps' : 'scripted'); };
  const log = h('pre', { class: 'log', hidden: true }), git = h('pre', { class: 'log', hidden: true });
  const lic = {}; for (const c of D.clips.filter(c => c.clip.startsWith('refs9/'))) lic[c.licence] = (lic[c.licence] ?? 0) + 1;
  const pools = [];
  for (const [war, list] of audit(D.lib, D.battles)) for (const r of list) { const tag = !r.live ? null : r.takes === 0 ? 'silent' : r.takes < TARGET ? 'thin' : null; if (tag && /air|blasts|hooves|transport|rumble/.test(r.layer)) pools.push([war, tag, r]); }
  sec.replaceChildren(
    h('h2', { style: 'margin-top:14px', text: 'Where every battle stands' }),
    h('p', {}, h('b', { text: `${all.f} of ${all.n}` }), ` scripted sounds are final, ${all.g} have nothing to play. Background: ${kept} of ${bg.length} takes kept, ${parked} rejected in the whole library. `,
      h('span', { class: 'muted', text: 'A battle is done when every scripted sound is final. Click a row to work on it.' })),
    h('table', { class: 't' }, h('thead', {}, h('tr', {}, ['Battle', 'War', 'Scripted', 'Final', 'To do', 'Gaps', ''].map(t => h('th', { text: t })))),
      h('tbody', {}, rows.map(r => h('tr', { class: 'link', onclick: () => go(r.e.id, r.g ? 'gaps' : 'open') }, h('td', { text: r.e.name }), h('td', { class: 'muted', text: r.e.war }), h('td', { class: 'n', text: r.n }), h('td', { class: 'n', text: r.f }), h('td', { class: 'n', text: r.n - r.f }),
        h('td', { class: `n ${r.g ? 'bad' : ''}`, text: r.g || '' }), h('td', {}, r.n && r.f === r.n ? chip('good solid', 'done') : h('span', { class: 'bar' }, h('i', { style: `width:${(100 * r.f) / Math.max(1, r.n)}%` }))))))),
    h('h3', { text: 'Held layers with nothing or little to play' }),
    h('p', { class: 'muted', text: `Aircraft, big explosions, the gallop, transports and the far rumble still follow the map by themselves. Silent: the map shows it and no take plays. Thin: under ${TARGET} takes, so it repeats. From the same audit as npm run audit:sound.` }),
    pools.length ? h('table', { class: 't' }, h('tbody', {}, pools.map(([war, tag, r]) => h('tr', {}, h('td', {}, chip(tag === 'silent' ? 'bad' : 'warn', tag)), h('td', { text: `${r.layer} ${r.key}` }), h('td', { class: 'n', text: `${r.takes}/${TARGET}` }), h('td', { class: 'muted', text: war }), h('td', { class: 'muted', text: r.battles.join(', ') }))))) : h('p', { text: 'None.' }),
    h('h3', { text: 'Before testers hear it' }),
    h('p', {}, 'Every change the studio makes is a file in the repo. The check is the test suite: it must pass before the sounds are committed.'),
    h('div', { class: 'row' }, h('button', { class: 'primary', text: 'Run npm run check', onclick: async e => { e.target.disabled = true; log.hidden = false; log.textContent = 'Running…'; try { const r = await call('check', {}); log.textContent = `${r.ok ? 'PASSED' : 'FAILED'}\n\n${r.log.split('\n').filter(l => /!|fail|error|sync:|ok$/i.test(l)).slice(-80).join('\n') || r.log.slice(-4000)}`; } catch (err) { log.textContent = err.message; } e.target.disabled = false; } }),
      h('button', { text: 'What has changed on disk', onclick: async () => { git.hidden = false; git.textContent = (await call('git')).status || 'Nothing: the sounds are as git has them.'; } })),
    log, git,
    Object.keys(lic).length ? h('p', {}, 'Clips the studio downloaded, for the table in THIRD_PARTY.md: ', h('code', { text: `tools/sound-audition/refs9/ | ${Object.values(lic).reduce((a, b) => a + b, 0)} | ${Object.entries(lic).map(([l, n]) => `${l} (${n})`).join(', ')}` })) : null,
    h('p', { class: 'muted' }, 'Then, from the repo root: ', h('code', { text: 'git add sounds battles tools && git commit -s' }), '. A battle’s Sources dialog credits every CC BY take it plays from the library manifests, so a new take is credited as soon as it is cut. Battle sound is still held off for viewers unless the address has ', h('code', { text: '?sound' }), ': testers need that flag, or the hold lifted.'));
}

// ---------- tabs and keys ----------

function setTab(t) {
  hush(); S.tab = t; S.cand = S.clip = null; S.rejecting = false; S.q = '';
  if (t === 'gaps') { S.filter = 'gaps'; S.battle = null; } else if (t === 'scripted' && S.filter === 'gaps') S.filter = 'all';
  for (const b of document.querySelectorAll('#tabs button')) b.classList.toggle('on', b.dataset.tab === t);
  $('#work').hidden = t === 'finish'; $('#finish').hidden = t !== 'finish';
  $('#work').classList.toggle('nobattles', t === 'background'); $('#battles').hidden = t === 'background';
  history.replaceState(null, '', `#${t}`);
  if (t === 'finish') return renderFinish();
  renderFilters(); renderBattles(); renderList(); renderBench();
}
$('#tabs').addEventListener('click', e => { if (e.target.dataset?.tab) setTab(e.target.dataset.tab); });

// Move through the list; `want` skips rows that do not need work.
function step(d, want = () => true) {
  const cur = S.tab === 'background' ? (S.bgRole === 'clips' ? S.clip?.c : S.take) : S.cue, list = S.shown;
  let i = list.indexOf(cur);
  for (i += d; i >= 0 && i < list.length; i += d) if (want(list[i])) break;
  const n = list[i];
  if (!n) { renderBench(); return toast(d > 0 ? 'That was the last one in this list' : 'That is the first one'); }
  if (S.tab === 'background') (S.bgRole === 'clips' ? openClip(n) : pickTake(n)); else pickCue(n);
}
const HELP = [
  ['↑ ↓', 'previous or next in the list'], ['N', 'next one that still needs work'], ['Enter', 'play the sound under the narrator’s line (Scripted)'], ['Space', 'play or stop the sound alone'],
  ['F', 'mark the scripted sound final, and go to the next not final'], ['K', 'keep the take, and go to the next not heard (Background)'], ['X', 'reject the take: it leaves play, its file stays'],
  ['R', 'play the sound round and round, as a held sound repeats'],
  [', .', 'move the scripted sound 0.1 s earlier or later against the narrator (Shift: 0.5 s)'],
  ['Z', 'undo the last change: a click or drag on the waveform, marks, final, keep, reject, a swapped take, a cut, a move against the words (also Ctrl or ⌘ Z)'],
  ['[ ]', 'step through the takes in the swap list, playing each'], ['U', 'use the take on the bench for this cue'], ['Esc', 'back to the cue’s own take'], ['V', 'listen for voices with whisper'],
  ['H', 'spectrum view: a voice shows as stacked wavy bands'], ['I O', 'in and out marks at the playhead'], ['P', 'play the marked span'], ['T', 'take or its source clip'], ['D', 'far filter'], ['L', 'loop'], ['= - 0 S', 'zoom'], ['?', 'this list'],
];
function help() { const el = $('#help'); el.hidden = !el.hidden; if (!el.hidden) el.replaceChildren(h('div', {}, h('h2', { text: 'Keys' }), h('table', {}, HELP.map(([k, t]) => h('tr', {}, h('td', {}, k.split(' ').map(x => [h('kbd', { text: x }), ' '])), h('td', { text: t })))), h('p', { class: 'muted', text: 'Click anywhere to close.' }))); }
$('#keys').onclick = help; $('#help').onclick = help; $('#undo').onclick = undo;
addEventListener('keydown', e => {
  if (e.key === 'Escape' && !$('#help').hidden) return help();
  if (e.target.closest('input, textarea, select')) { if (e.key === 'Escape') e.target.blur(); return; }
  if ((e.metaKey || e.ctrlKey) && !e.shiftKey && e.key.toLowerCase() === 'z') { e.preventDefault(); return undo(); }
  if (e.metaKey || e.ctrlKey || S.tab === 'finish') return;
  const k = e.key.length === 1 ? e.key.toLowerCase() : e.key, sub = subject();
  if (k === '?') help();
  else if (k === 'z') undo();
  else if (k === 'ArrowDown' || k === 'ArrowUp') step(k === 'ArrowDown' ? 1 : -1);
  else if (k === 'n') step(1, x => (x.status ?? 'open') !== 'final' && x.status !== 'kept');
  else if (k === 'Enter' && S.tab !== 'background') inContext();
  else if (k === 'f' && S.cue && S.tab !== 'background' && !S.cand && !S.clip) setFinal(S.cue, S.cue.status !== 'final', true);
  else if (k === 'k' && S.tab === 'background' && S.take && !S.clip) setKept(S.take, S.take.status !== 'kept', true);
  else if (k === 'x' && sub?.m && !sub.m.parked) { S.rejecting = true; renderBench(); }
  else if (k === 'u' && S.cand && S.cue) useCand();
  else if (k === 'v' && sub?.m) voices(sub);
  else if ((k === ',' || k === '.' || k === '<' || k === '>') && S.cue && S.tab !== 'background') nudge((k === ',' || k === '<' ? -1 : 1) * (e.shiftKey ? 0.5 : 0.1));
  else if (k === '[' || k === ']') { if (S.swap === 'library' && S.tab !== 'background') stepCand(k === ']' ? 1 : -1); }
  else if (k === 'Escape') { if (S.rejecting) { S.rejecting = false; renderBench(); } else back(); }
  else { if (k === ' ' && quick) { hush(); e.preventDefault(); return; } if (k === ' ') hush(); editor.key(e); return; }
  e.preventDefault();
});

// ---------- start ----------

try {
  await loadAll();
  const start = location.hash.slice(1);
  if (start === 'types') S.bgRole = 'types'; // #types opens the files by type
  setTab(['scripted', 'gaps', 'background', 'finish'].includes(start) ? start : start === 'types' ? 'background' : 'scripted');
  $('#empty') && S.tab !== 'finish' && renderBench();
  setInterval(newClips, 5000);
  window.addEventListener('focus', newClips);
  document.addEventListener('visibilitychange', newClips);
} catch (e) {
  bench.replaceChildren(h('div', { id: 'empty' }, h('p', { class: 'bad', text: `Could not load: ${e.message}` }), h('p', { text: 'The studio needs its own server. From the repo root: npm run studio' })));
}
window.studio = { S, D, editor, pickCue, pickTake, setTab, subject, refresh }; // for the verification journey
