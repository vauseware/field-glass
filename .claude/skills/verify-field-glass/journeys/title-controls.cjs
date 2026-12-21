// Title screen mute, the first-visit dedication, Credits and the way back.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);

(async () => {
  const br = await puppeteer.launch({ executablePath:exe, headless:'shell', args:['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage();
  await p.setViewport({ width:1440, height:900 });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  const shot = name => p.screenshot({ path:`${dir}/title-${name}.png` });
  const muted = () => p.evaluate(() => {
    const m = fg.startMusic();
    return localStorage.getItem('fieldglass.sound') === 'off' && !document.querySelector('#sound-on').checked &&
      [...document.querySelectorAll('.speaker')].every(b => b.ariaPressed === 'true' && b.ariaLabel === 'Unmute') &&
      m?.[m.war]?.paused && Object.values(m).every(t => typeof t !== 'object' || (t.paused && t.volume === 0));
  });
  const ready = () => p.waitForFunction(() => window.fg?.startMusic()?.ww2 && document.querySelector('.plate-name').textContent);
  await p.goto(base + '?plan=yorktown', { waitUntil:'domcontentloaded' });
  await p.waitForFunction(() => window.fg?.startMusic()?.revolution?.volume > .1 && fg.startMusic().revolution.time > .1 && document.querySelector('#dedication').open);
  const paragraphs = nodes => nodes.map(n => n.textContent);
  const dedication = await p.$$eval('#dedication .text p', paragraphs);
  await p.click('#dedication .speaker');
  ok(await muted(), 'the dedication speaker stops the playing march and sets all speakers to Unmute');
  await p.keyboard.press('Escape');
  await p.mouse.move(0, 0);
  await p.keyboard.press('m');
  await p.waitForFunction(() => !fg.startMusic().revolution.paused && fg.startMusic().revolution.volume > .1 && document.querySelector('.plate-name').textContent);
  ok(await p.$eval('.label .speaker', b => b.ariaLabel === 'Mute'), 'M restarts the march and shows Mute');
  await shot('start');
  await p.click('.tl-war[data-war="ww2"]');
  await ready();
  await p.click('.label .speaker');
  ok(await muted(), 'the header speaker cuts both marches during a war change');
  await p.reload({ waitUntil:'domcontentloaded' });
  await ready();
  ok(await muted(), 'reload keeps the war and mute');
  await shot('muted');

  await p.setViewport({ width:1280, height:700 });
  for (const war of ['revolution','war-of-1812','civil-war','ww1','ww2']) {
    await p.click(`.tl-war[data-war="${war}"]`);
    const fit = await p.$$eval('.label > *', items => {
      const rects = items.map(el => el.getBoundingClientRect());
      return rects.every((r,i) => (!i || r.left >= rects[i-1].right) && r.right < document.querySelector('#plan').getBoundingClientRect().left &&
        (i < 2 || r.width >= 44 && r.height >= 44 && items[i].contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))));
    });
    ok(fit, `${war} at 1280 × 700 has clear header targets at least 44 px across`);
  }
  await Promise.all([p.waitForNavigation(), p.click('#credits-link')]);
  await p.waitForNetworkIdle();
  const n = await p.evaluate(() => ['#pieces li','#recordings li','#battles details'].map(s => document.querySelectorAll(s).length));
  const json = async path => (await fetch(base + path)).json();
  const loaded = await p.$$eval('#recordings details', groups => groups.length && groups.every(d => d.querySelector('.terms')));
  ok(n[0] === (await json('music/manifest.json')).length && loaded && n[2] === (await json('battles/index.json')).length,
    `Credits lists ${n[0]} pieces, ${n[1]} sound credits and ${n[2]} battles`);
  ok(await p.$eval('.dedication time', t => t.dateTime === '2026-12-25' && t.innerText === '12/25/2026'),
    'Credits dates the dedication 12/25/2026');
  const tribute = await p.$$eval('.dedication p', paragraphs);
  ok(tribute.length === 4 && tribute.every((t,i) => t === dedication[i]), 'Credits repeats all four dedication paragraphs');
  ok(await p.$eval('section[aria-label="Dedication"]', section => {
    const box = section.getBoundingClientRect(), main = section.closest('main').getBoundingClientRect();
    return Math.abs(box.left + box.right - main.left - main.right) < 1 &&
      [...section.children].every(p => getComputedStyle(p).textAlign === 'center') && box.bottom <= innerHeight;
  }), 'the dedication is centered and fully visible at 1280 × 700');
  await shot('credits');
  await Promise.all([p.waitForNavigation(), p.click('.dedication a')]);
  await p.waitForSelector('#chapter-list .ch.on');
  ok(p.url() === base + '#sidi-bou-zid' && await p.$eval('#chapter-list .ch.on', el => el.textContent.startsWith('04:00Frühlingswind')),
    'the Credits dedication opens Sidi Bou Zid at its first chapter');
  await shot('credits-battle');
  await p.goBack();
  await p.waitForNetworkIdle();
  await p.click('nav a[href="#music"]');
  await shot('music');
  await p.click('nav a[href="#sound"]');
  await p.click('#recordings summary');
  ok(await p.$eval('#recordings details', d => d.open && d.querySelector('a.terms').href.includes('creativecommons.org')), 'a recording group opens with licence links');
  await shot('recordings');
  await p.click('nav a[href="#sources"]');
  await p.click('#battles summary');
  await p.waitForSelector('#battles ol li');
  const first = (await json('battles/index.json'))[0];
  const count = (await json(`battles/${first.id}/battle.json`)).sources.length;
  ok((await p.$$('#battles ol > li')).length === count, `${first.id} opens all ${count} sources`);
  await shot('sources');
  await Promise.all([p.waitForNavigation(), p.click('#back')]);
  await ready();
  ok(await muted() && p.url().endsWith('#ww2'), 'All battles returns to the muted Second World War list');
  await p.click('.row[data-id="sidi-bou-zid"]');
  await p.waitForFunction(() => location.hash.startsWith('#sidi-bou-zid') && window.fg.music());
  ok(await muted(), 'the battle inherits the mute');
  ok(!errs.length, 'page errors: ' + (errs.join(' | ') || 'none'));
  await br.close();
})().catch(e => { console.log('FAIL ' + e.stack); process.exit(1); });
