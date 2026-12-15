// Sidi Bou Zid. Check the sheet on desktop, including laptop-sized windows.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(), errors = [];
  p.on('pageerror', e => errors.push(e.message));
  await p.setViewport({ width: 1280, height: 700 });
  await p.goto(base + '#sidi-bou-zid', { waitUntil: 'networkidle0' });
  const state = () => p.evaluate(() => fg.state());
  const shot = name => p.screenshot({ path: dir + '/' + name + '.png' });
  const frame = () => p.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
  const start = await state();
  ok(start.opening?.cover && !start.playing, 'cover at rest');
  await p.keyboard.press('Space');
  await p.waitForFunction(() => fg.state().speaking && fg.sound()?.loaded > 0);
  await p.click('#play');
  const paused = await state();
  ok(!paused.playing && Math.abs(paused.cam.zoom - start.cam.zoom) < 1e-9, 'lands on the same sheet and pauses');
  await p.waitForFunction(() => getComputedStyle(document.querySelector('#bar')).filter === 'none');
  await p.click('#settings-btn'); await shot('settings');
  await p.click('#follow');
  ok(!(await state()).follow, 'manual framing in Settings');
  await p.keyboard.press('Escape'); await p.keyboard.press('f'); await frame();
  ok((await state()).follow && await p.$('#settings[hidden]'), 'F returns from manual framing');
  for (const [width, height] of [[1280, 700], [1536, 830], [1440, 900], [1920, 900], [1366, 660]]) {
    await p.setViewport({ width, height }); await frame();
    const results = await p.evaluate(async () => {
      const chapters = [...document.querySelectorAll('.ch > button')], issues = [], views = new Set();
      for (let i = 0; i < chapters.length; i++) {
        chapters[i].click();
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        const cap = document.querySelector('#caption');
        if (cap.scrollHeight > cap.clientHeight + 1 || cap.scrollWidth > cap.clientWidth + 1) issues.push([i + 1, cap.scrollHeight - cap.clientHeight]);
        views.add(JSON.stringify(fg.state().cam));
      }
      return { n: chapters.length, issues, views: views.size };
    });
    ok(results.n === 18 && !results.issues.length && results.views === 1, width + ' × ' + height + ' chapters ' + JSON.stringify(results));
  }
  await p.click('#info-btn'); await frame(); await shot('chapters');
  await p.click('#top-close'); await p.keyboard.press('i'); await frame();
  ok((await state()).clear.l === 0 && !await p.$('body:not(.immersive)'), 'immersive gives the sheet the full window');
  await p.keyboard.press('Escape');
  await p.evaluate(() => { const s = document.querySelector('#scrub'); s.value = s.max; s.dispatchEvent(new Event('input')); });
  await frame(); await p.click('.result'); await frame(); await shot('result');
  ok(await p.$('#top.open #outcome[open]'), 'outcome opens at the close');
  await p.click('#top-close'); await p.click('#play'); await frame();
  ok((await state()).playing && !await p.$('body.complete'), 'replay restarts');
  await p.goto('about:blank');
  await p.goto(base + '#sidi-bou-zid@1943-02-14T08:00', { waitUntil: 'networkidle0' });
  await p.click('#play');
  await p.waitForFunction(() => fg.state().speaking && fg.state().at >= 2);
  await p.click('#play'); await frame(); await shot('named');
  // At this size the German guns are against the right edge of the sheet.
  const { x, y, tag } = await p.evaluate(() => fg.rings().find(u => u.id === 'garty'));
  const gold = box => p.evaluate(([l, t, r, b]) => {
    const c = document.querySelector('#map'), k = c.width / innerWidth;
    const d = c.getContext('2d').getImageData(l * k, t * k, (r - l) * k, (b - t) * k).data;
    let n = 0;
    for (let i = 0; i < d.length; i += 4) if (d[i] > 240 && d[i+1] > 200 && d[i+2] < 90) n++;
    return Math.round(n / (k * k));
  }, box);
  const box = [x - 33, y - 30, x + 33, y + 30], during = await gold(box);
  ok(during > 500 && tag && await gold(tag) > 500, 'gold oval and name at the spoken cue, oval pixels ' + during);
  await p.mouse.click(x, y); await frame(); await shot('selected');
  const after = await gold(box);
  ok((await state()).selected === 'garty' && after < 50, 'selection replaces the oval, gold pixels ' + after);
  await p.goto('about:blank');
  await p.goto(base + '#sidi-bou-zid@1943-02-14T15:00', { waitUntil: 'networkidle0' });
  await p.click('#play');
  await p.waitForFunction(() => fg.state().at >= 7);
  await shot('spoken');
  await p.waitForFunction(() => fg.state().at >= 18);
  await shot('capture');
  const mix = await p.evaluate(() => [fg.music().mood, fg.sound().log.map(v => v.layer)]);
  ok(!mix[0] && mix[1].includes('script') && mix[1].every(s => ['script', 'rumble'].includes(s)), 'only the script and field under the narrator');
  ok(!errors.length, 'page errors ' + JSON.stringify(errors));
  await br.close();
})().catch(e => { console.log('FAIL', e); process.exit(1); });
