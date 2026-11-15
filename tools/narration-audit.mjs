// Audits the narration audio itself (docs/specs/narration.md), after tools/narrate.py writes it. tools/narration-check.mjs
// checks the scripts and that each file is current; this measures the files and the seams between them, so hours of
// narration need not be heard end to end to find a bad take.
//
//   npm run audit:narration [-- battle ids]      every battle with audio or a narration script when none are named
//   npm run audit:narration -- --fit [ids]       only whether each line fits its chapter; tools/narrate.py runs this before it spends
//   npm run audit:narration -- --budget [ids]    each chapter's time on screen and the characters a script may run to
//   npm run audit:narration -- --join [ids]      each line that does not fit, joined with the chapter before or after it
//
// Per line: format against narration.json `encoding`; loudness and true peak; silence at each edge; a click at either
// edge; DC offset; clipped samples; the manifest's length; speaking rate against the voice's other lines.
// Per seam, as the page plays it (default and chapter speeds, Follow and Time-lapse on, sim.js advance): whether the
// line fits its chapter, the dead air between one line and the next, and the jump in level across the seam.
// A line with no current file is predicted from its script and the voice's measured pace, so a script is fitted before
// it is paid for.
// Limits are narration.json `audit`. Measurements are cached by file in .cache/narration-audit.json; a file's name is
// a hash of what made it, so a new take is measured afresh.
//
// Exit 0 when nothing passes a limit, 1 with each finding listed.

import { readFileSync, writeFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { execFileSync, spawnSync } from 'node:child_process';
import { normalizeBattle, advance, eventAt, defaultSpeed } from '../sim.js';
import { spokenHash } from './narration-check.mjs';

const config = JSON.parse(readFileSync('narration.json', 'utf8'));
const A = config.audit, enc = config.encoding;
const index = JSON.parse(readFileSync('battles/index.json', 'utf8'));
const CACHE = '.cache/narration-audit.json';
const cache = existsSync(CACHE) ? JSON.parse(readFileSync(CACHE, 'utf8')) : {};
const RATE = 44100, db = x => 20 * Math.log10(Math.max(x, 1e-12));

const args = process.argv.slice(2), fitOnly = args.includes('--fit'), budget = args.includes('--budget') || args.includes('--join');
const join = args.includes('--join');
const named = args.filter(a => !a.startsWith('--'));
const unknown = named.filter(id => !index.some(e => e.id === id));
if (unknown.length) { console.error(`Not in battles/index.json: ${unknown.join(', ')}`); process.exit(2); }

// ---------- one file ----------

function measure(path) {
  const { size, mtimeMs } = statSync(path), key = `${path}:${size}:${mtimeMs}`;
  if (cache[path]?.key === key) return cache[path];
  const probe = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', path], { encoding: 'utf8' }));
  const s = probe.streams.find(x => x.codec_type === 'audio');
  // Loudness: the summary, and short-term loudness every 100 ms for the level at each end of the speech.
  const run = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true:framelog=info', '-f', 'null', '-'],
    { encoding: 'utf8', maxBuffer: 1 << 28 });
  if (run.status !== 0) throw new Error(`ffmpeg could not read ${path}: ${run.stderr.trim().split('\n').pop()}`);
  const log = run.stderr; // ebur128 logs to stderr
  const frames = [...log.matchAll(/t:\s*([\d.]+)\s+TARGET:.*?S:\s*(-?[\d.]+|-inf)/g)].map(m => [+m[1], m[2] === '-inf' ? -Infinity : +m[2]]);
  const summary = log.slice(log.lastIndexOf('Summary:'));
  const I = +summary.match(/I:\s*(-?[\d.]+)/)[1], LRA = +summary.match(/LRA:\s*(-?[\d.]+)/)[1], TP = +summary.match(/Peak:\s*(-?[\d.]+|-inf)/)[1];
  // Samples, decoded to mono float at the encoding's rate, for the edges, DC and clipping.
  const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', path, '-ac', '1', '-ar', String(RATE), '-f', 'f32le', '-'], { maxBuffer: 1 << 30 });
  const x = new Float32Array(raw.buffer, raw.byteOffset, raw.byteLength / 4);
  const win = Math.round(RATE * 0.01), floor = 10 ** (A.silenceDb / 20);
  const rms = (a, b) => { let e = 0; for (let i = a; i < b; i++) e += x[i] * x[i]; return Math.sqrt(e / Math.max(1, b - a)); };
  let first = 0, last = x.length;
  while (first + win <= x.length && rms(first, first + win) < floor) first += win;
  while (last - win >= first && rms(last - win, last) < floor) last -= win;
  const edge = Math.round(RATE * 0.005);
  let peakIn = 0, peakOut = 0, sum = 0, clipped = 0;
  for (let i = 0; i < x.length; i++) {
    const v = Math.abs(x[i]);
    if (i < edge) peakIn = Math.max(peakIn, v);
    if (i >= x.length - edge) peakOut = Math.max(peakOut, v);
    if (v >= 0.999) clipped++;
    sum += x[i];
  }
  const speechAt = first / RATE, speechTo = last / RATE;
  const near = at => frames.reduce((best, f) => (Math.abs(f[0] - at) < Math.abs(best[0] - at) ? f : best), frames[0])?.[1] ?? -Infinity;
  const m = {
    key, codec: s.codec_name, sampleRate: +s.sample_rate, channels: s.channels, bitrate: +(s.bit_rate ?? probe.format.bit_rate),
    seconds: x.length / RATE, I, LRA, TP, lead: speechAt, tail: (x.length - last) / RATE,
    edgeIn: db(peakIn), edgeOut: db(peakOut), dc: db(Math.abs(sum / x.length)), clipped,
    // short-term (3 s) loudness once the first 3 s of speech are in, and at the end of the speech
    startS: near(Math.min(speechAt + 3, speechTo)), endS: near(speechTo),
  };
  cache[path] = m;
  return m;
}

