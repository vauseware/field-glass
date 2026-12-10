// The time each cue's words are spoken in its chapter's line, so the clock and the scripted sounds follow the voice
// (ADR-0038).
//
//   npm run cues:narration [-- battle ids]      every battle with cues and an audio manifest when none are named
//   npm run cues:narration -- --words <id> [n]  print the time of every word of a battle's lines (chapter n, from 1)
//
// For each line it gets a time for every spoken word by forced alignment: whisper.cpp reads the encoded .m4a and gives
// the words it hears with their times, and those words are lined up in order with the script's words. A cue's moment is
// the start of the first word of its `at`. The tool writes each moment into battles/<id>/audio/manifest.json as that
// line's `cues`, [{ at, s }] in the chapter's own order. No network and no credits: it reads only the encoded files.
//
// It needs ffmpeg and whisper-cli (whisper.cpp) on the path, and a model: WHISPER_MODEL, else
// ~/models/whisper/ggml-small.en.bin. The heard words are cached by file in .cache/narration-words/; a file's name is
// a hash of what made it, so a new take is heard afresh.
//
// The check on the aligner: the start of each sentence by its words against the line's `marks`, which
// tools/narration-marks.mjs finds from the pauses alone. The tool prints the widest gap between the two.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { sentences, cuePlace } from '../sim.js';

const CACHE = '.cache/narration-words';
const MODEL = process.env.WHISPER_MODEL || join(homedir(), 'models/whisper/ggml-small.en.bin');

// The words whisper hears in a file: [{ w, s, e }], seconds from the start of the file.
export function heard(file) {
  const key = `${CACHE}/${file.replace(/[^\w.-]/g, '_')}.json`;
  if (existsSync(key)) return JSON.parse(readFileSync(key, 'utf8'));
  if (!existsSync(MODEL)) throw new Error(`no whisper model at ${MODEL}: set WHISPER_MODEL`);
  const wav = join(tmpdir(), `fg-words-${process.pid}.wav`), out = join(tmpdir(), `fg-words-${process.pid}`);
  const ff = spawnSync('ffmpeg', ['-v', 'error', '-y', '-i', file, '-ar', '16000', '-ac', '1', wav], { encoding: 'utf8' });
  if (ff.status) throw new Error(`ffmpeg could not read ${file}: ${ff.stderr.trim()}`);
  const run = spawnSync('whisper-cli', ['-m', MODEL, '-f', wav, '-ml', '1', '-sow', '-oj', '-of', out, '-np'], { encoding: 'utf8' });
  if (run.error || run.status) throw new Error(`whisper-cli failed on ${file}: ${run.error?.message ?? run.stderr.trim().split('\n').at(-1)}`);
  const words = JSON.parse(readFileSync(`${out}.json`, 'utf8')).transcription
    .map(x => ({ w: x.text.trim(), s: x.offsets.from / 1000, e: x.offsets.to / 1000 })).filter(x => /[\p{L}\p{N}]/u.test(x.w));
  mkdirSync(CACHE, { recursive: true });
  writeFileSync(key, JSON.stringify(words));
  return words;
}

const plain = w => w.toLowerCase().normalize('NFD').replace(/[^a-z0-9]/g, '');
// How unlike two words are, 0 to 1: the edit distance over the longer length.
function unlike(a, b) {
  if (a === b) return 0;
  if (!a || !b) return 1;
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...new Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] !== b[j - 1]));
  return d[a.length][b.length] / Math.max(a.length, b.length);
}

