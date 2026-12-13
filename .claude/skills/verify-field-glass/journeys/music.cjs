// Music (ADR-0042, music.js) on one battle per war: held off without ?music; the cover silent; the war's march comes in
// with the opening shot and ducks under the narrator's first line; it drops under the fighting; pause fades it out and
// stops it; once the fighting is over and the story is in its last chapter, the aftermath takes over and the march
// stops. Reads the player through fg.music(), webdriver only. The pieces' sound itself is for Dave's ears.
// Run: bash fg.sh drive <dir> journeys/music.cjs [ids]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, ...only] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const BATTLES = only.length ? only : ['cowpens', 'queenston-heights', 'antietam', 'cantigny', 'sidi-bou-zid'];
const FILE = { 'American Revolutionary War': 'revolution', 'War of 1812': 'war-of-1812', 'Civil War': 'civil-war', 'World War I': 'ww1', 'World War II': 'ww2' };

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

  // Without ?music the music is held off, as the battle sound is without ?sound.
  await open('', '#cowpens@07:00,play'); await wait(1500);
  ok((await mus()) === null, 'held off: no music without ?music');

  const list = await p.evaluate(async () => (await fetch('battles/index.json')).json());
  for (const id of BATTLES) {
    const war = list.find(e => e.id === id).war, name = FILE[war];
    await open('?music', `#${id}`);
    // The battle's times, worked out as the page works them out: the first fighting, the aftermath's start, the end.
    const T = await p.evaluate(async id => {
      const sim = await import('/sim.js'), m = await import('/music.js');
      const b = sim.normalizeBattle(await (await fetch(`battles/${id}/battle.json`)).json());
      let fight = Infinity;
      for (const u of b.units) for (const k of u.keys) if (['firing', 'skirmish', 'charge'].includes(k.state)) fight = Math.min(fight, k.t);
      return { fight: fight + 60, after: m.aftermathAt(b), end: b.endT };
    }, id);
    let m = await mus();
    ok(m && m.mood === null && !m.march, `${id}: on the cover, nothing plays and nothing has loaded (${m?.mood})`);

    await p.mouse.click(760, 400); // the cover takes the click and runs the opening
    const marched = await until(n => { const m = fg.music(); return m.mood === 'march' && m.march && !m.march.paused && m.march.volume > 0.25 && m.march.src.endsWith(`music/${n}-march.m4a`); }, name, 9000);
    m = await mus();
    ok(marched, `${id}: the opening shot marches in on ${name}-march.m4a (volume ${m.march?.volume.toFixed(2)})`);
    await p.screenshot({ path: `${dir}/music-${id}-opening.png` });
    // The first line is read as the opening ends: the march ducks under it.
    const ducked = await until(() => { const s = fg.state(), m = fg.music(); return !s.opening && s.speaking && m.march.volume < 0.12 && !m.march.paused; }, null, 20000);
    m = await mus();
    ok(ducked, `${id}: under the narrator the march ducks to ${m.march?.volume.toFixed(3)}, and plays on`);

    // The fighting: the march drops well under the battle.
    await scrub(T.fight);
    const low = await until(() => { const m = fg.music(); return m.mood === 'battle' && m.march.volume <= 0.081 && m.march.volume > 0 && !m.march.paused; }, null, 15000);
    m = await mus();
    ok(low, `${id}: under the fighting the march drops to ${m.march?.volume.toFixed(3)} (mood ${m.mood})`);

    // Pause: it fades out and stops where it was.
    await p.click('#play');
    const stopped = await until(() => { const m = fg.music(); return m.mood === null && m.march.paused && m.march.volume === 0; }, null, 8000);
    m = await mus();
    ok(stopped, `${id}: paused, the march fades out and stops at ${m.march?.time.toFixed(1)} s`);

    // The aftermath: once the fighting is over and the story is in its last chapter.
    // Where the fighting runs to the end, the aftermath plays over the last frame, stopped (Play there starts again).
    await scrub(Math.min(T.end, T.after + 1)); if (T.after + 1 < T.end) await p.click('#play');
    const after = await until(n => { const m = fg.music(); return m.mood === 'aftermath' && m.aftermath && !m.aftermath.paused && m.aftermath.volume > 0 && m.aftermath.src.endsWith(`music/${n}-aftermath.m4a`); }, name, 15000);
    await wait(2500);
    m = await mus();
    ok(after && m.march.paused, `${id}: the aftermath plays ${name}-aftermath.m4a (volume ${m.aftermath?.volume.toFixed(2)}) and the march has stopped`);
    await p.screenshot({ path: `${dir}/music-${id}-aftermath.png` });
  }
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})();
