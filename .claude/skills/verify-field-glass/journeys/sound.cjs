// Battle sound (docs/adr/0021-battle-sound.md): silent until Play, the field bed and the fight once playing, nothing new while
// paused, varied takes placed in stereo and muffled with distance, the speaker button and `m`, a mute that survives a reload,
// a C-47 over Arnhem's drop zones, and the CC BY credits in Sources. Reads what played through fg.sound(), webdriver only.
// Run: bash fg.sh drive <dir> journeys/sound.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const p = await br.newPage(); await p.setViewport({ width: 1280, height: 700 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const snd = () => p.evaluate(() => fg.sound());
  const open = async hash => {
    await p.goto(`${base}${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && window.fg, { timeout: 60000 });
  };

  await open('#cowpens@07:30');
  let s = await snd();
  ok(s && s.state === 'none' && !s.log.length, `before Play there is no audio context (${s?.state})`);
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().loaded > 0 && fg.sound().bed > 0, { timeout: 30000 }).catch(() => {});
  await wait(20000);
  s = await snd();
  const cues = [...new Set(s.log.map(e => e.cue))];
  ok(s.state === 'running' && s.bed >= 1, `Play starts the context and the field bed (${s.state}, ${s.loaded} takes, ${s.bed} bed layers)`);
  ok(cues.includes('volley') && cues.length >= 2, `Cowpens's main line is heard: ${cues.join(', ')} (${s.log.length} plays)`);
  const shots = s.log.filter(e => !e.loop);
  // Follow keeps the fight near the centre, so placement is checked by its range here; tools/check.mjs checks that a
  // source left of centre pans left and a far one is muffled more.
  ok(shots.length && shots.every(e => Math.abs(e.pan) <= 0.8), `every source is panned, within the stereo field (pans ${[...new Set(shots.map(e => e.pan.toFixed(2)))].join(' ')})`);
  ok(shots.every(e => e.cutoff >= 1399 && e.cutoff <= 5001), `every source is muffled for the observer's distance (cutoffs ${[...new Set(shots.map(e => Math.round(e.cutoff)))].join(', ')} Hz)`);
  ok(new Set(shots.map(e => e.rate.toFixed(3))).size === shots.length, 'no two plays share a rate: each is varied');
  const runs = {}; let twice = 0;
  for (const e of shots) { const k = `${e.cue}|${e.kit}`; if (runs[k] === e.take) twice++; runs[k] = e.take; }
  ok(!twice, `no cue plays the same take twice running (${twice} repeats)`);
  const gaps = Object.values(Object.groupBy(shots, e => e.cue)).flatMap(g => g.slice(1).map((e, i) => e.at - g[i].at));
  ok(gaps.every(g => g >= 1.49), `each cue waits at least 1.5 s before it plays again (shortest ${Math.min(...gaps).toFixed(2)} s)`);

  await p.click('#play'); await wait(500); const n0 = (await snd()).log.length; await wait(3000); const n1 = (await snd()).log.length;
  ok(n1 === n0, `paused, nothing new plays (${n1 - n0} plays in 3 s)`);
  await p.click('#play');
  const before = (await snd()).master;
  await p.evaluate(() => document.activeElement?.blur()); await p.keyboard.press('m'); await wait(600);
  const muted = await snd(), pressed = await p.$eval('#sound-btn', b => b.getAttribute('aria-pressed'));
  ok(before > 0.1 && muted.master < 0.01 && pressed === 'true', `m mutes: master ${before.toFixed(2)} to ${muted.master.toFixed(3)}, speaker pressed`);
  await p.$eval('#vol-sound', el => { el.value = '30'; el.dispatchEvent(new Event('input', { bubbles: true })); }); await wait(600);
  const louder = await snd();
  ok(Math.abs(louder.master - 0.09) < 0.02 && await p.$eval('#sound-btn', b => b.getAttribute('aria-pressed')) === 'false', `raising the Sound slider unmutes at its level (master ${louder.master.toFixed(3)} at 30%)`);
  await p.click('#sound-btn'); await wait(300);
  await p.click('#info-btn'); await p.click('#src-btn'); await wait(300);
  const credits = await p.$$eval('#src-sound-list li', l => l.map(x => x.textContent));
  ok(credits.length > 0 && credits.every(c => /CC BY/.test(c)), `Sources credits ${credits.length} CC BY sounds, e.g. "${credits[0]}"`);
  await p.$eval('#src-sounds', el => el.scrollIntoView({ block: 'end' })); await wait(200);
  await p.screenshot({ path: `${dir}/sound-sources.png` });
  await p.keyboard.press('Escape');

  await open('#cowpens@07:21');
  ok(await p.$eval('#sound-btn', b => b.getAttribute('aria-pressed')) === 'true', 'the mute survives a reload');
  await p.click('#sound-btn');
  const bar = await p.evaluate(() => { const b = document.querySelector('#bar').getBoundingClientRect(), s = document.querySelector('#sound-btn').getBoundingClientRect(); return { h: b.height, inside: s.top >= b.top && s.bottom <= b.bottom && s.width >= 44 }; });
  ok(bar.inside && bar.h < 80, `at 1280x700 the speaker sits in the bar, which does not wrap (bar ${bar.h} px tall)`);
  await p.screenshot({ path: `${dir}/sound-bar.png` });

  await open('#arnhem@1944-09-17T12:36');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.cue === 'transport'), { timeout: 60000 }).catch(() => {});
  const a = await snd();
  ok(a.log.some(e => e.cue === 'transport' && e.loop), `the C-47s are heard over Arnhem's drop zones (${a.log.filter(e => e.cue === 'transport').map(e => e.take).join(', ')})`);
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