// ---------- every battle ----------

// Real seconds each chapter lasts on screen as the page plays it with no holds: chapter speeds, Follow and Time-lapse on.
function chapterSeconds(b, dt = 1 / 30) {
  const out = b.events.map(() => 0);
  let t = b.startT, cur, speed = defaultSpeed(b);
  while (t < b.endT) {
    const ev = eventAt(b, t);
    if (ev !== cur) { cur = ev; speed = ev?.speed ?? defaultSpeed(b); }
    [t] = advance(b, t, dt, speed, true);
    if (ev) out[b.events.indexOf(ev)] += dt;
  }
  return out;
}

const median = xs => [...xs].sort((p, q) => p - q)[xs.length >> 1];
const battles = index.map(e => {
  const dir = `battles/${e.id}`, raw = JSON.parse(readFileSync(`${dir}/battle.json`, 'utf8'));
  const voice = Object.keys(config.voices).find(v => config.voices[v].wars.includes(e.war)), v = config.voices[voice];
  const manifest = existsSync(`${dir}/audio/manifest.json`) ? JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8')) : null;
  const lines = raw.events.map((ev, i) => {
    const script = ev.narration || ev.text, file = manifest?.chapters[i]?.file, path = file && `${dir}/audio/${file}`;
    const m = path && existsSync(path) ? measure(path) : null;
    // A file made from another script, voice or encoding says nothing about the line as it now stands.
    const current = !!m && file === `${spokenHash(config.speechModel, v.voiceId, v.filter ?? '', enc.version, script)}.m4a`;
    return { script, file, m, current };
  });
  return { id: e.id, dir, raw, voice, manifest, lines };
});

