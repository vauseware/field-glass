// The story page: the way in from Credits and back, both sliders by mouse and keyboard, every picture, and three widths.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);

(async () => {
  const br = await puppeteer.launch({ executablePath:exe, headless:'shell', args:['--no-sandbox'] });
  const p = await br.newPage();
  await p.setViewport({ width:1440, height:900 });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  p.on('response', r => { if (r.status() >= 400) errs.push(`${r.status()} ${r.url()}`); });
  const text = id => p.$eval('#' + id, el => el.textContent);
  const shown = () => p.$eval('#pic', i => i.decode().then(() => i.src.match(/cowpens-\d/)[0]));

  await p.goto(base + 'credits/?war=ww2', { waitUntil:'networkidle0' });
  await p.screenshot({ path:`${dir}/story-credits.png` });
  await Promise.all([p.waitForNavigation({ waitUntil:'networkidle0' }), p.click('aside nav #story')]);
  ok(new URL(p.url()).pathname === '/story/', 'the Credits sidebar opens the story');
  ok(await shown() === 'cowpens-1' && await p.$eval('#prev', b => b.disabled), 'it starts on the first version');
  await p.screenshot({ path:`${dir}/story-top.png` });

  await p.click('#next');
  ok(await shown() === 'cowpens-2', 'Next steps to the second version');
  await p.focus('#when');
  await p.keyboard.press('End');
  ok(await shown() === 'cowpens-9' && await p.$eval('#next', b => b.disabled), 'End on the slider goes to the newest version');
  await p.click('#prev');
  ok(await shown() === 'cowpens-8' && /Astra 6\.3/.test(await text('t')), 'Back steps to the redesign');
  await p.focus('#when');
  await p.keyboard.press('Home');
  ok(await shown() === 'cowpens-1' && await text('d') === 'October 12 · 1 of 9', 'Home on the slider goes to the first version');
  const rail = await (await p.$('#when')).boundingBox();
  await p.mouse.click(rail.x + rail.width / 2, rail.y + rail.height / 2);
  ok(await shown() === 'cowpens-5', 'a click half way along shows the fifth version');

  for (const [i, name] of ['Sidi Bou Zid', 'Cowpens', 'Chippawa', 'Gettysburg', 'The Somme'].entries()) {
    await p.click('#w' + i);
    ok((await text('cap')).startsWith(name) && await p.$eval('#cut', c => c.value) === '50' &&
      await p.$$eval('#wipe img', a => Promise.all(a.map(x => x.decode())).then(() => true)), `${name} loads before and after`);
  }
  const wipe = await (await p.$('#wipe')).boundingBox(), y = wipe.y + wipe.height / 2;
  await p.mouse.move(wipe.x + wipe.width / 2, y);
  await p.mouse.down();
  await p.mouse.move(wipe.x + wipe.width * .2, y, { steps:8 });
  await p.mouse.up();
  const cut = await p.$eval('#cut', c => +c.value);
  ok(cut > 15 && cut < 25 && await p.$eval('#wipe', (w, c) => w.style.getPropertyValue('--x') === c + '%', cut), `a drag moves the wipe to ${cut}%`);
  await p.screenshot({ path:`${dir}/story-wipe.png` });

  // The zoom view: a picture opens, a click zooms, a drag pans, and Next keeps the place.
  const big = () => p.$eval('#big', i => ({ src:i.src.match(/plates\/(.*)\.webp/)[1], at:i.style.transform, z:+i.style.transform.match(/scale\((.*)\)/)[1] }));
  const sharp = name => p.waitForFunction(n => document.getElementById('big').src.endsWith(`plates/large/${n}.webp`), { timeout:5000 }, name).then(() => true, () => false);
  const isOpen = () => p.$eval('#zoom', d => d.open);
  await p.$eval('#when', w => { w.value = 0; w.oninput({ target:w }); });
  await p.click('#pic');
  ok(await isOpen() && await sharp('cowpens-1') && (await big()).z === 1, 'a click on the picture opens it whole, in the sharper copy');
  await p.mouse.click(700, 300);
  const zoomed = await big();
  ok(zoomed.z === 2.5, 'a click zooms in');
  await p.screenshot({ path:`${dir}/story-zoom.png` });
  await p.mouse.move(700, 300); await p.mouse.down(); await p.mouse.move(600, 250, { steps:5 }); await p.mouse.up();
  const moved = await big();
  ok(moved.z === 2.5 && moved.at !== zoomed.at, 'a drag moves it and keeps the zoom');
  await p.click('#znext');
  ok(await sharp('cowpens-2') && (await big()).at === moved.at && await shown() === 'cowpens-2', 'Next keeps the place and moves the page along');
  await p.mouse.move(700, 300); await p.mouse.wheel({ deltaY:-300 });
  await p.waitForFunction(() => +document.getElementById('big').style.transform.match(/scale\((.*)\)/)[1] > 2.5, { timeout:3000 }).then(() => ok(true, 'the wheel zooms further'), () => ok(false, 'the wheel zooms further'));
  await p.keyboard.press('0');
  ok((await big()).z === 1, '0 fits it to the window');
  await p.keyboard.press('Escape');
  ok(!await isOpen(), 'Escape closes it');
  await p.click('#zafter');
  ok(await sharp('after-somme') && await p.$eval('#znext', b => b.disabled), 'the new map of the chosen battle opens from the wipe');
  await p.click('#zprev');
  ok(await sharp('before-somme'), 'Back shows the old map');
  await p.click('#zclose');
  const plates = await p.$$eval('button.zoom img', a => a.map(i => i.getAttribute('src').replace('plates/', '')));
  const lost = await p.evaluate(a => Promise.all(a.map(n => fetch('plates/large/' + n, { method:'HEAD' }).then(r => r.ok ? '' : n))).then(r => r.filter(Boolean)), plates);
  ok(plates.length === 20 && !lost.length, `${plates.length} pictures have a zoom button and a sharper copy ${lost}`);

  const bad = await p.$$eval('img', a => { a.forEach(i => { i.loading = 'eager'; }); return Promise.all(a.map(i => i.decode().then(() => 0, () => i.src))).then(r => r.filter(Boolean)); });
  ok(!bad.length, `every picture loads ${bad}`);
  ok(await p.$$eval('#adr tr', r => r.length) === 14, 'fourteen decisions are listed');
  for (const width of [1440, 760, 380]) {
    await p.setViewport({ width, height:900 });
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `no sideways scroll at ${width} px`);
  }
  await p.setViewport({ width:1440, height:900 });
  ok(await p.$eval('#open', a => a.hash) === '#ww2' && await p.$eval('#back', a => a.hash) === '#ww2' && await p.$eval('#credits', a => a.search) === '?war=ww2',
    'the links back keep the war');
  await p.evaluate(() => scrollTo(0, 0));
  await Promise.all([p.waitForNavigation(), p.click('#back')]);
  ok(new URL(p.url()).pathname === '/' && new URL(p.url()).hash === '#ww2', 'All battles returns to the war');
  ok(!errs.length, `no page errors ${errs}`);
  await br.close();
})();
