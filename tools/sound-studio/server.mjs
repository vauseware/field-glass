// The sound studio's server: serves the repo to the page and does what the page asks for on disk. Run: npm run studio
//
//   node tools/sound-studio/server.mjs [--port 8017]
//
// It listens on this machine only. Everything it changes is a file in the repo, so git shows each change and can undo
// it: sounds/<era>/manifest.json and takes, battles/<id>/make.py and battle.json, tools/sound-audition/refs9/,
// tools/sound-review/sources.json and tools/sound-studio/state.json. See README.md beside this file.

import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync, existsSync, statSync, createReadStream, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { join, normalize, extname, dirname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir, tmpdir } from 'node:os';

const HERE = dirname(fileURLToPath(import.meta.url)), REPO = join(HERE, '..', '..');
const pi = process.argv.indexOf('--port'), PORT = pi > 0 ? Number(process.argv[pi + 1]) : Number(process.env.PORT) || 8017;
const STATE = join(HERE, 'state.json'), AUDITION = join(REPO, 'tools', 'sound-audition');
const ERAS = ['common', 'flintlock', 'percussion', 'great-war', 'ww2'];
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css',
  '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.ogg': 'audio/ogg', '.svg': 'image/svg+xml', '.png': 'image/png', '.md': 'text/plain; charset=utf-8' };

const readJSON = p => JSON.parse(readFileSync(p, 'utf8'));
const writeJSON = (p, v) => writeFileSync(p, JSON.stringify(v, null, 1) + '\n');
const VOICE_TAG = /[\[(][^\])]*\b(speak|talk|laugh|chatter|voice|shout|yell|cheer|murmur|whisper|sing|crowd|announc|narrat|convers)\w*[^\])]*[\])]/i;
class Refused extends Error {}
const refuse = msg => { throw new Refused(msg); };

// Run a program to its end: { code, out, err }. `input` goes to its stdin.
function run(cmd, args, { input, env } = {}) {
  return new Promise(resolve => {
    const p = spawn(cmd, args, { cwd: REPO, env: { ...process.env, ...env } });
    let out = '', err = '';
    p.stdout.on('data', d => { out += d; }); p.stderr.on('data', d => { err += d; });
    p.on('error', e => resolve({ code: 127, out, err: `${cmd}: ${e.message}` }));
    p.on('close', code => resolve({ code, out, err }));
    p.stdin.end(input ?? '');
  });
}
// studio.py: one JSON object in, one out.
async function studio(cmd, req) {
  const r = await run('python3', ['-I', join(HERE, 'studio.py'), cmd], { input: JSON.stringify(req) });
  if (r.code) refuse((r.err.trim().split('\n').at(-1) || `studio.py ${cmd} failed`).replace(/^studio: /, ''));
  return JSON.parse(r.out);
}
// Write one take back to its manifest. Python writes it, as it writes every other change to the library, so the
// file's numbers keep their spelling (0.0, not 0) and a change shows in git as the one take it touched.
const PUT_TAKE = `import json, sys
path, take = sys.argv[1], json.load(sys.stdin)
man = json.load(open(path, encoding='utf-8'))
old = next(t for t in man if t.get('file') == take['file'])
for k in [k for k in old if k not in take]:
    del old[k]
for k, v in take.items():
    if k not in old or old[k] != v:
        old[k] = v
with open(path, 'w', encoding='utf-8') as fh:
    json.dump(man, fh, indent=1, ensure_ascii=False)
    fh.write('\\n')
`;
async function putTake(era, m) {
  const r = await run('python3', ['-I', '-c', PUT_TAKE, manifestOf(era)], { input: JSON.stringify(m) });
  if (r.code) refuse(r.err.trim().split('\n').at(-1) || 'the manifest could not be written');
}
// Changes to the repo run one at a time, in the order asked.
let last = Promise.resolve();
const inTurn = fn => { const next = last.then(fn, fn); last = next.catch(() => {}); return next; };

const state = () => (existsSync(STATE) ? readJSON(STATE) : { cues: {}, takes: {} });
const manifestOf = era => join(REPO, 'sounds', era, 'manifest.json');
function takeIn(key) {
  const [era, file] = String(key).split('/');
  if (!ERAS.includes(era)) refuse(`no such take: ${key}`);
  const man = readJSON(manifestOf(era)), m = man.find(e => e.file === file) ?? refuse(`no such take: ${key}`);
  return { era, man, m };
}

// ---------- what the page may ask for ----------