// The script's words with the time each starts: [{ w, at, s }], `at` the word's place in the script as the caption
// strip joins it (sentences joined by one space). The script's words and the heard words are lined up in order; a word
// whisper spells another way pairs with its nearest match, and one it did not hear takes its share of the time between
// the words either side. `guessed` counts those.
export function wordTimes(script, words, seconds) {
  const said = [...sentences(script).join(' ').matchAll(/\S+/g)].map(m => ({ w: m[0], at: m.index, p: plain(m[0]) })).filter(x => x.p);
  const n = said.length, m = words.length, GAP = 0.7, hp = words.map(x => plain(x.w));
  const f = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(Infinity)), how = f.map(r => r.map(() => ''));
  f[0][0] = 0;
  for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) {
    if (i && j) { const c = f[i - 1][j - 1] + unlike(said[i - 1].p, hp[j - 1]); if (c < f[i][j]) [f[i][j], how[i][j]] = [c, 'pair']; }
    if (i && f[i - 1][j] + GAP < f[i][j]) [f[i][j], how[i][j]] = [f[i - 1][j] + GAP, 'said'];
    if (j && f[i][j - 1] + GAP < f[i][j]) [f[i][j], how[i][j]] = [f[i][j - 1] + GAP, 'heard'];
  }
  for (let i = n, j = m; i || j;) {
    const mv = how[i][j];
    if (mv === 'pair') said[i - 1].s = words[j - 1].s;
    if (mv !== 'heard') i--;
    if (mv !== 'said') j--;
  }
  let guessed = 0;
  for (let i = 0; i < n; i++) {
    if (said[i].s != null) continue;
    guessed++;
    let a = i - 1, b = i + 1;
    while (b < n && said[b].s == null) b++;
    const from = a >= 0 ? said[a].s : 0, to = b < n ? said[b].s : seconds, o0 = a >= 0 ? said[a].at : 0, o1 = b < n ? said[b].at : script.length;
    said[i].s = from + ((said[i].at - o0) / Math.max(1, o1 - o0)) * (to - from);
  }
  return { words: said.map(({ w, at, s }) => ({ w, at, s: Math.round(s * 100) / 100 })), guessed };
}

// One battle: writes each line's cue moments into the manifest. Returns { cues, lines, guessed, drift } where drift is
// the widest gap, in seconds, between a sentence's start by its words and by its pauses (`marks`).
export function cueBattle(id, write = true) {
  const dir = `battles/${id}`, manifest = JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8'));
  const events = JSON.parse(readFileSync(`${dir}/battle.json`, 'utf8')).events;
  let cues = 0, lines = 0, guessed = 0, drift = 0;
  manifest.chapters = manifest.chapters.map((line, i) => {
    if (!line) return line;
    const { cues: _, ...rest } = line, ev = events[i], script = ev.narration || ev.text;
    if (!ev.cues?.length) return rest;
    const { words, guessed: g } = wordTimes(script, heard(`${dir}/audio/${line.file}`), line.seconds);
    lines++; guessed += g;
    let o = 0;
    sentences(script).forEach((s, k) => { // the same sentence starts the marks give, by another method
      const w = words.find(x => x.at >= o);
      if (k && w && line.marks?.[k] != null) drift = Math.max(drift, Math.abs(w.s - line.marks[k]));
      o += s.length + 1;
    });
    const out = ev.cues.map(c => {
      const at = cuePlace(script, c.at);
      if (at < 0) throw new Error(`${id} ${i + 1}. ${ev.title}: the cue "${c.at}" is not in the line once, as whole words`);
      cues++;
      return { at: c.at, s: words.findLast(x => x.at <= at).s }; // the word that holds the place: a quote mark may open it
    });
    return { ...rest, cues: out };
  });
  if (write) writeFileSync(`${dir}/audio/manifest.json`, JSON.stringify(manifest, null, 1) + '\n');
  return { cues, lines, guessed, drift };
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2), named = args.filter(a => !a.startsWith('--'));
  if (args.includes('--words')) {
    const [id, n] = named, dir = `battles/${id}`, manifest = JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8'));
    const events = JSON.parse(readFileSync(`${dir}/battle.json`, 'utf8')).events;
    manifest.chapters.forEach((line, i) => {
      if (!line || (n && +n !== i + 1)) return;
      const { words, guessed } = wordTimes(events[i].narration || events[i].text, heard(`${dir}/audio/${line.file}`), line.seconds);
      console.log(`\n${i + 1}. ${events[i].title} (${line.seconds} s${guessed ? `, ${guessed} word(s) placed by their share` : ''})`);
      console.log(words.map(x => `${x.s.toFixed(1)} ${x.w}`).join('  '));
    });
  } else {
    const ids = named.length ? named : JSON.parse(readFileSync('battles/index.json', 'utf8')).map(b => b.id).filter(id => existsSync(`battles/${id}/audio/manifest.json`));
    let cues = 0, battles = 0;
    for (const id of ids) {
      if (!JSON.parse(readFileSync(`battles/${id}/battle.json`, 'utf8')).events.some(e => e.cues?.length)) continue;
      const r = cueBattle(id);
      cues += r.cues; battles++;
      console.log(`${id}: ${r.cues} cues in ${r.lines} lines; ${r.guessed} word(s) placed by their share; sentence starts within ${r.drift.toFixed(2)} s of the marks`);
    }
    console.log(`${cues} cues timed in ${battles} battle(s).`);
  }
}
