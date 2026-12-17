// The caption in the margin and the voice (#292, #293) on Cowpens: each page turns when the voice reaches its first
// sentence's mark; pausing in mid-line keeps the page; when a chapter's line ends its last page stays until the next
// chapter's line brings the next caption; a row click reads its chapter from page 1; with the Narration slider at zero
// the caption still shows; after a scrub it shows the chapter the clock is in.
// Run: bash fg.sh drive <dir> journeys/caption-timing.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const ID = 'cowpens';

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]); // this mini asks for reduced motion
  const st = () => p.evaluate(() => {
    const cap = document.querySelector('#caption'), pips = [...document.querySelectorAll('#cap-pips i')], r = cap.getBoundingClientRect();
    return { ...fg.state(), cap: document.querySelector('#cap-title').textContent, page: pips.findIndex(i => i.classList.contains('on')), pages: pips.length,
      show: cap.classList.contains('show'), opacity: +getComputedStyle(cap).opacity, box: [r.left, r.top, r.width, r.height].map(Math.round) };
  });
  const open = async hash => {
    await p.goto('about:blank');
    await p.goto(`${base}#${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => window.fg && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  };
  const play = async () => { await p.mouse.click(900, 500); await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 }); }; // a bare link opens on the cover: a click on the map runs the opening
  const label = title => p.evaluate(t => { [...document.querySelectorAll('#chapter-list .ch button')].find(b => b.textContent.endsWith(t)).click(); }, title);
  const manifest = await (await fetch(`${base}battles/${ID}/audio/manifest.json`)).json();

  // Chapter 1: record each frame's page against the line's own clock, to the line's end.
  await open(ID); await play();
  await p.waitForFunction(() => fg.state().speaking, { timeout: 30000, polling: 50 });
  await p.evaluate(() => { window.rec = []; const tick = () => { const s = fg.state(), pips = [...document.querySelectorAll('#cap-pips i')];
    rec.push({ at: s.at, voice: s.voice, speaking: s.speaking, page: pips.findIndex(i => i.classList.contains('on')) }); requestAnimationFrame(tick); }; tick(); });
  const a = await st();
  ok(a.voice === 0 && a.speaking && a.page === 0 && a.show && a.opacity === 1, `chapter 1 is read and its caption shows page 1 of ${a.pages}`);
  await wait(5000); await p.click('#play'); await wait(1500); const b = await st();
  ok(!b.playing && !b.speaking && b.voice === 0 && b.show && b.opacity === 1 && b.cap === a.cap, 'pausing in mid-line keeps the caption');
  await p.screenshot({ path: `${dir}/caption-timing-0-paused.png` });
  await p.click('#play');
  await p.waitForFunction(() => rec.some(r => r.voice === 0 && r.speaking) && !fg.state().speaking, { timeout: 90000, polling: 50 }); // the line has ended
  const c = await st();
  const rec = await p.evaluate(() => rec), turns = [];
  for (let i = 1; i < rec.length; i++) if (rec[i].voice === 0 && rec[i].page > rec[i - 1].page) turns.push({ page: rec[i].page, at: +rec[i].at.toFixed(2) });
  const texts = await p.$$eval('#cap-text p', ps => ps.map(q => q.textContent));
  const marks = manifest.chapters[0].marks;
  console.log(`INFO pages: ${JSON.stringify(texts)}`);
  console.log(`INFO marks: ${JSON.stringify(marks)}; turns (page, line time): ${JSON.stringify(turns)}`);
  // Each turn lands on the mark of the sentence that opens the page, within a few frames of the voice's clock.
  const said = await p.evaluate(async src => (await import(src)).sentences([...document.querySelectorAll('#cap-text p')].map(q => q.textContent).join(' ')), `${base}sim.js`);
  const want = texts.slice(1).map(t => marks[said.findIndex(s => t.startsWith(s))]);
  ok(texts.length > 1 && turns.length === texts.length - 1 && turns.every((x, i) => want[i] !== undefined && Math.abs(x.at - want[i]) <= 0.1),
    `each page turns at its first sentence's mark (wanted ${JSON.stringify(want)} s)`);
  ok(c.show && c.opacity === 1 && c.cap === a.cap && c.page === c.pages - 1 && c.box.join() === a.box.join() && JSON.stringify(c.clear) === JSON.stringify(a.clear),
    `when the line ends the caption stays on chapter 1's last page ("${c.cap}", page ${c.page + 1} of ${c.pages}), its box (${c.box}) and the clear rect unmoved`);
  await p.screenshot({ path: `${dir}/caption-timing-1-line-ended.png` });

  // Play on into chapter 2: its line brings its caption.
  await p.waitForFunction(() => fg.state().voice === 1, { timeout: 90000, polling: 100 }); await wait(700); const d = await st();
  ok(d.speaking && d.show && d.opacity === 1 && d.cap === 'First contact' && d.page === 0, `the next chapter's line brings its caption ("${d.cap}", page ${d.page + 1})`);
  await p.screenshot({ path: `${dir}/caption-timing-2-next.png` });

  // A row click reads its chapter from the start, and the caption shows with it.
  await p.click('#info-btn'); await label('Tarleton deploys'); await wait(600); const e = await st();
  ok(e.speaking && e.show && e.opacity === 1 && e.cap === 'Tarleton deploys' && e.page === 0, `a row click reads its chapter and shows its caption ("${e.cap}")`);

  // The Narration slider at zero: nothing is read, and the caption still shows.
  await p.$eval('#vol-narration', el => { el.value = '0'; el.dispatchEvent(new Event('input', { bubbles: true })); });
  await label('The advance'); await wait(3000); const f = await st();
  ok(!f.speaking && f.show && f.opacity === 1 && f.cap === 'The advance', 'with the Narration slider at zero the caption shows');
  await p.$eval('#vol-narration', el => { el.value = '80'; el.dispatchEvent(new Event('input', { bubbles: true })); });

  // A scrub stops the voice; the caption shows for the chapter the clock is in.
  await p.$eval('#scrub', el => { el.value = String(+el.min + (+el.max - +el.min) * 0.5); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await wait(400); const g = await st();
  const here = await p.evaluate(async () => { const sim = await import('./sim.js'), b = sim.normalizeBattle(await (await fetch('battles/cowpens/battle.json')).json()); return sim.eventAt(b, fg.state().t).title; });
  ok(g.voice === null && g.show && g.opacity === 1 && g.cap === here, `after a scrub the caption shows for the chapter the clock is in ("${g.cap}")`);

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL ${e.message}`); process.exit(1); });
