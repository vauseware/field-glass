// The caption strip and the voice (#292, #293) on Cowpens: each page turns when the voice reaches its first sentence's
// mark; when a chapter's line ends the strip fades out over 1 s and the clear rect, the chapter title and the camera's
// framing stay put; the next line brings it back; pausing in mid-line keeps it; with the Narration slider at zero it
// stays; under reduced motion it goes at once.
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
      show: cap.classList.contains('show'), done: cap.classList.contains('done'), opacity: +getComputedStyle(cap).opacity, box: [r.left, r.top, r.width, r.height].map(Math.round),
      title: document.querySelector('#chapter-title').style.bottom };
  });
  const open = async hash => {
    await p.goto('about:blank');
    await p.goto(`${base}?theme=revolution#${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => window.fg && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  };
  const play = async () => { await p.click('#play'); await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 }); };
  const label = title => p.evaluate(t => { document.querySelector('#top').classList.add('open'); [...document.querySelectorAll('#chapter-list .ch button')].find(b => b.textContent.endsWith(t)).click(); }, title);
  const setSpeed = s => p.$eval('#speed', (el, s) => { el.value = String(s); el.dispatchEvent(new Event('change', { bubbles: true })); }, s);
  const slow = async () => { await setSpeed(1); if (await p.$eval('#lapse', el => el.checked)) await p.keyboard.press('t'); }; // the chapter outlasts its line
  const manifest = await (await fetch(`${base}battles/${ID}/audio/manifest.json`)).json();

  // Chapter 1: record each frame's page against the line's own clock, and when the line ends, the fade.
  await open(ID); await play(); await slow();
  await p.evaluate(() => { window.rec = []; const tick = () => { const s = fg.state(), pips = [...document.querySelectorAll('#cap-pips i')];
    rec.push({ at: s.at, voice: s.voice, page: pips.findIndex(i => i.classList.contains('on')), done: document.querySelector('#caption').classList.contains('done') }); requestAnimationFrame(tick); }; tick(); });
  const a = await st();
  ok(a.voice === 0 && a.speaking && a.page === 0 && a.show && !a.done, `chapter 1 is read and its strip shows page 1 of ${a.pages}`);
  await wait(5000); await p.click('#play'); await wait(1500); const b = await st();
  ok(!b.playing && b.show && !b.done && b.opacity === 1, 'pausing in mid-line keeps the strip');
  await p.screenshot({ path: `${dir}/caption-timing-0-paused.png` });
  await p.click('#play');
  await p.waitForFunction(() => document.querySelector('#caption').classList.contains('done'), { timeout: 60000, polling: 50 });
  const c0 = await st(); await wait(400); const mid = await st(); await wait(900); const c = await st();
  const rec = await p.evaluate(() => rec), turns = [];
  for (let i = 1; i < rec.length; i++) if (rec[i].voice === 0 && rec[i].page > rec[i - 1].page) turns.push({ page: rec[i].page, at: +rec[i].at.toFixed(2) });
  const texts = await p.$$eval('#cap-text p', ps => ps.map(q => q.textContent));
  const marks = manifest.chapters[0].marks;
  console.log(`INFO pages: ${JSON.stringify(texts)}`);
  console.log(`INFO marks: ${JSON.stringify(marks)}; turns (page, line time): ${JSON.stringify(turns)}`);
  // Each turn lands on the mark of the sentence that opens the page, within a few frames of the voice's clock.
  const said = await p.evaluate(async src => (await import(src)).sentences([...document.querySelectorAll('#cap-text p')].map(q => q.textContent).join(' ')), `${base}sim.js`);
  const want = texts.slice(1).map(t => marks[said.findIndex(s => t.startsWith(s))]);
  ok(turns.length === texts.length - 1 && turns.every((x, i) => want[i] !== undefined && Math.abs(x.at - want[i]) <= 0.1),
    `each page turns at its first sentence's mark (wanted ${JSON.stringify(want)} s)`);
  ok(mid.opacity > 0.1 && mid.opacity < 0.9, `the fade takes time: opacity ${mid.opacity.toFixed(2)} 0.4 s in`);
  ok(c0.done && c0.show && c.opacity === 0 && c.box.join() === a.box.join(), `when the line ends the strip fades out (opacity ${c.opacity} 1.3 s on) and keeps its box (${c.box})`);
  ok(JSON.stringify(c.clear) === JSON.stringify(c0.clear) && JSON.stringify(c0.clear) === JSON.stringify(b.clear), `the clear rect does not move (${JSON.stringify(c.clear)})`);
  ok(c.title === b.title, `the chapter title keeps its place (bottom ${c.title})`);
  ok(c.voice === 0 && c.cap === a.cap && c.page === c.pages - 1, `the strip that faded is chapter 1's last page ("${c.cap}")`);
  await p.screenshot({ path: `${dir}/caption-timing-1-faded.png` });
  const inert = await p.$eval('#caption', el => el.inert);
  ok(inert, 'a faded strip takes no clicks or focus');

  // Play on into chapter 2: its line brings the strip back.
  await setSpeed(120); // the fastest speed a short battle offers
  await p.waitForFunction(() => fg.state().voice === 1, { timeout: 60000, polling: 100 }); await wait(700); const d = await st();
  ok(d.speaking && !d.done && d.opacity === 1 && d.cap === 'First contact', `the next chapter's line brings the strip back ("${d.cap}", opacity ${d.opacity})`);
  await p.screenshot({ path: `${dir}/caption-timing-2-back.png` });

  // A label click reads its chapter from the start, and the strip shows with it.
  await slow(); await label('Tarleton deploys'); await wait(600); const e = await st();
  ok(e.speaking && !e.done && e.opacity === 1 && e.cap === 'Tarleton deploys', `a label click reads its chapter and shows its strip ("${e.cap}")`);

  // The Narration slider at zero: nothing is read, so nothing fades.
  await p.$eval('#vol-narration', el => { el.value = '0'; el.dispatchEvent(new Event('input', { bubbles: true })); });
  await label('The advance'); await wait(3000); const f = await st();
  ok(!f.speaking && !f.done && f.opacity === 1 && f.cap === 'The advance', 'with the Narration slider at zero the strip stays');
  await p.$eval('#vol-narration', el => { el.value = '80'; el.dispatchEvent(new Event('input', { bubbles: true })); });

  // A scrub stops the voice; the strip shows for the chapter the clock is in.
  await p.$eval('#scrub', el => { el.value = String(+el.min + (+el.max - +el.min) * 0.5); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await wait(400); const g = await st();
  ok(g.voice === null && g.show && !g.done && g.opacity === 1, `after a scrub the strip shows for the chapter the clock is in ("${g.cap}")`);

  // Reduced motion: the strip goes at once.
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await open(ID); await play(); await slow(); await label('First contact');
  await p.waitForFunction(() => document.querySelector('#caption').classList.contains('done'), { timeout: 60000, polling: 50 });
  const h = await st();
  ok(h.opacity === 0, `under reduced motion the strip goes at once (opacity ${h.opacity} as the line ends)`);

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL ${e.message}`); process.exit(1); });
