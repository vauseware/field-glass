// The drawer and its chapter list, and the Settings panel and its stored switches: a row click, Play and Esc on the
// drawer and Settings; Chapter titles (key c) and Captions kept across reloads and through blocked storage.
// Run: bash fg.sh drive <dir> journeys/chapters.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 }, SMALL = { width: 1280, height: 700, deviceScaleFactor: 1.5 };

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const errs = [];
  const page = async (blocked = false) => {
    const p = await br.newPage(); await p.setViewport(LAPTOP);
    await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} }); // a fresh profile is a first visit; dedication.cjs owns the overlay
    p.on('pageerror', e => errs.push(e.message));
    await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
    if (blocked) await p.evaluateOnNewDocument(() => Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('blocked', 'SecurityError'); } }));
    return p;
  };
  let p = await page();
  const shot = n => p.screenshot({ path: `${dir}/chapters-${n}.png` });
  const frames = n => p.evaluate(n => new Promise(r => { const f = () => (--n ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); }), n);
  const open = async hash => {
    await p.goto('about:blank'); await p.goto(`${base}#${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await frames(3);
  };
  const blur = () => p.evaluate(() => document.activeElement?.blur());
  const row = async i => (await p.$$('#chapter-list .ch > button'))[i].click();
  const state = () => p.evaluate(() => ({ open: document.querySelector('#top').classList.contains('open'), settings: !document.querySelector('#settings').hidden,
    titles: document.querySelector('#titles').checked, captions: document.querySelector('#captions').checked,
    capTitle: !!document.querySelector('#cap-title').getClientRects().length, capText: !!document.querySelector('#cap-text').getClientRects().length, when: !!document.querySelector('#cap-when').getClientRects().length,
    stored: (() => { try { return [localStorage.getItem('fieldglass.titles'), localStorage.getItem('fieldglass.captions')]; } catch { return 'blocked'; } })() }));
  const battle = id => p.evaluate(id => fetch(`battles/${id}/battle.json`).then(r => r.json()), id);
  await p.goto(base, { waitUntil: 'networkidle0' }); await p.evaluate(() => localStorage.clear());

  // 1: a row click seeks to its chapter, turns Follow on and opens the row with the whole story; the drawer stays open
  const anti = await battle('antietam');
  await open('antietam@1862-09-17T07:00'); await blur(); await p.keyboard.press('f'); await frames(2);
  const before = await p.evaluate(() => fg.state());
  await row(8); await wait(1000);
  const r1 = await p.evaluate(() => {
    const on = document.querySelector('#chapter-list .ch.on'), story = on?.querySelector('p'), L = document.querySelector('#chapter-list').getBoundingClientRect(), r = on?.getBoundingClientRect();
    return { t: fg.state().t, follow: fg.state().follow, name: on?.querySelector('button').lastChild.textContent, story: story && getComputedStyle(story).display !== 'none' ? story.textContent : null,
      open: document.querySelector('#top').classList.contains('open'), cap: document.querySelector('#cap-title').textContent, count: document.querySelector('#ch-count').textContent, days: [...document.querySelectorAll('#chapter-list .day')].map(d => d.textContent),
      inList: r && r.top >= L.top - 1 && r.top < L.bottom };
  });
  const ev8 = anti.events.map(e => ({ ...e, t: Date.parse(`${e.t.replace(' ', 'T')}Z`) / 1000 })).sort((a, b) => a.t - b.t)[8];
  await shot('1-row-click');
  ok(!before.follow && r1.t === ev8.t && r1.follow && r1.name === ev8.title && r1.story === ev8.text && r1.open && r1.inList,
    `Antietam, Follow off (${before.follow}), a click on row 9: the clock at ${r1.t} (chapter start ${ev8.t}), Follow ${r1.follow}, the row "${r1.name}" open with its whole story (${r1.story?.length} of ${ev8.text.length} characters), drawer open (${r1.open})`);
  ok(r1.cap === ev8.title, `the caption in the margin names the chapter ("${r1.cap}")`);
  ok(r1.count === 'Chapter 9 of 24' && r1.days.length >= 2 && r1.days.every(d => /^\d+ [A-Z][a-z]{2}$/.test(d)),
    `the heading counts "${r1.count}"; the multi-day list has day headings ${r1.days.join(', ')}`);
  await row(23); await frames(3);
  const last = await p.evaluate(() => { const L = document.querySelector('#chapter-list').getBoundingClientRect(), r = document.querySelector('#chapter-list .ch.on').getBoundingClientRect();
    return { box: [r.top, r.bottom].map(Math.round), list: [L.top, L.bottom].map(Math.round), count: document.querySelector('#ch-count').textContent, scroll: document.documentElement.scrollTop + document.body.scrollTop }; });
  ok(last.box[0] >= last.list[0] - 1 && last.box[0] < last.list[1] && !last.scroll, `a click on the last row: "${last.count}", its row at ${last.box.join('-')} inside the list ${last.list.join('-')}, the page unscrolled (${last.scroll})`);

  // 2: Play closes the drawer and a pause leaves it shut; the info button reopens it; Esc closes Settings, then the drawer
  await p.click('#play'); await frames(2); const a2 = await state();
  await p.click('#play'); await p.click('#info-btn'); await frames(2); const b2 = await state();
  await p.click('#settings-btn'); await frames(2); await p.focus('#captions'); const c2 = await state();
  await p.keyboard.press('Escape'); await frames(2); const d2 = await state();
  await p.keyboard.press('Escape'); await frames(2); const e2 = await state(); await shot('2-closed');
  ok(!a2.open && b2.open && c2.settings && !d2.settings && d2.open && !e2.open,
    `Play closes the drawer (${!a2.open}); the info button opens it (${b2.open}); with Settings open and #captions focused, Esc closes Settings (${!d2.settings}) and leaves the drawer (${d2.open}); Esc again closes the drawer (${!e2.open})`);
  await p.click('#settings-btn'); await frames(2); const f2 = await state();
  await p.mouse.click(700, 300); await frames(2); const g2 = await state();
  ok(f2.settings && !g2.settings, `Settings opens over its button (${f2.settings}) and a click on the map closes it (${!g2.settings})`);

  // 3: c turns Chapter titles off, kept on reload: the caption loses the chapter's name and keeps its number and story
  await open('cowpens@07:14:30'); await p.click('#top-close'); await frames(2); const z3 = await state();
  await blur(); await p.keyboard.press('c'); await frames(2); const a3 = await state(); await shot('3-titles-off');
  await open('cowpens@07:14:30'); await p.click('#top-close'); await frames(2); const b3 = await state(); // a fresh load, which reads the stored choice
  ok(z3.titles && z3.capTitle && !a3.titles && a3.stored[0] === 'off' && !a3.capTitle && a3.capText && a3.when && !b3.titles && !b3.capTitle,
    `c turns Chapter titles off (${!a3.titles}, stored ${a3.stored[0]}): the caption's title goes (${!a3.capTitle}) and its number and story stay (${a3.when}, ${a3.capText}); after a reload still off (${!b3.titles}, title shown ${b3.capTitle})`);
  await blur(); await p.keyboard.press('c'); await frames(2); const c3 = await state();
  ok(c3.titles && c3.stored[0] === 'on' && c3.capTitle, `c turns them back on (${c3.titles}, stored ${c3.stored[0]}, title shown ${c3.capTitle})`);

  // 4: Captions hides the story in the margin, kept on reload; the chapter's number and name stay
  await open('cowpens@07:45'); await p.click('#top-close'); await p.click('#settings-btn'); await p.click('label:has(#captions)'); await frames(2); const a4 = await state(); await shot('4-captions-off');
  await open('cowpens@07:45'); await p.click('#top-close'); await frames(2); const b4 = await state(); // a fresh load, which reads the stored choice
  await p.click('#settings-btn'); await p.click('label:has(#captions)'); await frames(2); const c4 = await state();
  ok(!a4.captions && !a4.capText && a4.capTitle && a4.stored[1] === 'off' && !b4.captions && !b4.capText && c4.captions && c4.capText,
    `Captions off hides the story (shown ${a4.capText}, stored ${a4.stored[1]}) and keeps the chapter's name (${a4.capTitle}); after a reload still hidden (shown ${b4.capText}); on again shows it (${c4.capText})`);
  await p.evaluate(() => localStorage.clear());

  // 5: storage blocked
  const p0 = p; p = await page(true);
  await open('cowpens@07:45'); const a5 = await state();
  await blur(); await p.keyboard.press('c'); await p.click('#settings-btn'); await p.click('label:has(#captions)'); await frames(2); const b5 = await state();
  ok(a5.stored === 'blocked' && a5.titles && a5.captions && !b5.titles && !b5.captions, `storage blocked: opens with Chapter titles and Captions on (${a5.titles}, ${a5.captions}); c and a click turn them off (${!b5.titles}, ${!b5.captions})`);
  await p.close(); p = p0;

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
