// Battle playback: play and pause, Space, the scrubber, the arrow keys, the read-only rate, Follow by key, and the Legend
// dialog from "L legend" on the bar and the l key, and Sources in the drawer.
// Run: bash fg.sh drive <dir> journeys/playback.cjs [battle id, default cowpens]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, id = 'cowpens'] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const shot = n => p.screenshot({ path: `${dir}/playback-${id}-${n}.png` });
  const hud = () => p.evaluate(() => ({ play: document.querySelector('#play').getAttribute('aria-label'), clock: document.querySelector('#clock').textContent,
    scrub: +document.querySelector('#scrub').value, min: +document.querySelector('#scrub').min, cap: document.querySelector('#cap-title').textContent }));

  await p.goto(`${base}#${id}`, { waitUntil: 'networkidle0' });
  ok(await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 }).then(() => true, () => false), `#${id} opens the battle`);
  let s = await hud(); await shot('1-open');
  const cover = await p.$eval('body', b => b.classList.contains('cover'));
  ok(cover && s.play === 'Play' && s.scrub === s.min, `it opens on the cover, paused at the start (${s.clock}, caption "${s.cap}")`);
  await p.mouse.click(720, 600); const op = await p.$eval('#opening', el => !el.hidden && !document.body.classList.contains('cover')); // a click on the cover runs the opening shot
  await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 }); await wait(3000); const a = await hud();
  ok(op && a.play === 'Pause' && a.scrub > s.scrub, `a click on the cover runs the opening shot, then the clock (+${a.scrub - s.scrub} s of battle time)`);
  await p.click('#play'); const b = await hud(); await wait(1500); const c = await hud();
  ok(b.play === 'Play' && c.scrub === b.scrub, `Pause holds the clock at ${c.clock}`);
  await p.focus('#scrub'); await p.keyboard.press('Space'); await wait(1000); const d = await hud(); await p.keyboard.press('Space');
  await shot('space');
  ok(d.play === 'Pause' && (await hud()).play === 'Play' && d.scrub > c.scrub, `Space starts and pauses with scrubber focus (+${d.scrub - c.scrub} s)`);
  await p.focus('#follow');
  const checked = () => p.$eval('#follow', el => el.checked);
  const initial = await checked();
  await p.keyboard.press('k');
  const started = (await hud()).play === 'Pause';
  await p.focus('#keys-label');
  await p.keyboard.press('K');
  ok(started && (await hud()).play === 'Play' && (await checked()) === initial && !(await p.$('dialog[open]')),
    'K plays from Follow and pauses from Keys without changing the switch or opening help');
  await p.$eval('#scrub', el => { el.value = String(+el.min + (+el.max - +el.min) / 2); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await wait(300); const e = await hud(); await shot('2-midway');
  ok(e.scrub > d.scrub && e.cap !== s.cap, `dragging the scrubber halfway seeks and changes the chapter (${e.clock}, "${e.cap}")`);
  await p.click('#play'); await p.click('#play'); const e2 = await hud(); // focus stays on #play, as after a viewer's click
  await p.keyboard.press('ArrowRight'); await wait(300); const f = await hud();
  ok(e2.play === 'Play' && f.scrub > e2.scrub, `ArrowRight steps forward with focus on #play (+${f.scrub - e2.scrub} s)`);
  const fol = await p.evaluate(() => fg.state().follow);
  await p.keyboard.press('f');
  ok((await p.evaluate(() => fg.state().follow)) !== fol, 'F toggles framing');
  ok(await p.evaluate(() => !document.querySelector('.speed :is(select,input,button)') && document.querySelector('.speed output').value.endsWith('×')), 'the sheet shows the rate and sets the pace');
  ok(!(await p.$eval('#top', t => t.classList.contains('open'))), 'Play closed the drawer');
  const shown = await p.evaluate(() => ['#home', '#legend-label'].map(s => { const el = document.querySelector(s), r = el.getBoundingClientRect(); return `${s} ${el.checkVisibility() && r.width >= 44 && r.height >= 44 ? (el.closest('#bar') ? 'on the bar' : 'elsewhere') : 'missing'}`; }));
  ok(shown.join() === '#home on the bar,#legend-label on the bar' && !(await p.$('#legend-btn')), `with the drawer shut during play, ${shown.join(', ')}; no Legend button on the bar`);
  await p.click('#legend-label'); await wait(300);
  ok(await p.$eval('#legend-dlg', d => d.open && document.querySelector('#legend-list').children.length > 0), '"L legend" opens the Legend dialog with entries'); await shot('3-legend');
  await p.keyboard.press('Escape'); await wait(200);
  const lk = await p.evaluate(() => document.querySelector('#legend-dlg').open);
  await p.evaluate(() => document.activeElement?.blur()); await p.keyboard.press('l'); await wait(200);
  const l1 = await p.$eval('#legend-dlg', d => d.open); await p.keyboard.press('L'); await wait(200); const l2 = await p.$eval('#legend-dlg', d => d.open);
  ok(!lk && l1 && !l2, `Esc closes the Legend (open ${lk}); l opens it (${l1}) and L, with Shift, closes it again (open ${l2})`);
  const mod = [];
  for (const m of ['Meta', 'Control', 'Alt']) {
    await p.keyboard.down(m); await p.keyboard.press('l'); await p.keyboard.up(m); await wait(150);
    mod.push(`${m}+l ${await p.$eval('#legend-dlg', d => d.open)}`);
  }
  ok(mod.every(s => s.endsWith('false')), `a browser shortcut leaves the Legend shut: ${mod.join(', ')}`);
  await p.keyboard.press('Escape'); await p.click('#info-btn'); await p.click('#src-btn'); await wait(300);
  ok(await p.$eval('#top.open #src-list', l => l.offsetHeight && l.children.length && !document.querySelector('dialog[open]')),
    'Sources lists references in the sidebar'); await shot('4-sources');
  await p.keyboard.press('Escape');
  ok(await p.$eval('#info-btn', b => b.getAttribute('aria-expanded') === 'false' && b === document.activeElement),
    'Esc closes the sidebar from Sources and returns focus');
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
