// Start screen: the war timeline, opening a battle, All battles back to its war, Back to the battle.
// Run: bash fg.sh drive <dir> journeys/start-screen.cjs   (args from fg.sh: <chrome> <base url> <dir>)
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} }); // a fresh profile is a first visit; dedication.cjs owns the overlay
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const shot = n => p.screenshot({ path: `${dir}/start-screen-${n}.png` });
  const state = () => p.evaluate(() => {
    const el = document.querySelector('#splash');
    return { hash: location.hash, war: el.className, hidden: el.hidden, tag: el.querySelector('.tag')?.textContent, rows: [...el.querySelectorAll('.row')].map(b => b.dataset.id),
      empty: !!el.querySelector('.empty'), pressed: [...el.querySelectorAll('.tl-war[aria-pressed="true"]')].map(b => b.dataset.war).join(), hist: history.length,
      body: document.body.className, title: document.querySelector('#title').textContent };
  });
  const battleUp = id => p.waitForFunction(i => document.querySelector('#splash').hidden && location.hash.startsWith('#' + i) && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 }, id).then(() => true, () => false);
  const n = (await (await fetch(`${base}battles/index.json`)).json()).filter(b => b.war === 'American Revolutionary War').length;

  await p.goto(base, { waitUntil: 'networkidle0' });
  let s = await state(); const h0 = s.hist; await shot('1-bare');
  ok(!s.hidden && s.war === 'war-revolution' && s.pressed === 'revolution' && s.rows.length === n, `bare URL opens the Revolution with its ${n} battles (${s.war}, ${s.rows.length} rows)`);
  await p.click('.tl-war[data-war="ww2"]'); s = await state(); await shot('2-ww2');
  ok(s.hash === '#ww2' && s.war === 'war-ww2' && s.pressed === 'ww2' && /Second World War/.test(s.tag) && s.rows.includes('sidi-bou-zid'), `timeline click switches to the Second World War card and hash (${s.hash}, rows ${s.rows})`);
  await p.click('.tl-war[data-war="civil-war"]'); s = await state(); await shot('3-civil-war');
  ok(s.hash === '#civil-war' && s.war === 'war-civil-war' && (s.empty ? !s.rows.length : s.rows.length > 0), `Civil War shows its list or the in-preparation card (${s.hash}, ${s.rows.length} rows)`);
  ok(s.hist === h0, `war clicks add no history entries (history.length ${h0} -> ${s.hist})`);
  await p.click('.tl-war[data-war="ww2"]'); await p.click('.row[data-id="sidi-bou-zid"]');
  ok(await battleUp('sidi-bou-zid'), 'clicking a battle row opens the battle');
  s = await state(); await shot('4-battle');
  ok(/theme-situation/.test(s.body) && /Sidi Bou Zid/i.test(s.title), `the battle opens on its sheet (${s.body}; ${s.title})`);
  ok(await p.$eval('#play', b => b.getAttribute('aria-label')) === 'Pause', 'a battle opened from the list plays, so the page did not reload');
  await p.goBack(); await p.waitForFunction(() => !document.querySelector('#splash').hidden, { timeout: 30000 }).catch(() => {}); await p.waitForNetworkIdle();
  s = await state(); ok(s.hash === '#ww2' && !s.hidden && s.war === 'war-ww2', `Back from a battle opened on the list returns to its war (${s.hash})`);

  await p.goto('about:blank'); await p.goto(`${base}#sidi-bou-zid@1943-02-14T04:00`, { waitUntil: 'networkidle0' }); // a bare link would open on the cover, with the bar hidden
  ok(await battleUp('sidi-bou-zid'), '#sidi-bou-zid@1943-02-14T04:00 opens the battle directly');
  await Promise.all([new Promise(r => p.once('load', r)), p.$eval('#home', b => b.click())]); await p.waitForNetworkIdle();
  s = await state(); await shot('5-all-battles');
  ok(s.hash === '#ww2' && !s.hidden && s.war === 'war-ww2', `All battles from #sidi-bou-zid lands on #ww2 with the WW2 card (${s.hash}, ${s.war})`);
  await p.goBack();
  ok(await battleUp('sidi-bou-zid'), 'Back from the war list returns to the battle');
  await p.setViewport({ width:1280, height:700 });
  const plate = () => p.$eval('.plate-name', el => el.textContent);
  const pixels = () => p.$eval('#plan', cv => cv.toDataURL());
  const moved = time => p.waitForFunction(t => document.querySelector('.plate-name').textContent !== t, { timeout:8000 }, time);
  const still = async () => {
    const before = await pixels();
    await new Promise(r => setTimeout(r, 600));
    return before === await pixels();
  };
  await p.emulateMediaFeatures([{ name:'prefers-reduced-motion', value:'no-preference' }]);
  await p.goto(base + '?plan=saratoga#revolution');
  await p.waitForSelector('#preview-toggle', { visible:true });
  const first = await plate(), map = await pixels();
  ok(await p.$$eval('.label > *', nodes => nodes.every(n => n.scrollWidth <= n.clientWidth + 1 &&
    n.getBoundingClientRect().bottom <= nodes[0].getBoundingClientRect().bottom + 5)), 'masthead links fit on one line without clipped text');
  await shot('preview');
  await moved(first);
  ok(first.includes('Saratoga') && map !== await pixels(), 'the map moves with the clock from ' + first + ' to ' + await plate());
  await p.click('#preview-toggle');
  ok(await still(), 'pause holds the preview at ' + await plate());
  await shot('paused');
  const stopped = await plate();
  await p.click('#preview-toggle');
  await moved(stopped);
  ok(true, 'play resumes from ' + stopped + ' to ' + await plate());
  await p.emulateMediaFeatures([{ name:'prefers-reduced-motion', value:'reduce' }]);
  await p.click('.tl-war[data-war="ww2"]');
  await p.waitForSelector('#preview-toggle[aria-label="Play preview"]', { visible:true });
  ok(await still(), 'reduced motion holds the new war still at ' + await plate());
  await shot('still');
  ok(await p.$eval('.subtitle', el => el.innerText === 'An interactive atlas of military history.'), 'the subtitle stays above the war list');
  await Promise.all([p.waitForNavigation(), p.click('#about-link')]);
  ok(await p.$eval('h1', h => h.textContent === 'Field Glass') && p.url().endsWith('about/?war=ww2'), 'About keeps the selected war');
  ok(await p.evaluate(() => document.querySelector('article h2').textContent === 'Foreword' &&
    document.querySelector('footer time').textContent === 'Christmas 2026' &&
    document.documentElement.scrollWidth <= innerWidth), 'About shows the signed Christmas foreword without horizontal overflow');
  await p.evaluate(() => Promise.all([...document.images].map(img => img.decode())));
  for (const width of [1024, 1280]) {
    await p.setViewport({ width, height:700 });
    ok(await p.evaluate(() => document.querySelector('#atlas').textContent === 'About the Atlas' &&
      document.querySelectorAll('.maps img').length === 5 && document.querySelectorAll('.units img').length === 5 &&
      document.querySelector('section > figure img').naturalWidth > 0 && document.documentElement.scrollWidth <= innerWidth &&
      document.querySelector('#sources').href === document.querySelector('#credits').href),
      'About shows all eleven illustrations and keeps the war in both Credits links at ' + width);
  }
  await p.screenshot({ path: dir + '/start-screen-about.png', fullPage:true });
  await (await p.$('section[aria-labelledby=atlas]')).screenshot({ path: dir + '/atlas.png' });
  await Promise.all([p.waitForNavigation(), p.click('#back')]);
  await p.waitForSelector('#preview-toggle', { visible:true });
  ok((await state()).pressed === 'ww2' && await still(), 'All battles returns to the Second World War with reduced motion');
  await shot('return');
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
