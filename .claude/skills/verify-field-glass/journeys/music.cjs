// Music (ADR-0042, music.js), all of it low. The start screen plays the march of the war on show and swaps it when the war changes,
// and fades it out when a battle opens. On one battle per war: on by default; the cover silent; the battle's
// approach piece comes in with the opening shot and ducks under the narrator's first line; its battle piece takes over,
// all but silent, under the fighting, and the approach waits; m mutes it and brings it back; pause fades it out and stops it; once the fighting is over and the
// story is in its last chapter, the aftermath takes over. Reads the players through fg.music() and fg.startMusic(),
// webdriver only. The pieces' sound itself is for Dave's ears.
// Run: bash fg.sh drive <dir> journeys/music.cjs [ids]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, ...only] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const BATTLES = only.length ? only : ['cowpens', 'queenston-heights', 'antietam', 'cantigny', 'kasserine']; // not Sidi Bou Zid: the briefing takes no battle music (ADR-0045)

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1536, height: 830 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const mus = () => p.evaluate(() => fg.music());
  const open = async (q, hash) => {
    await p.goto('about:blank');
    await p.goto(`${base}${q}${hash}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && window.fg, { timeout: 90000 });
  };
  const scrub = secs => p.evaluate(v => { const s = document.querySelector('#scrub'); s.value = v; s.dispatchEvent(new Event('input')); }, secs);
  const until = (f, arg, ms = 20000) => p.waitForFunction(f, { timeout: ms, polling: 200 }, arg).then(() => true, () => false);

  // The start screen: the war on show has its march; another war swaps it; a battle fades it out.
  await p.goto(`${base}?music#revolution`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await p.waitForFunction(() => window.fg && !document.querySelector('#splash').hidden, { timeout: 60000 });
  await p.keyboard.press('Escape'); await p.mouse.click(5, 5); // close the dedication if it opened, and give the page its first click
  const sm = () => p.evaluate(() => fg.startMusic());
  let st = await until(() => { const m = fg.startMusic(); return m?.war === 'revolution' && m.revolution && !m.revolution.paused && m.revolution.volume > 0.2; }, null, 15000);
  let s0 = await sm();
  ok(st && s0.revolution.src.endsWith('music/revolution-march.m4a'), `start screen: the Revolution's march plays (volume ${s0?.revolution?.volume.toFixed(2)})`);
  await p.click('.tl-war[data-war="ww2"]');
  st = await until(() => { const m = fg.startMusic(); return m.war === 'ww2' && m.ww2 && !m.ww2.paused && m.ww2.volume > 0.2 && m.revolution.paused && m.revolution.volume === 0; }, null, 15000);
  s0 = await sm();
  ok(st && s0.ww2.src.endsWith('music/ww2-march.m4a'), `start screen: the Second World War swaps in its march, and the Revolution's stops at ${s0.revolution.time.toFixed(1)} s`);
  await p.screenshot({ path: `${dir}/music-start-ww2.png` });
  await p.click('#splash .row');
  st = await until(() => { const m = fg.startMusic(); return document.querySelector('#splash').hidden && m.ww2.paused && m.ww2.volume === 0; }, null, 15000);
  ok(st, 'start screen: opening a battle fades the march out');

  // Music is on by default: a battle has its player with no flag in the address.
  await open('', '#cowpens@07:00,play'); await wait(1500);
  ok((await mus()) !== null, 'on by default: a battle has music with no flag');

  for (const id of BATTLES) {
    await open('?music', `#${id}`);
    // The battle's pieces and times, worked out as the page works them out: the first fighting, the aftermath's start, the end.
    const T = await p.evaluate(async id => {
      const sim = await import('/sim.js'), m = await import('/music.js');
      const b = sim.normalizeBattle(await (await fetch(`battles/${id}/battle.json`)).json());
      let fight = Infinity;
      for (const u of b.units) for (const k of u.keys) if (['firing', 'skirmish', 'charge'].includes(k.state)) fight = Math.min(fight, k.t);
      const pc = m.piecesFor(await m.musicLibrary(), id);
      return { fight: fight + 60, after: m.aftermathAt(b), end: b.endT, files: Object.fromEntries(Object.entries(pc).map(([k, v]) => [k, v.file])) };
    }, id);
    const F = T.files;
    let m = await mus();
    ok(m && m.mood === null && !m.approach, `${id}: on the cover, nothing plays and nothing has loaded (${m?.mood})`);

    await p.mouse.click(760, 400); // the cover takes the click and runs the opening
    const came = await until(f => { const m = fg.music(); return m.mood === 'approach' && m.approach && !m.approach.paused && m.approach.volume > 0.005 && m.approach.volume <= 0.121 && m.approach.src.endsWith(`music/${f}`); }, F.approach, 9000);
    m = await mus();
    ok(came, `${id}: the opening shot has the approach, ${F.approach}, low (volume ${m.approach?.volume.toFixed(3)})`);
    await p.screenshot({ path: `${dir}/music-${id}-opening.png` });
    // The first line is read as the opening ends: the approach ducks under it.
    const ducked = await until(() => { const s = fg.state(), m = fg.music(); return !s.opening && s.speaking && m.approach.volume <= 0.031 && !m.approach.paused; }, null, 20000);
    m = await mus();
    ok(ducked, `${id}: under the narrator the approach ducks to ${m.approach?.volume.toFixed(3)}, and plays on`);

    // The fighting: the battle piece takes over, lower, and the approach waits where it stopped.
    await scrub(T.fight);
    const low = await until(f => { const m = fg.music(); return m.mood === 'battle' && m.battle && !m.battle.paused && m.battle.volume > 0 && m.battle.volume <= 0.021 && m.battle.src.endsWith(`music/${f}`) && m.approach.paused && m.approach.volume === 0; }, F.battle, 15000);
    m = await mus();
    ok(low, `${id}: under the fighting ${F.battle} is all but silent (${m.battle?.volume.toFixed(3)}), and the approach waits at ${m.approach?.time.toFixed(1)} s`);
    if (id === BATTLES[0]) { // m mutes the music with the battle sound, and brings it back
      await p.keyboard.press('m');
      const muted = await until(() => { const m = fg.music(); return m.mood === 'battle' && m.battle.volume === 0; }, null, 8000);
      ok(muted, `${id}: m mutes the music (${(await mus()).battle.volume.toFixed(3)})`);
      await p.keyboard.press('m');
      const back = await until(() => fg.music().battle.volume > 0, null, 8000);
      ok(back && (await p.evaluate(() => localStorage.getItem('fieldglass.sound'))) === 'on', `${id}: m again brings it back`);
    }

    // Pause: it fades out and stops where it was.
    await p.click('#play');
    const stopped = await until(() => { const m = fg.music(); return m.mood === null && m.battle.paused && m.battle.volume === 0; }, null, 8000);
    m = await mus();
    ok(stopped, `${id}: paused, the battle piece fades out and stops at ${m.battle?.time.toFixed(1)} s`);

    // The aftermath: once the fighting is over and the story is in its last chapter.
    // Where the fighting runs to the end, the aftermath plays over the last frame, stopped (Play there starts again).
    await scrub(Math.min(T.end, T.after + 1)); if (T.after + 1 < T.end) await p.click('#play');
    const after = await until(f => { const m = fg.music(); return m.mood === 'aftermath' && m.aftermath && !m.aftermath.paused && m.aftermath.volume > 0 && m.aftermath.src.endsWith(`music/${f}`); }, F.aftermath, 15000);
    await wait(2500);
    m = await mus();
    ok(after && m.battle.paused && m.approach.paused, `${id}: the aftermath plays ${F.aftermath} (volume ${m.aftermath?.volume.toFixed(2)}), and the others have stopped`);
    await p.screenshot({ path: `${dir}/music-${id}-aftermath.png` });
  }
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})();
