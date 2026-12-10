// Audits the narration audio itself (docs/specs/narration.md), after tools/narrate.py writes it. tools/narration-check.mjs
// checks the scripts and that each file is current; this measures the files and the seams between them, so hours of
// narration need not be heard end to end to find a bad take.
//
//   npm run audit:narration [-- battle ids]      every battle with audio or a narration script when none are named
//   npm run audit:narration -- --fit [ids]       only whether each line fits its chapter; tools/narrate.py runs this before it spends
//   npm run audit:narration -- --budget [ids]    each chapter's time on screen and the characters a script may run to
//   npm run audit:narration -- --join [ids]      each line that does not fit, joined with the chapter before or after it
//   npm run audit:narration -- --lint [ids]      spoken-script hygiene: map/source leaks, formula tags, pre-metric units, voice rules
//   npm run audit:narration -- --pace            each voice's pace measured from its current files, to pin in narration.json
//
// Per line: format against narration.json `encoding`; loudness and true peak; silence at each edge; a click at either
// edge; DC offset; clipped samples; the manifest's length; speaking rate against the voice's other lines.
// Per seam, as the page plays it (default and chapter speeds, Follow and Time-lapse on, sim.js advance): whether the
// line fits its chapter, the dead air between one line and the next with the clock's hurry after each line (ADR-0035),
// and the jump in level across the seam.
// A line with no current file is predicted from its script and the voice's measured pace, so a script is fitted before
// it is paid for.
// Limits are narration.json `audit`. Measurements are cached by file in .cache/narration-audit.json; a file's name is
// a hash of what made it, so a new take is measured afresh.
//
// Exit 0 when nothing passes a limit, 1 with each finding listed.

