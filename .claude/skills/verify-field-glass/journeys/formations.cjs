// Look for signs at crowded points, then use the signs to open the cards.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);

(async () => {
  const browser = await puppeteer.launch({ executablePath: exe, headless: 'shell' });
  try {
    const p = await browser.newPage();
    p.on('pageerror', e => ok(false, e.message));
    const frames = () => p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    const shot = name => p.screenshot({ path: dir + '/' + name + '.png' });
    const visible = () => p.evaluate(() => {
      const { l, r, b } = fg.state().clear;
      return fg.rings().filter(u => u.x >= l && u.x <= r && u.y >= 0 && u.y <= b);
    });
    async function open(hash) {
      await p.goto('about:blank');
      await p.goto(base + '#' + hash + ',warp');
      await p.waitForFunction(() => window.fg && document.querySelector('output').value);
      await p.click('#top-close');
      await p.mouse.move(1, 1);
      await p.evaluate(() => document.fonts.ready);
      await frames();
    }
    for (const [width, height, deviceScaleFactor] of [[1280,700,1.5], [1536,830,1.25]]) {
      await p.setViewport({ width, height, deviceScaleFactor });
      await open('celles@1944-12-24T14:45');
      const units = await visible(), names = units.filter(u => u.tag).length;
      const leaders = units.filter(u => u.callout), compact = units.filter(u => u.width === 18);
      ok(units.length === 13 && names === 13 && leaders.length && compact.length,
        width + ' Celles ' + names + '/13 names, ' + compact.length + ' compact, ' + leaders.length + ' leaders');
      await shot('celles-' + width);
      for (const u of [leaders[0], compact[0]]) {
        if (!u) continue;
        const { x, y } = u.callout || u;
        await p.mouse.move(x, y);
        await frames();
        ok(await p.$eval('#hover', el => !el.hidden), 'tip on ' + u.id);
        await p.mouse.click(x, y);
        await frames();
        const s = await p.evaluate(() => fg.state());
        const after = (await visible()).find(v => v.id === u.id);
        ok(s.selected === u.id && after.width === 22 && !after.callout && s.follow &&
          Math.hypot(s.card.ring.x - u.x, s.card.ring.y - u.y) < 1,
          'click ' + u.id + ' gives ' + s.selected + ' at the recorded point');
        await shot('selected-' + width + '-' + u.id);
        await p.keyboard.press('Escape');
        await frames();
      }
    }
    for (const [hash, old] of [['gettysburg@1863-07-03T15:00',39], ['somme@1916-07-01T07:33',28]]) {
      await open(hash);
      const units = await visible(), dots = units.filter(u => u.width === 8 && !u.callout);
      ok(units.length > 50 && dots.length < old / 2, hash + ' paused, dots ' + old + ' → ' + dots.length);
      await shot(hash.split('@')[0] + '-paused');
      await p.click('#play');
      await frames();
      const active = await visible(), target = active.find(u => !u.callout && units.some(v => v.id === u.id && v.callout));
      ok(!!target, hash + ' playback leaves space for names in close groups');
      if (!target) continue;
      await p.mouse.move(target.x, target.y);
      await frames();
      const hover = (await visible()).find(u => u.id === target.id);
      ok(hover?.callout && await p.evaluate(() => fg.state().playing), hash + ' hover expands ' + target.id + ' in play');
      await shot(hash.split('@')[0] + '-hover');
    }
  } finally { await browser.close(); }
})().catch(e => { console.log('FAIL', e); process.exit(1); });
