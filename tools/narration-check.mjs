// Checks for a battle's narration (docs/specs/narration.md), run by tools/check.mjs. Returns a list of problems.
import { readFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';

const ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen',
  'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const ORD = { one: 'first', two: 'second', three: 'third', five: 'fifth', eight: 'eighth', nine: 'ninth', twelve: 'twelfth' };

function under100(n) { return n < 20 ? ONES[n] : TENS[Math.floor(n / 10)] + (n % 10 ? '-' + ONES[n % 10] : ''); }
function under1000(n) {
  const h = Math.floor(n / 100), r = n % 100;
  return [h ? `${ONES[h]} hundred` : '', r ? (h ? 'and ' : '') + under100(r) : ''].filter(Boolean).join(' ');
}
// Every way a number may be said: 1,494 as "one thousand four hundred and ninety-four" or "fourteen hundred and ninety-four".
function sayings(n) {
  if (n < 1000) return [under1000(n)];
  const out = [`${under1000(Math.floor(n / 1000))} thousand${n % 1000 ? (n % 1000 < 100 ? ' and ' : ' ') + under1000(n % 1000) : ''}`];
  if (n < 10000 && Math.floor(n / 100) % 10) out.push(`${under100(Math.floor(n / 100))} hundred${n % 100 ? ' and ' + under100(n % 100) : ''}`);
  return out;
}
const ordinal = s => s.replace(/(\w+)$/, w => ORD[w] ?? (w.endsWith('y') ? w.slice(0, -1) + 'ieth' : w + 'th'));
const bare = s => s.replace(/^one (hundred|thousand)/, '$1'); // "a hundred and fifty" says it too

// A number in `text` is in `script` in digits or in words. Clock times count by their hour and minutes.
function numbersMissing(text, script) {
  const said = script.toLowerCase().replace(/[^a-z0-9\s-]/g, ' ').replace(/\s+/g, ' ');
  const has = words => said.includes(words) || said.includes(bare(words));
  const missing = [];
  for (const m of text.matchAll(/\b(\d{1,2}):(\d{2})\b|\b(\d[\d,]*)(st|nd|rd|th)?\b/g)) {
    if (m[1]) {
      const [h, min] = [+m[1] % 12 || 12, +m[2]];
      const minuteSaid = !min || has(under100(min)) || (min === 30 && said.includes('half')) || ([15, 45].includes(min) && said.includes('quarter'));
      if (!has(under100(h)) && !has(under100((h % 12) + 1)) || !minuteSaid) missing.push(m[0]);
      continue;
    }
    const n = +m[3].replace(/,/g, '');
    if (m[3].length === 4 && n > 1700 && n < 2000 && (said.includes(m[3]) || has(`${under100(Math.floor(n / 100))} ${under100(n % 100)}`))) continue; // a year in digits, or said as one is
    const ok = said.includes(m[3].replace(/,/g, '')) || said.includes(m[3]) || sayings(n).some(w => has(m[4] ? ordinal(w) : w));
    if (!ok) missing.push(m[0]);
  }
  return missing;
}

const SLANG = new Set(['Boche', 'Hun', 'Huns', 'Jerry', 'Jerries', 'Kraut', 'Krauts', 'Yank', 'Yanks', 'Tommy', 'Tommies']); // quoted in a source, never said

const SAID_AS = [[/\bSaint\b/g, 'St'], [/\bLieutenant\b/g, 'Lt'], [/\bSergeant\b/g, 'Sgt'], [/\bCaptain\b/g, 'Capt']]; // a title spelt out for the ear

// A capitalised name in `text`, not opening a sentence, is in `script`, its titles spelt out or not. Names that run together in `text` ("On Bunker
// Hill Putnam tries") count as said when each word of them is.
function namesMissing(text, script) {
  const names = new Set();
  for (const m of text.matchAll(/(?<![.;:!?]\s|^)\b([A-Z][a-z]+(?:['’][a-z]+)*(?:\s[A-Z][a-z]+(?:['’][a-z]+)*)*)/g)) names.add(m[1].replace(/['’]s$/, ''));
  const short = s => SAID_AS.reduce((x, [word, abbr]) => x.replace(word, abbr), s), said = short(script);
  return [...names].filter(n => !SLANG.has(n) && !said.includes(short(n)) && !short(n).split(' ').every(w => said.includes(w)));
}

export function spokenHash(...parts) { // as tools/narrate.py names a chapter's file
  return createHash('sha256').update(parts.join('\n')).digest('hex').slice(0, 16);
}

export function checkNarration(dir, raw, war) {
  const problems = [];
  for (const ev of raw.events ?? []) {
    if (!ev.narration) continue;
    for (const n of numbersMissing(ev.text, ev.narration)) problems.push(`"${ev.title}": the narration does not say ${n}`);
    for (const n of namesMissing(ev.text, ev.narration)) problems.push(`"${ev.title}": the narration does not name ${n}`);
  }
  if (!existsSync(`${dir}/audio/manifest.json`)) return problems; // not narrated yet
  const config = JSON.parse(readFileSync('narration.json', 'utf8'));
  const voice = Object.values(config.voices).find(v => v.wars.includes(war));
  const manifest = JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8'));
  if (!voice) return [...problems, `no voice in narration.json reads the ${war}`];
  if (manifest.chapters.length !== raw.events.length) problems.push(`audio/manifest.json lists ${manifest.chapters.length} chapters, the battle has ${raw.events.length}`);
  raw.events.forEach((ev, i) => {
    const line = manifest.chapters[i];
    const want = `${spokenHash(config.speechModel, voice.voiceId, voice.filter ?? '', config.encoding.version, ev.narration || ev.text)}.m4a`;
    if (!line) return;
    if (line.file !== want) problems.push(`"${ev.title}": its audio is for an older script, voice or encoding (run tools/narrate.py)`);
    else if (!existsSync(`${dir}/audio/${line.file}`)) problems.push(`"${ev.title}": audio/${line.file} is missing`);
  });
  return problems;
}
