// Use two panes in one desktop browser to check the window width boundary.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  try {
    const p = await br.newPage();
    await p.setViewport({ width:1536, height:830, hasTouch:true });
    const errors = [];
    p.on('pageerror', e => errors.push(e.message));
    // Capture the share request without opening the system menu.
    await p.evaluateOnNewDocument(() => {
      Object.defineProperty(navigator, 'share', { value: location.hash ? async data => {
        window.shared = data;
        if (window.shareError) throw new DOMException('', window.shareError);
      } : undefined });
    });
    await p.goto(base + 'about/');
    const link = base + '?study=a#cowpens@07:30';
    await p.setContent(`<style>body{margin:0;display:flex}iframe{border:none;height:100vh}iframe+iframe{flex:1}</style>
      <iframe width="640" src="${link}"></iframe><iframe src="${base}about/"></iframe>`);
    const pane = await (await p.$('iframe')).contentFrame();
    await pane.waitForSelector('#phone:not([hidden])');
    ok(await pane.evaluate(() => location.pathname.endsWith('/about/') &&
      !document.querySelector('nav').getClientRects().length && document.querySelector('article h2').textContent === 'Foreword' &&
      document.documentElement.scrollWidth <= innerWidth), '640px pane shows About without a navigation bar or horizontal scrolling');
    await p.screenshot({ path: dir + '/desktop-panes.png' });
    ok(await pane.evaluate(() => ['Copy link', 'Share'].every(name => {
      const button = document.querySelector('#phone button[aria-label="' + name + '"]');
      return button?.querySelector('svg') && button.offsetWidth >= 44 && button.offsetHeight >= 44;
    })), 'both icons have accessible names and 44px targets');
    await pane.click('#share-link');
    ok(await pane.evaluate(() => window.shared.url) === link, 'Share preserves the study, battle and replay time');
    await pane.evaluate(() => window.shareError = 'AbortError');
    await pane.click('#share-link');
    ok(await pane.evaluate(() => !document.querySelector('#phone').hidden &&
      !document.querySelector('#phone [role=status]').textContent), 'canceling Share leaves the notice open without an error');
    await pane.evaluate(() => window.shareError = 'NotAllowedError');
    await pane.click('#share-link');
    ok(await pane.$eval('#phone [role=status]', el => el.textContent.includes('Copy link')), 'blocked sharing points to Copy link');
    // Capture the browser API call without touching the machine's clipboard.
    await pane.evaluate(() => Object.defineProperty(navigator, 'clipboard', {
      configurable:true, value:{ writeText:async text => { window.copied = text; } }
    }));
    await pane.click('#copy-link');
    await pane.waitForSelector('#phone [role=status]:not(:empty)');
    ok(await pane.evaluate(() => window.copied) === link, 'Copy link preserves the study, battle and replay time');
    await pane.evaluate(() => Object.defineProperty(navigator, 'clipboard', { value:undefined }));
    await pane.click('#copy-link');
    ok(await pane.$eval('#phone input', (el, url) => !el.hidden && el.value === url && el.selectionEnd === el.value.length, link), 'manual copy selects the full address');
    // Resize a pane on a touch laptop, keeping the desktop viewport fixed.
    await p.$eval('iframe', el => {
      el.style.height = '500px';
      el.width = '900';
    });
    await pane.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    ok(await pane.evaluate(() => matchMedia('(pointer: coarse)').matches && !window.fg &&
      !document.querySelector('#phone').hidden), 'a wide, shallow touch pane still waits');
    await p.screenshot({ path: dir + '/desktop-touch.png' });
    await p.$eval('iframe', el => el.style.height = '501px');
    await pane.waitForFunction(() => window.fg && document.querySelector('#loading').hidden);
    ok(await pane.evaluate(() => location.search === '?study=a' && location.hash === '#cowpens' &&
      !document.querySelector('#phone') && document.querySelector('#title').textContent.includes('Cowpens')), 'giving the pane enough room opens the same battle link');
    await p.$eval('iframe', el => el.width = '640');
    await pane.waitForSelector('#phone:not([hidden])');
    ok(await pane.evaluate(() => location.pathname.endsWith('/about/')), 'shrinking an open replay returns to About');
    await p.$eval('iframe', el => el.src = './');
    await pane.waitForFunction(() => !location.hash && document.querySelector('#phone:not([hidden])'));
    ok(await pane.$eval('#share-link', el => el.hidden), 'Share stays hidden without system sharing');
    await Promise.all([pane.waitForNavigation(), pane.click('#sources')]);
    ok(await pane.evaluate(() => location.pathname.endsWith('/credits/') && document.querySelector('h1').textContent.includes('Credits')), 'the article opens Credits in the narrow pane');
    await p.$eval('iframe', el => el.src = './');
    await pane.waitForSelector('#phone:not([hidden])');
    await p.$eval('iframe', el => el.width = '900');
    await pane.waitForSelector('nav', { visible:true });
    ok(await pane.$('#sources[href]'), 'direct About restores navigation when widened');
    await p.goto(base + 'about/');
    await p.waitForSelector('nav', { visible:true });
    ok(await p.$eval('#phone', el => el.hidden), 'desktop About keeps its navigation without the notice');
    await p.goto(base);
    await p.waitForFunction(() => window.fg && !document.querySelector('#splash').hidden);
    ok(!await p.$('#phone'), 'the full desktop opens without a notice');
    await p.setViewport({ width:1536, height:830, hasTouch:false });
    await p.goto(base + 'about/');
    await p.setContent(`<iframe width="900" height="500" src="${link}"></iframe>`);
    const mousePane = await (await p.$('iframe')).contentFrame();
    await mousePane.waitForFunction(() => window.fg && document.querySelector('#loading').hidden);
    ok(await mousePane.evaluate(() => !document.querySelector('#phone')), 'a mouse user can open the same shallow pane');
    ok(!errors.length, 'page errors ' + JSON.stringify(errors));
  } finally { await br.close(); }
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