import { readFileSync, writeFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { execFileSync, spawnSync } from 'node:child_process';
import { normalizeBattle, defaultSpeed, chapterSeconds } from '../sim.js';
import { spokenHash, lintNarration } from './narration-check.mjs';

const config = JSON.parse(readFileSync('narration.json', 'utf8'));
const A = config.audit, enc = config.encoding;
const index = JSON.parse(readFileSync('battles/index.json', 'utf8'));
const CACHE = '.cache/narration-audit.json';
const cache = existsSync(CACHE) ? JSON.parse(readFileSync(CACHE, 'utf8')) : {};
const RATE = 44100, db = x => 20 * Math.log10(Math.max(x, 1e-12));

const args = process.argv.slice(2), fitOnly = args.includes('--fit'), budget = args.includes('--budget') || args.includes('--join');
const join = args.includes('--join'), lintOnly = args.includes('--lint');
const named = args.filter(a => !a.startsWith('--'));
const unknown = named.filter(id => !index.some(e => e.id === id));
if (unknown.length) { console.error(`Not in battles/index.json: ${unknown.join(', ')}`); process.exit(2); }

if (lintOnly) {
  const targets = named.length ? index.filter(e => named.includes(e.id)) : index;
  let bad = 0;
  for (const e of targets) {
    const raw = JSON.parse(readFileSync(`battles/${e.id}/battle.json`, 'utf8'));
    const probs = lintNarration(raw, e.war);
    for (const p of probs) console.log(`  ! ${e.id}: ${p}`);
    bad += probs.length;
  }
  if (bad) { console.log(`\nnarration lint: ${bad} finding(s) in ${targets.length} battle(s)`); process.exit(1); }
  console.log(`narration lint: ok (${targets.length} battle(s))`);
  process.exit(0);
}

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
// A voice with fewer than 5 current lines, as when every narrated battle of its war has a new script, uses the pace
// last measured for it, pinned in narration.json (`pace`). `--pace` prints the measured paces to pin.
const pace = {}, measured = {};
for (const voice of Object.keys(config.voices)) {
  const own = battles.filter(bt => bt.voice === voice).flatMap(bt => bt.lines).filter(l => l.current);
  if (own.length >= 5) measured[voice] = { perChar: median(own.map(l => (l.m.seconds - l.m.lead - l.m.tail) / l.script.length)), edges: median(own.map(l => l.m.lead + l.m.tail)), lines: own.length };
  pace[voice] = measured[voice] ?? (config.voices[voice].pace && { ...config.voices[voice].pace, pinned: true });
}
if (args.includes('--pace')) {
  for (const voice of Object.keys(config.voices)) {
    const p = measured[voice];
    console.log(p ? `${voice}: "pace": { "perChar": ${p.perChar.toFixed(5)}, "edges": ${p.edges.toFixed(2)} }  (${p.lines} lines)`
      : `${voice}: fewer than 5 current lines, ${pace[voice] ? 'using the pinned pace' : 'and no pinned pace'}`);
  }
  process.exit(0);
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
  if (!p) { flag(null, `the ${voice} voice has fewer than 5 measured lines and no pace in narration.json, so no line can be predicted`, 'fit'); continue; }
  const say = chars => chars * p.perChar * (1 + A.predictMargin) + p.edges; // predicted, on the long side
  const room = (s, share) => Math.max(0, Math.floor((s / share - A.beat - p.edges) / p.perChar / (1 + A.predictMargin))); // characters that fit s seconds
  const have = i => bt.lines[i].current ? bt.lines[i].m.seconds : say(bt.lines[i].script.length);
  const last = bt.lines.length - 1;
  // A run: a chapter and the joined chapters after it. Each line starts as its chapter begins or as the line before ends,
  // whichever is later, with the clock at `r` of its pace; the run fits when its last line and the beat end within it.
  const runs = marks => marks.reduce((rs, j, i) => (j && i ? rs.at(-1).push(i) : rs.push([i]), rs), []);
  const over = (run, r, len = have) => { let entry = 0, end = 0; for (const k of run) { end = Math.max(entry, end) + len(k); entry += secs[k] / r; } return end + A.beat - entry; };
  const shareOf = run => { if (over(run, 1) <= 0) return 1; let lo = 0, hi = 1; for (let n = 0; n < 30; n++) { const r = (lo + hi) / 2; if (over(run, r) <= 0) lo = r; else hi = r; } return lo; };
  // A cut script is a new take, so the cut is reckoned on predicted lengths.
  const ends = run => run.includes(last) || run[0] === 0; // the page waits on the first frame for the opening run, and the closing one may run over
  const cutOf = run => ends(run) || shareOf(run) >= A.minPace ? 0
    : Math.min(run.reduce((s, k) => s + bt.lines[k].script.length, 0), Math.ceil(over(run, A.minPace, k => say(bt.lines[k].script.length)) / p.perChar / (1 + A.predictMargin)));
  const late = (run, k) => { const r = Math.max(A.minPace, Math.min(1, shareOf(run))); let entry = 0, end = 0; // seconds k's chapter is on screen before its line can start
    for (const i of run) { if (i === k) return Math.max(0, end - entry); end = Math.max(entry, end) + have(i); entry += secs[i] / r; } };
  const joined = raw.events.map(ev => !!ev.joined), title = i => `"${raw.events[i].title}"`;
  if (join) {
    // Each run that does not fit, joined to the run before it or the run after: the later run's first chapter marked `joined`.
    const rs = runs(joined), tries = new Set();
    rs.forEach((run, n) => { if (cutOf(run)) { if (n > 0) tries.add(run[0]); if (n + 1 < rs.length) tries.add(rs[n + 1][0]); } });
    const rows = [...tries].map(k => {
      const run = runs(joined.with(k, true)).find(r => r.includes(k));
      const apart = runs(joined).filter(r => r.some(i => run.includes(i))).reduce((s, r) => s + cutOf(r), 0);
      const after = cutOf(run), gap = (b.events[k].t - b.events[k - 1].t) / 60, chars = run.reduce((s, i) => s + bt.lines[i].script.length, 0);
      const span = run.reduce((s, i) => s + secs[i], 0), lines = run.reduce((s, i) => s + have(i), 0);
      return { gain: apart - after, text: `#${k + 1} ${title(k)} joined to #${k} ${title(k - 1)}: ${run.length} chapters, ${lines.toFixed(1)} s of lines in ${span.toFixed(1)} s on screen, clock at ${(shareOf(run) * 100).toFixed(0)}%. `
        + `${run.includes(last) ? 'Closing, may run over' : after ? `Cut ${after} of ${chars} characters` : 'Fits'}; apart, cut ${apart}. The line before reads ${late(run, k).toFixed(0)} s into #${k + 1}; ${gap.toFixed(0)} min apart in the battle.` };
    }).sort((x, y) => y.gain - x.gain);
    if (rows.length) console.log(`\n${id}: ${rows.filter(r => r.gain > 0).length} of ${rows.length} joins save characters\n${rows.map(r => `  ${r.gain > 0 ? `saves ${String(r.gain).padStart(4)}` : '  no gain '}  ${r.text}`).join('\n')}`);
    continue;
  }
  const misfit = new Set(runs(joined).filter(r => !ends(r) && shareOf(r) < A.minPace).map(r => r[0]));
  if (budget) {
    console.log(`\n${id}: the ${voice} voice, ${(1 / p.perChar).toFixed(1)} characters a second${p.pinned ? ' (pinned in narration.json)' : ''}\n   #  on screen  fits  at ${A.minPace * 100}%  script  title`);
    bt.lines.forEach(({ script }, i) => console.log(`  ${String(i + 1).padStart(2)}  ${secs[i].toFixed(1).padStart(7)} s  ${String(room(secs[i], 1)).padStart(4)}  ${String(room(secs[i], A.minPace)).padStart(7)}  ${String(script.length).padStart(6)}  ${raw.events[i].title}`
      + `${joined[i] ? ' (joined)' : ''}${i === last ? ' (closing)' : i === 0 ? ' (opening)' : misfit.has(i) ? `  <- does not fit${joined[i + 1] ? ' with the chapters joined to it' : ''}` : ''}${raw.events[i].narration ? '' : ' (text, no script yet)'}`));
    continue;
  }
  for (const run of runs(joined)) {
    const [i] = run, j = run.at(-1), share = shareOf(run);
    if (share >= A.minPace) continue;
    const lines = run.reduce((s, k) => s + have(k), 0), span = run.reduce((s, k) => s + secs[k], 0), more = (over(run, A.minPace) * A.minPace).toFixed(1);
    const scripted = run.every(k => raw.events[k].narration) ? '' : ' (text, no script yet)';
    const what = run.length > 1
      ? `with ${run.length - 1} chapter(s) joined to it, to #${j + 1} ${title(j)}, its lines run ${lines.toFixed(1)} s and the chapters last ${span.toFixed(1)} s`
      : `the line ${bt.lines[i].current ? 'runs' : 'is predicted at'} ${have(i).toFixed(1)} s and its chapter lasts ${secs[i].toFixed(1)} s`;
    if (run.includes(last)) { notes.push(`${id} #${i + 1} ${title(i)} (closing, the battle is over): ${what}; the clock holds ${Math.max(0, over(run, 1)).toFixed(1)} s`); continue; }
    if (i === 0) { notes.push(`${id} #1 ${title(0)} (opening): ${what}; the clock waits ${over(run, 1).toFixed(1)} s at the chapter's start`); continue; }
    const fix = run.length > 1
      ? `Cut ${cutOf(run)} characters from their scripts, or give the chapters ${more} s more`
      : `Cut the script from ${bt.lines[i].script.length} to ${Math.max(0, bt.lines[i].script.length - cutOf(run))} characters, or give the chapter ${more} s more`;
    flag(i, `${what}, so the clock would run at ${(share * 100).toFixed(0)}% of its pace. ${fix}${scripted}`, 'fit', -share);
  }
  if (fitOnly || budget) continue;

  const hurried = chapterSeconds(b, 1 / 30, b.endT, ms.map(m => m?.seconds ?? null)); // with the hurry after each line (ADR-0035)
  ms.forEach((m, i) => {
    const next = ms[i + 1];
    if (!m || !next) return;
    const air = Math.max(0, hurried[i] - m.seconds) + m.tail + next.lead;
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