const api = {
  'GET state': async () => state(),
  // { kind: 'cues' | 'takes', key, value }: one record of the review. A null value forgets it.
  'POST state': req => inTurn(async () => {
    if (!['cues', 'takes'].includes(req.kind) || typeof req.key !== 'string') refuse('state wants { kind, key, value }');
    const s = state();
    if (req.value == null) delete s[req.kind][req.key]; else s[req.kind][req.key] = req.value;
    s[req.kind] = Object.fromEntries(Object.entries(s[req.kind]).sort(([a], [b]) => (a < b ? -1 : 1)));
    writeJSON(STATE, s);
    return { ok: true };
  }),
  'POST cue': req => inTurn(() => studio('cue', req)),
  // { key, reason }: park a take with its reason (the library's soft delete), or unpark it with a null reason.
  'POST park': req => inTurn(async () => {
    const { era, man, m } = takeIn(req.key);
    if (req.reason == null) delete m.parked; else m.parked = String(req.reason).trim() || 'rejected on review';
    await putTake(era, m);
    return { take: m };
  }),
  // { key, set }: the words on a take. What plays it (cue, file, trim, licence) is not set here.
  'POST describe': req => inTurn(async () => {
    const { era, man, m } = takeIn(req.key);
    for (const [k, v] of Object.entries(req.set ?? {})) {
      if (!['kit', 'equipment', 'standIn', 'note', 'match', 'units', 'aircraft', 'kind'].includes(k)) refuse(`a take's ${k} is not set here`);
      if (v == null || v === '' || v === false) delete m[k]; else m[k] = v;
    }
    await putTake(era, m);
    return { take: m };
  }),
  // { key, loop }: the seconds a repeat of the take overlaps the one before, for a cue that holds it (ADR-0040). null: none.
  'POST loop': req => inTurn(async () => {
    const { era, man, m } = takeIn(req.key);
    if (req.loop == null) delete m.loop;
    else { const x = Number(req.loop); if (!(x > 0 && x <= m.seconds / 2)) refuse(`a loop's overlap is seconds, over 0 and at most half the take (${(m.seconds / 2).toFixed(2)} s)`); m.loop = +x.toFixed(3); }
    await putTake(era, m);
    return { take: m };
  }),
  // { key, in, out, fade? }: cut the take again from its source clip, in source seconds (apply_trims.py, levelled as ever).
  'POST recut': req => inTurn(async () => {
    takeIn(req.key);
    const tmp = join(tmpdir(), `studio-recut-${process.pid}.json`);
    writeJSON(tmp, { takes: { [req.key]: { in: Number(req.in), out: Number(req.out), verdict: 'trim', ...(req.fade ? { fade: req.fade.map(Number) } : {}) } } });
    const r = await run('python3', ['-I', join(REPO, 'tools', 'sound-review', 'apply_trims.py'), tmp]);
    rmSync(tmp, { force: true });
    if (r.code) refuse((r.err.trim().split('\n').at(-1) || 'apply_trims.py failed').replace(/^apply_trims: /, ''));
    return { take: takeIn(req.key).m, log: r.out.trim() };
  }),
  'POST search': req => studio('search', req),
  'POST pull': req => inTurn(() => studio('pull', req)),
  'POST add': req => inTurn(() => studio('add', req)),
  // Every clip the audition passes downloaded, with its folder: the page lists the ones no take was cut from.
  'GET clips': async () => {
    const out = [];
    for (const d of readdirSync(AUDITION).filter(d => /^refs\d*$/.test(d)).sort((a, b) => a.length - b.length || (a < b ? -1 : 1))) {
      const p = join(AUDITION, d, 'manifest.json');
      if (existsSync(p)) for (const e of readJSON(p)) if (existsSync(join(AUDITION, d, e.file))) out.push({ ...e, clip: `${d}/${e.file}` });
    }
    return { clips: out };
  },
  'POST check': () => inTurn(async () => {
    const r = await run('node', ['tools/check.mjs']);
    return { ok: r.code === 0, log: (r.out + r.err).trim() };
  }),
  'GET git': async () => ({ status: (await run('git', ['status', '--short', '--', 'sounds', 'battles', 'tools/sound-audition', 'tools/sound-review', 'tools/sound-studio'])).out }),
  // { key } or { clip }: the words whisper hears in a take or a clip, to find a voice in it. Cached by file and date.
  'POST voices': async req => {
    const path = req.key ? join(REPO, 'sounds', normalize(req.key)) : join(AUDITION, normalize(String(req.clip)));
    if (!path.startsWith(REPO + sep) || !existsSync(path)) refuse('no such file');
    const model = process.env.WHISPER_MODEL || join(homedir(), 'models/whisper/ggml-small.en.bin');
    if (!existsSync(model)) refuse(`no whisper model at ${model}: set WHISPER_MODEL`);
    const dir = join(REPO, '.cache', 'sound-voices'), id = `v2-${(req.key ?? req.clip).replace(/[^\w.-]+/g, '_')}-${Math.round(statSync(path).mtimeMs)}`;
    const cached = join(dir, `${id}.json`);
    if (existsSync(cached)) return readJSON(cached);
    mkdirSync(dir, { recursive: true });
    const wav = join(tmpdir(), `${id}.wav`), of = join(tmpdir(), id);
    let r = await run('ffmpeg', ['-hide_banner', '-v', 'error', '-y', '-i', path, '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', wav]);
    if (r.code) refuse(`ffmpeg: ${r.err.trim().split('\n').at(-1)}`);
    r = await run('whisper-cli', ['-m', model, '-f', wav, '-oj', '-of', of, '-np']);
    if (r.code) { rmSync(wav, { force: true }); refuse(`whisper-cli: ${r.err.trim().split('\n').at(-1) || 'not found on the path'}`); }
    // Whisper names a noise in brackets ("[gunshot]", "(wind blowing)"), and so a voice it cannot write down
    // ("(speaking in foreign language)", "(laughing)"). Words, and a bracket that names a voice, are kept.
    const heard = readJSON(`${of}.json`).transcription.map(t => ({ s: t.offsets.from / 1000, e: t.offsets.to / 1000, text: t.text.trim() }))
      .filter(t => VOICE_TAG.test(t.text) || t.text.replace(/[\[(][^\])]*[\])]/g, '').replace(/[^\p{L}\p{N}]+/gu, '').length > 1);
    rmSync(wav, { force: true }); rmSync(`${of}.json`, { force: true });
    const out = { heard, at: new Date().toISOString() };
    writeJSON(cached, out);
    return out;
  },
};