// Each voice's pace, from its current lines: seconds of speech for a character of script, and the silence at a file's ends.
const pace = {};
for (const voice of Object.keys(config.voices)) {
  const own = battles.filter(bt => bt.voice === voice).flatMap(bt => bt.lines).filter(l => l.current);
  if (own.length >= 5) pace[voice] = { perChar: median(own.map(l => (l.m.seconds - l.m.lead - l.m.tail) / l.script.length)), edges: median(own.map(l => l.m.lead + l.m.tail)) };
}

const ids = named.length ? named : battles.filter(bt => bt.manifest || bt.raw.events.some(ev => ev.narration)).map(bt => bt.id);
if (!ids.length) { console.log('No narrated battles to audit.'); process.exit(0); }

const findings = [], notes = [], wordsPerSec = {}, lines = [];
const bitrate = parseFloat(enc.bitrate) * (/k$/i.test(enc.bitrate) ? 1000 : 1);

for (const bt of battles.filter(x => ids.includes(x.id))) {
  const { id, raw, voice, manifest } = bt, b = normalizeBattle(structuredClone(raw));
  const flag = (i, what, kind = 'other', score = 0) => findings.push({ kind, score, text: `${id}${i == null ? '' : ` #${i + 1} "${raw.events[i].title}"`}: ${what}` });
  if (b.events.length !== raw.events.length) { flag(null, `normalizeBattle keeps ${b.events.length} of ${raw.events.length} chapters; seams are not measured`); continue; }
  const ms = bt.lines.map(({ m, file, script }, i) => {
    if (!manifest || fitOnly || budget) return m;
    if (!m) { flag(i, 'no audio: this chapter plays silent', 'no audio'); return null; }
    const line = manifest.chapters[i];
    if (m.codec !== 'aac' || m.channels !== 1 || m.sampleRate !== enc.sampleRate) flag(i, `${m.codec}, ${m.channels} ch, ${m.sampleRate} Hz; want mono aac at ${enc.sampleRate} Hz`, 'format');
    if (Math.abs(m.bitrate - bitrate) > bitrate * 0.15) flag(i, `${(m.bitrate / 1000).toFixed(0)} kbit/s; want ${enc.bitrate}`, 'format');
    if (m.I < enc.lufs - A.lufsBelow) flag(i, `${m.I.toFixed(1)} LUFS, more than ${A.lufsBelow} LU under ${enc.lufs} (peaks held it down)`, 'loudness', enc.lufs - m.I);
    if (m.I > enc.lufs + A.lufsAbove) flag(i, `${m.I.toFixed(1)} LUFS, over ${enc.lufs}`, 'loudness', m.I - enc.lufs);
    if (m.TP > enc.truePeak + A.truePeakOver) flag(i, `true peak ${m.TP.toFixed(1)} dBTP, over ${enc.truePeak}`, 'true peak', m.TP);
    // A tight start is how the voice comes; only a loud first 5 ms (below) means a cut word.
    if (m.lead > A.leadMax) flag(i, `lead silence ${(m.lead * 1000).toFixed(0)} ms, over ${A.leadMax * 1000} ms`, 'lead silence long', m.lead);
    if (m.tail < A.tail[0]) flag(i, `tail silence ${(m.tail * 1000).toFixed(0)} ms: speech may be cut at the end`, 'tail silence short', -m.tail);
    if (m.tail > A.tail[1]) flag(i, `tail silence ${(m.tail * 1000).toFixed(0)} ms, over ${A.tail[1] * 1000} ms`, 'tail silence long', m.tail);
    if (m.edgeIn > A.onsetDb) flag(i, `starts on sound (${m.edgeIn.toFixed(0)} dBFS in the first 5 ms): a cut word or click`, 'starts on sound', m.edgeIn);
    if (m.edgeOut > A.endDb) flag(i, `ends on sound (${m.edgeOut.toFixed(0)} dBFS in the last 5 ms): a cut word or click`, 'ends on sound', m.edgeOut);
    if (m.dc > A.dcDb) flag(i, `DC offset ${m.dc.toFixed(0)} dBFS`, 'DC offset', m.dc);
    if (m.clipped) flag(i, `${m.clipped} samples at full scale`, 'clipping', m.clipped);
    if (Math.abs(m.seconds - line.seconds) > 0.05) flag(i, `manifest says ${line.seconds} s, the file is ${m.seconds.toFixed(2)} s (rerun tools/narrate.py)`, 'manifest');
    const wps = script.split(/\s+/).filter(Boolean).length / Math.max(0.1, m.seconds - m.lead - m.tail);
    (wordsPerSec[voice] ??= []).push(wps);
    lines.push({ id, i, voice, wps, flag });
    return m;
  });

  // Fit: the line and the beat after it against the chapter's time on screen. A line with no current file is predicted.
  const secs = chapterSeconds(b), p = pace[voice];
  if (!p) { flag(null, `the ${voice} voice has fewer than 5 measured lines, so no line can be predicted`, 'fit'); continue; }
  const say = chars => chars * p.perChar * (1 + A.predictMargin) + p.edges; // predicted, on the long side
  const room = (s, share) => Math.max(0, Math.floor((s / share - A.beat - p.edges) / p.perChar / (1 + A.predictMargin))); // characters that fit s seconds
  const have = i => bt.lines[i].current ? bt.lines[i].m.seconds : say(bt.lines[i].script.length);
  const last = bt.lines.length - 1, fits = i => i === last || secs[i] / (have(i) + A.beat) >= A.minPace;
  const cut = i => fits(i) ? 0 : Math.max(0, bt.lines[i].script.length - room(secs[i], A.minPace));
  if (join) {
    // One line for two chapters: the earlier chapter's title, `t` and `speed` run across both spans, and one file's edge silence goes.
    const pairs = [...new Set(bt.lines.flatMap((_, i) => fits(i) ? [] : [i - 1, i]).filter(j => j >= 0 && j < last))];
    const speedOf = ev => ev.speed ?? defaultSpeed(b);
    const rows = pairs.map(j => {
      const joined = structuredClone(raw);
      joined.events.splice(j + 1, 1);
      const s = chapterSeconds(normalizeBattle(joined))[j], line = have(j) + have(j + 1) - p.edges, share = s / (line + A.beat);
      const chars = bt.lines[j].script.length + bt.lines[j + 1].script.length;
      const after = j + 1 === last ? 0 : Math.max(0, chars - room(s, A.minPace)), apart = cut(j) + cut(j + 1);
      const [e1, e2] = [raw.events[j], raw.events[j + 1]], gap = (b.events[j + 1].t - b.events[j].t) / 60;
      const speeds = speedOf(e1) === speedOf(e2) ? '' : `; #${j + 2}'s span plays at ${speedOf(e1)}x, not ${speedOf(e2)}x`;
      return { gain: apart - after, text: `#${j + 1}+#${j + 2} "${e1.title}" + "${e2.title}": ${secs[j].toFixed(1)} + ${secs[j + 1].toFixed(1)} s -> ${s.toFixed(1)} s on screen, `
        + `line ${line.toFixed(1)} s, clock at ${Math.min(100, share * 100).toFixed(0)}%. ${j + 1 === last ? 'Closing, may run over' : after ? `Cut ${after} of ${chars} characters` : 'Fits'}; `
        + `apart, cut ${apart}. ${gap.toFixed(0)} min apart in the battle${speeds}.` };
    }).sort((x, y) => y.gain - x.gain);
    if (rows.length) console.log(`\n${id}: ${rows.filter(r => r.gain > 0).length} of ${rows.length} joins save characters\n${rows.map(r => `  ${r.gain > 0 ? `saves ${String(r.gain).padStart(4)}` : '  no gain '}  ${r.text}`).join('\n')}`);
    continue;
  }
  if (budget) console.log(`\n${id}: the ${voice} voice, ${(1 / p.perChar).toFixed(1)} characters a second\n   #  on screen  fits  at ${A.minPace * 100}%  script  title`);
  bt.lines.forEach(({ current, script }, i) => {
    const closing = i === last, need = have(i) + A.beat, share = secs[i] / need;
    const scripted = raw.events[i].narration ? '' : ' (text, no script yet)';
    if (budget) return console.log(`  ${String(i + 1).padStart(2)}  ${secs[i].toFixed(1).padStart(7)} s  ${String(room(secs[i], 1)).padStart(4)}  ${String(room(secs[i], A.minPace)).padStart(7)}  ${String(script.length).padStart(6)}  ${raw.events[i].title}${closing ? ' (closing)' : share < A.minPace ? '  <- does not fit' : ''}${scripted}`);
    if (share >= A.minPace) return;
    const what = `the line ${current ? 'runs' : 'is predicted at'} ${have(i).toFixed(1)} s and its chapter lasts ${secs[i].toFixed(1)} s`;
    if (closing) return notes.push(`${id} #${i + 1} "${raw.events[i].title}" (closing, the battle is over): ${what}; the clock holds ${(need - secs[i]).toFixed(1)} s`);
    flag(i, `${what}, so the clock would run at ${(share * 100).toFixed(0)}% of its pace. Cut the script from ${script.length} to ${room(secs[i], A.minPace)} characters, or give the chapter ${(need * A.minPace - secs[i]).toFixed(1)} s more${scripted}`, 'fit', -share);
  });
  if (fitOnly || budget) continue;

  ms.forEach((m, i) => {
    const next = ms[i + 1];
    if (!m || !next) return;
    const air = Math.max(0, secs[i] - m.seconds) + m.tail + next.lead;
    if (air > A.maxAir) flag(i, `${air.toFixed(1)} s of dead air before the next line`, 'dead air', air);
    const jump = Math.abs(m.endS - next.startS);
    if (Number.isFinite(jump) && jump > A.seamJumpLu) flag(i, `level jumps ${jump.toFixed(1)} LU into the next line (${m.endS.toFixed(1)} to ${next.startS.toFixed(1)} LUFS short-term)`, 'seam level jump', jump);
  });
}

// Speaking rate against the median of the voice's lines: a take far off it was rushed, dragged or cut short.
for (const l of lines) {
  const all = [...wordsPerSec[l.voice]].sort((p, q) => p - q), med = all[all.length >> 1];
  if (all.length >= 5 && Math.abs(l.wps / med - 1) > A.rateSpread) l.flag(l.i, `${l.wps.toFixed(2)} words/s against the ${l.voice} voice's ${med.toFixed(2)}`, 'speaking rate', Math.abs(l.wps / med - 1));
}

mkdirSync('.cache', { recursive: true });
writeFileSync(CACHE, JSON.stringify(cache));
if (budget) process.exit(0);
if (notes.length) console.log(`${notes.join('\n')}\n`);
if (findings.length) {
  // By check, worst first: the first few of each, and every one in the file below.
  const kinds = Map.groupBy(findings, f => f.kind), FULL = '.cache/narration-audit-findings.txt';
  for (const [kind, fs] of [...kinds].sort((p, q) => q[1].length - p[1].length)) {
    fs.sort((p, q) => q.score - p.score);
    console.log(`${kind}: ${fs.length}`);
    for (const f of fs.slice(0, fitOnly ? Infinity : A.show)) console.log(`  ${f.text}`);
    if (!fitOnly && fs.length > A.show) console.log(`  … ${fs.length - A.show} more`);
  }
  writeFileSync(FULL, findings.map(f => `${f.kind}\t${f.text}`).join('\n') + '\n');
  console.log(`\n${findings.length} finding(s) in ${ids.length} battle(s)${fitOnly ? '' : `, ${lines.length} lines`}. Every one: ${FULL}`);
  process.exit(1);
}
console.log(`narration audit: ok (${ids.length} battle(s)${fitOnly ? ', fit only' : `, ${lines.length} lines`})`);
