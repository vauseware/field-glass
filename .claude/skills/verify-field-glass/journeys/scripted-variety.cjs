// Each play of a scripted take varies a little (ADR-0043): on the real page, with ?sound, Lexington and Concord plays
// chapters 10 to 14 with their lines read. The takes those cues name come back several times, and the sound log shows
// each play at its own rate (1 ± 3 %) and its own gain (± 1.5 dB, the log's `vary`). A held sound (ADR-0040) varies its
// gain only: so the journey serves the battle with `hold` on one cue (chapter 12, "between two fires"), and checks that
// its voices all play at rate 1, are as many as loopPlan works out, and sound until the hold is up and no longer.
// Run: bash fg.sh drive <dir> journeys/scripted-variety.cjs [hold seconds, default 15]
const puppeteer = require('puppeteer-core');
const fs = require('fs'), path = require('path');
const [exe, base, dir, holdArg = '15'] = process.argv.slice(2);
const ID = 'lexington-concord', HOLD = +holdArg, FROM = 9, TO = 13; // chapters 10 to 14, by index
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const repo = path.resolve(__dirname, '../../../..');

(async () => {
  const battle = JSON.parse(fs.readFileSync(path.join(repo, `battles/${ID}/battle.json`), 'utf8'));
  const cue = battle.events[11].cues.find(c => c.at === 'between two fires');
  cue.hold = HOLD; const heldTake = cue.take.split('/')[1];
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.setRequestInterception(true);
  p.on('request', r => (r.url().endsWith(`battles/${ID}/battle.json`) ? r.respond({ status: 200, contentType: 'application/json', body: JSON.stringify(battle) }) : r.continue()));
  await p.goto(`${base}?sound#${ID}`, { waitUntil: 'networkidle0', timeout: 60000 });
  await p.waitForFunction(() => window.fg && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  await p.click('#play'); await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 });
  await p.waitForFunction(() => fg.sound()?.loaded > 0, { timeout: 30000 });
  await p.evaluate(k => { document.querySelector('#top').classList.add('open'); document.querySelectorAll('#chapter-list .ch')[k].querySelector('button').click(); }, FROM);
  await p.waitForFunction(k => fg.state().voice === k && fg.state().speaking, { timeout: 15000, polling: 50 }, FROM);
  // Every frame: how many held voices sound, and how many plays of the held take the log has.
  await p.evaluate(f => { const base = fg.sound().log.length; window.rec = []; window.recOn = true; window.logBase = base;
    const tick = () => { if (!recOn) return; const s = fg.sound(); rec.push({ now: performance.now() / 1000, holding: s.holding, held: s.log.filter(e => e.layer === 'script' && e.take === f).length }); requestAnimationFrame(tick); }; tick(); }, heldTake);
  await p.waitForFunction(k => fg.state().voice === k && fg.state().speaking, { timeout: 180000, polling: 100 }, TO);
  await p.waitForFunction(k => { const s = fg.state(); return s.voice !== k || !s.speaking; }, { timeout: 60000, polling: 100 }, TO);
  await new Promise(r => setTimeout(r, 1500));
  const { rec, log } = await p.evaluate(() => { recOn = false; return { rec, log: fg.sound().log.slice(logBase) }; });
  await p.screenshot({ path: `${dir}/scripted-variety.png` });

  const script = log.filter(e => e.layer === 'script'), once = script.filter(e => e.take !== heldTake), held = script.filter(e => e.take === heldTake);
  for (const e of script) console.log(`INFO ${e.take.padEnd(15)} rate ${e.rate.toFixed(4)}  vary ${(e.vary >= 0 ? '+' : '') + e.vary.toFixed(2)} dB  gain ${e.gain.toFixed(3)}${e.take === heldTake ? '  (held)' : ''}`);
  const byTake = {}; for (const e of once) (byTake[e.take] ??= []).push(e);
  const again = Object.entries(byTake).filter(([, l]) => l.length > 1);
  ok(again.length > 0, `a take plays more than once: ${Object.entries(byTake).map(([t, l]) => `${t} ×${l.length}`).join(', ')}`);
  for (const [t, l] of again) {
    ok(new Set(l.map(e => e.rate)).size === l.length, `${t}: each of its ${l.length} plays has its own rate (${l.map(e => e.rate).join(', ')})`);
    ok(new Set(l.map(e => e.vary)).size === l.length, `${t}: each of its ${l.length} plays has its own gain (${l.map(e => `${e.vary} dB`).join(', ')})`);
  }
  ok(once.length > 0 && once.every(e => Math.abs(e.rate - 1) <= 0.03 && Math.abs(e.vary) <= 1.5), `every scripted play stays inside rate 1 ± 0.03 and ± 1.5 dB (${once.length} plays)`);

  // The held take: as many voices as loopPlan works out for the take's decoded length, all at rate 1 and one gain.
  const want = await p.evaluate(async (src, f, hold) => { const { loopPlan } = await import(`${src}sound.js`); const lib = await (await fetch('sounds/common/manifest.json')).json(), m = lib.find(x => x.file === f);
    const buf = await new OfflineAudioContext(1, 1, 44100).decodeAudioData(await (await fetch(`sounds/common/${f}`)).arrayBuffer()); return loopPlan(buf.duration, m, hold).length; }, base, heldTake, HOLD);
  ok(held.length === want, `the held ${heldTake} plays ${held.length} voices for its ${HOLD} s hold; loopPlan works out ${want}`);
  ok(held.length > 0 && held.every(e => e.rate === 1) && new Set(held.map(e => e.vary)).size === 1, `the held voices all play at rate 1 with one gain (${held[0]?.vary} dB)`);
  const start = rec.find(r => r.held > 0)?.now, at = s => rec.find(r => r.now >= start + s);
  const late = start && at(HOLD - 1.5), after = start && at(HOLD + 1.5);
  ok(late && late.holding > 0, `${HOLD - 1.5} s after it starts, the held sound still sounds (${late?.holding ?? '?'} voices)`);
  ok(after && after.holding === 0, `${HOLD + 1.5} s after it starts, it has faded out (${after?.holding ?? '?'} voices)`);
  ok(errs.length === 0, `no page errors${errs.length ? `: ${errs.join(' | ')}` : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL ${e.stack}`); process.exit(1); });