// A sound the page rendered itself (a synth), sent as a WAV: filed in refs9/ as Dave's own.
async function keepSynth(url, body) {
  const tmp = join(tmpdir(), `studio-synth-${process.pid}.wav`);
  writeFileSync(tmp, body);
  try { return await inTurn(() => studio('keep', { path: tmp, recipe: url.searchParams.get('recipe') ?? 'synth', title: url.searchParams.get('title') ?? '', note: url.searchParams.get('note') ?? '' })); }
  finally { rmSync(tmp, { force: true }); }
}

// A sound file Dave downloaded himself, from a site the searches do not reach: filed in refs9/ with the page it came
// from, its author and its licence, which he reads off that page. studio.py refuses a licence the library may not hold.
async function bringFile(url, body) {
  const q = k => url.searchParams.get(k) ?? '', tmp = join(tmpdir(), `studio-bring-${process.pid}`);
  writeFileSync(tmp, body);
  try { return await inTurn(() => studio('bring', { path: tmp, name: q('name'), page: q('page'), title: q('title'), author: q('author'), licence: q('licence'), note: q('note') })); }
  finally { rmSync(tmp, { force: true }); }
}

// ---------- http ----------

const send = (res, code, body, type = 'application/json') => { res.writeHead(code, { 'Content-Type': type, 'Cache-Control': 'no-store' }); res.end(typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body)); };
const bodyOf = req => new Promise((resolve, reject) => {
  const chunks = []; let n = 0;
  req.on('data', c => { n += c.length; if (n > 64 << 20) { reject(new Refused('too large')); req.destroy(); } else chunks.push(c); });
  req.on('end', () => resolve(Buffer.concat(chunks))); req.on('error', reject);
});

createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  try {
    if (url.pathname.startsWith('/api/')) {
      // Only this page may ask: a request from another site's page carries that site's Origin.
      const origin = req.headers.origin;
      if (origin && new URL(origin).host !== req.headers.host) return send(res, 403, { error: 'not from this page' });
      if (!/^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(req.headers.host ?? '')) return send(res, 403, { error: 'this machine only' });
      const name = url.pathname.slice(5);
      if (req.method === 'POST' && name === 'keep') return send(res, 200, await keepSynth(url, await bodyOf(req)));
      if (req.method === 'POST' && name === 'bring') return send(res, 200, await bringFile(url, await bodyOf(req)));
      const fn = api[`${req.method} ${name}`];
      if (!fn) return send(res, 404, { error: `no such call: ${req.method} ${name}` });
      const body = req.method === 'POST' ? JSON.parse((await bodyOf(req)).toString('utf8') || '{}') : {};
      return send(res, 200, await fn(body));
    }
    if (url.pathname === '/') { res.writeHead(302, { Location: '/tools/sound-studio/' }); return res.end(); }
    let path = normalize(join(REPO, decodeURIComponent(url.pathname)));
    if (path !== REPO && !path.startsWith(REPO + sep)) return send(res, 403, 'no', 'text/plain');
    if (existsSync(path) && statSync(path).isDirectory()) {
      if (!url.pathname.endsWith('/')) { res.writeHead(302, { Location: url.pathname + '/' }); return res.end(); }
      path = join(path, 'index.html');
    }
    if (!existsSync(path)) return send(res, 404, 'not found', 'text/plain');
    res.writeHead(200, { 'Content-Type': TYPES[extname(path)] ?? 'application/octet-stream', 'Content-Length': statSync(path).size, 'Cache-Control': 'no-store' });
    createReadStream(path).pipe(res);
  } catch (e) {
    send(res, e instanceof Refused ? 400 : 500, { error: e.message });
    if (!(e instanceof Refused)) console.error(e);
  }
}).listen(PORT, '127.0.0.1', () => console.log(`Sound studio: http://localhost:${PORT}/`));
