// Use two panes in one desktop browser to check the window width boundary.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  try {
    const p = await br.newPage();
    await p.setViewport({ width:1536, height:830 });
    const errors = [];
    p.on('pageerror', e => errors.push(e.message));
    await p.goto(base + 'about/');
    const link = base + '?study=a#cowpens@07:30';
    await p.setContent(`<style>body{margin:0;display:flex}iframe{border:none;height:100vh}iframe+iframe{flex:1}</style>
      <iframe width="640" src="${link}"></iframe><iframe src="${base}about/"></iframe>`);
    const pane = await (await p.$('iframe')).contentFrame();
    await pane.waitForSelector('#phone[open]');
    ok(await pane.evaluate(() => !window.fg && !document.querySelector('#loading').hidden), '640px desktop pane waits before starting the battle');
    await p.screenshot({ path: dir + '/desktop-panes.png' });
    // Capture the browser API call without touching the machine's clipboard.
    await pane.evaluate(() => Object.defineProperty(navigator, 'clipboard', {
      configurable:true, value:{ writeText:async text => { window.copied = text; } }
    }));
    await pane.click('#copy-link');
    await pane.waitForSelector('#phone [role=status]:not(:empty)');
    ok(await pane.evaluate(() => window.copied) === link, 'Copy link preserves the study, battle and replay time');
    await p.keyboard.press('Escape');
    ok(await pane.$('#phone[open]'), 'Escape keeps the notice open');
    await pane.evaluate(() => Object.defineProperty(navigator, 'clipboard', { value:undefined }));
    await pane.click('#copy-link');
    ok(await pane.$eval('#phone input', el => !el.hidden && el.value === location.href && el.selectionEnd === el.value.length), 'manual copy selects the full address');
    await p.$eval('iframe', el => el.width = '900');
    await pane.waitForFunction(() => window.fg && document.querySelector('#loading').hidden);
    ok(await pane.evaluate(() => location.search === '?study=a' && location.hash === '#cowpens' &&
      !document.querySelector('#phone').open && document.querySelector('#title').textContent.includes('Cowpens')), 'widening the pane opens the same battle link');
    await p.goto(base);
    await p.waitForFunction(() => window.fg && !document.querySelector('#splash').hidden);
    ok(!await p.$('#phone[open]'), 'the full desktop opens without a notice');
    ok(!errors.length, 'page errors ' + JSON.stringify(errors));
  } finally { await br.close(); }
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
