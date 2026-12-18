// The map keeps to the narrator (ADR-0038): on the real page, with Follow on and the chapters' own speeds, each cue's
// action starts as its words are spoken, the cue's unit is in the cue's state then, and each scripted sound plays its
// take at its scripted offset from the words. Each chapter is read from its label; the page is sampled every frame while its line plays.
// The cue sheet (each cue's words, time, unit, state and take, and the second of the line its words come at) is read
// from this working tree, not from the page, so the journey can also measure a build from before the cues: run it
// against that build with the tag `before`, and it prints the same table and fails nothing.
// Run: bash fg.sh drive <dir> journeys/sync.cjs [battle id] [chapter numbers, e.g. 4,8] [before]
const puppeteer = require('puppeteer-core');
const fs = require('fs'), path = require('path');
const [exe, base, dir, ...rest] = process.argv.slice(2);
const before = rest.includes('before'), named = rest.filter(a => a !== 'before');
const ID = named.find(a => /^[a-z]/.test(a)) ?? 'lexington-concord', only = named.find(a => /^[\d,]+$/.test(a))?.split(',').map(Number);
const ok = (c, m) => console.log(`${c || before ? (c ? 'PASS' : 'INFO') : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const repo = path.resolve(__dirname, '../../../..'), read = f => JSON.parse(fs.readFileSync(path.join(repo, f), 'utf8'));
const LIMIT = read('narration.json').audit.maxSync, SOUND = 0.25; // real seconds: the words to the action; the scheduled sound to the take
const hhmmss = t => { const d = ((Math.round(t) % 86400) + 86400) % 86400, z = n => String(n).padStart(2, '0'); return `${z(Math.floor(d / 3600))}:${z(Math.floor(d / 60) % 60)}:${z(d % 60)}`; };

(async () => {
  const sheet = read(`battles/${ID}/battle.json`).events, lines = read(`battles/${ID}/audio/manifest.json`).chapters;
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  await p.goto(`${base}?sound#${ID}`, { waitUntil: 'networkidle0', timeout: 60000 }); // ?sound: battle sound is held off without it
  await p.waitForFunction(() => window.fg && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  // The served battle's own units, so a unit's state at a moment is worked out apart from what the page drew.
  await p.evaluate(async (src, id) => { const sim = await import(`${src}sim.js`); window.SIM = sim; window.RAW = sim.normalizeBattle(await (await fetch(`battles/${id}/battle.json`)).json()); }, base, ID);
  await p.click('#play'); await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 });
  const label = k => p.evaluate(k => { document.querySelector('#top').classList.add('open'); document.querySelectorAll('#chapter-list .ch')[k].querySelector('button').click(); }, k); // by its place: one title may end another ("Concord", "On to Concord")

  let worst = 0, timed = 0, sounds = 0;
  for (let i = 0; i < sheet.length; i++) {
    const ev = sheet[i], line = lines[i];
    if (!ev.cues?.length || !line || (only && !only.includes(i + 1))) continue;
    if (i) await label(i); // the first chapter is read as the opening ends: a click on the chapter play is in reads nothing
    await p.waitForFunction(k => fg.state().voice === k && fg.state().speaking, { timeout: 15000, polling: 50 }, i);
    await p.evaluate(() => { const told = () => (fg.sound()?.log ?? []).filter(e => e.layer === 'script').map(e => e.take), base = told().length; // the log keeps the chapters before
      window.rec = []; window.recOn = true; const tick = () => { if (!recOn) return; const s = fg.state();
      rec.push({ now: performance.now() / 1000, at: s.at, t: s.t, voice: s.voice, speaking: s.speaking, script: told().slice(base) }); requestAnimationFrame(tick); }; tick(); });
    await p.waitForFunction(k => { const s = fg.state(); return s.voice !== k || !s.speaking; }, { timeout: 120000, polling: 100 }, i);
    await wait(before ? 30000 : 1500); // a build from before the cues runs on to the action after the line: watch for it
    const rec = await p.evaluate(() => { recOn = false; return rec; });
    console.log(`INFO ${i + 1}. ${ev.title}: ${line.seconds} s line, ${rec.length} frames`);
    let played = [];
    for (let k = 0; k < ev.cues.length; k++) {
      const c = ev.cues[k], s = line.cues?.[k]?.at === c.at ? line.cues[k].s : null;
      if (s == null) { ok(false, `${i + 1}. "${c.at}": no moment in the audio manifest`); continue; }
      const said = rec.find(r => r.voice === i && r.at >= s);
      if (!said) { ok(false, `${i + 1}. "${c.at}": the line never reached ${s} s`); continue; }
      if (c.t) {
        const T = await p.evaluate(v => SIM.parseTime(v), c.t), go = rec.findLast(r => r.t <= T), late = rec.at(-1).t > T ? go.now - said.now : null;
        const state = c.unit ? await p.evaluate((id, t) => SIM.unitAt(RAW.units.find(u => u.id === id), t)?.state ?? 'off the map', c.unit, said.t + 1) : null;
        timed++; if (late != null) worst = Math.max(worst, Math.abs(late));
        ok(late != null && Math.abs(late) <= LIMIT, `${i + 1}. "${c.at}" at ${s.toFixed(1)} s: the clock reads ${hhmmss(said.t)}, the action is at ${hhmmss(T)}: ${late == null ? 'not reached in the watch' : `${Math.abs(late).toFixed(2)} s ${late >= 0 ? 'after' : 'before'} the words`}`);
        if (c.state) ok(state === c.state, `${i + 1}. "${c.at}": ${c.unit} is ${state} as the words are spoken (the cue says ${c.state})`);
      }
      if (c.take && !before) {
        const file = c.take.split('/')[1], n = played.filter(f => f === file).length, hit = rec.find(r => r.script.filter(f => f === file).length > n);
        played.push(file); sounds++;
        const scheduled = Math.max(0, s + (c.shift ?? 0));
        ok(hit && Math.abs(hit.at - scheduled) <= SOUND, `${i + 1}. "${c.at}": ${c.take} ${hit ? `plays at ${hit.at.toFixed(2)} s of the line (scheduled for ${scheduled.toFixed(2)} s)` : 'did not play'}`);
      }
    }
    if (!before) {
      // Only up to the next line: in the watch after this line ends, the next chapter's line may start and sound its own first cue.
      const extra = rec.findLast(r => r.voice === i || r.voice == null).script.length - played.length, any = await p.evaluate(() => (fg.sound()?.log ?? []).filter(e => ['guns', 'naval', 'arms'].includes(e.layer)).length);
      ok(extra === 0 && any === 0, `${i + 1}. no other sound: ${extra} scripted takes beyond the cues, ${any} chance events of guns, ships or small arms`);
    }
    await p.screenshot({ path: `${dir}/sync-${ID}-${i + 1}${before ? '-before' : ''}.png` });
  }
  // With the Narration slider at zero no line is read: a cue that has a time sounds as the clock passes it, at the chapter's own pace.
  const quietAt = before ? -1 : sheet.findIndex((ev, i) => i && (!only || only.includes(i + 1)) && ev.cues?.some(c => c.t && c.take));
  if (quietAt > 0) {
    const ev = sheet[quietAt], c = ev.cues.find(c => c.t && c.take), file = c.take.split('/')[1], T = await p.evaluate(v => SIM.parseTime(v), c.t);
    await p.evaluate(() => { const v = document.querySelector('#vol-narration'); v.value = 0; v.dispatchEvent(new Event('input', { bubbles: true })); });
    await label(quietAt);
    // A battle whose closing chapter has cues has played to its end and stopped; a chapter click does not start it again.
    if (await p.$eval('#play', b => b.getAttribute('aria-label') === 'Play')) await p.click('#play');
    await p.evaluate(() => { const told = () => (fg.sound()?.log ?? []).filter(e => e.layer === 'script').map(e => e.take), base = told().length;
      window.rec = []; window.recOn = true; const tick = () => { if (!recOn) return; const s = fg.state(); rec.push({ t: s.t, voice: s.voice, script: told().slice(base) }); requestAnimationFrame(tick); }; tick(); });
    await p.waitForFunction(T => fg.state().t > T + 30, { timeout: 180000, polling: 100 }, T);
    const rec = await p.evaluate(() => { recOn = false; return rec; }), hit = rec.find(r => r.script.includes(file));
    ok(rec.every(r => r.voice == null), `${quietAt + 1}. Narration at zero: no line is read`);
    ok(hit && hit.t >= T && hit.t - T <= 5, `${quietAt + 1}. Narration at zero: ${c.take} ${hit ? `plays as the clock reads ${hhmmss(hit.t)}` : 'did not play'} (the cue's time is ${hhmmss(T)})`);
    const wordOnly = ev.cues.filter(x => x.take && !x.t).map(x => x.take.split('/')[1]), stray = rec.at(-1).script.filter(f => wordOnly.includes(f) && !ev.cues.some(x => x.t && x.take?.endsWith(f)));
    ok(stray.length === 0, `${quietAt + 1}. Narration at zero: a cue with no time stays silent (${stray.length} played)`);
  }
  console.log(`INFO ${timed} timed cues, the widest gap ${worst.toFixed(2)} s; ${sounds} scripted sounds`);
  ok(errs.length === 0, `no page errors${errs.length ? `: ${errs.join(' | ')}` : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL ${e.stack}`); process.exit(1); });
