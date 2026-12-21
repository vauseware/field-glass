const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  try {
    const p = await br.newPage();
    await p.setViewport({ width: 1280, height: 700 });
    await p.evaluateOnNewDocument(() => localStorage.setItem('fieldglass.dedication', 'seen'));
    const shot = name => p.screenshot({ path: `${dir}/reports-${name}.png` });
    let body, fail = true, breakLoad = false;
    await p.setRequestInterception(true);
    p.on('request', req => {
      if (breakLoad && req.url().endsWith('/battle.json')) return req.abort();
      if (req.url() !== base + 'api/report') return req.continue();
      body = JSON.parse(req.postData());
      return req.respond({ status: fail ? 502 : 204 });
    });
    await p.goto(base, { waitUntil: 'networkidle0' });
    if (await p.$('#updates:not([hidden])')) await p.click('#updates-close');
    await shot('start');
    await p.click('#splash [data-report]');
    ok(await p.$eval('#report p', el => el.textContent === 'Start screen'), 'Report identifies the start screen');
    await shot('start-form');
    await p.keyboard.press('Escape');
    await p.goto(base + '?test#cowpens@07:30,play,select=howard', { waitUntil: 'domcontentloaded' });
    await p.waitForSelector('#info-btn', { visible: true });
    await p.click('#info-btn');
    await shot('menu');
    ok(await p.$eval('.chapter-menu', menu => [...menu.children].map(b => b.textContent).join() === 'Chapters,Details,Sources'),
      'Only Chapters, Details and Sources appear in the menu');
    await p.click('#report-open');
    await p.select('#report select', 'Playback glitch');
    await p.type('#report textarea', 'The clock skips forward.');
    await p.type('#report input', 'viewer@example.org');
    await shot('form');
    ok(await p.$eval('#play', el => el.ariaLabel === 'Play'), 'Report pauses play and typing leaves it paused');
    await p.click('#report [type=submit]');
    await p.waitForFunction(() => document.querySelector('#report [role=status]').textContent.includes('try again'));
    await shot('retry');
    ok(body.link.startsWith('#cowpens@07:') && body.link.endsWith(',select=howard') && body.location.includes('Chapter') && body.device.includes('1280 × 700'), JSON.stringify(body));
    fail = false;
    await p.click('#report [type=submit]');
    await p.waitForSelector('#report form[hidden]');
    ok(body.message === 'The clock skips forward.' && body.email === 'viewer@example.org', 'Retry keeps the report and contact');
    await shot('sent');
    await p.click('#report [type=button]');
    await p.click('#src-btn');
    ok(await p.$eval('#report-open', button => button.matches('#top > :last-child') &&
      button.getBoundingClientRect().top >= document.querySelector('#sources').getBoundingClientRect().bottom),
      'Report sits below Sources in the sidebar footer');
    await shot('sources');
    await p.goto(base + '?dated#sidi-bou-zid@1943-02-14T07:35,warp');
    await p.waitForSelector('#report-open', { visible: true });
    await p.screenshot({ path: dir + '/chapters.jpg', quality: 92 });
    await p.click('.chapter-progress button');
    await p.screenshot({ path: dir + '/chapter-list.jpg', quality: 92 });
    await p.click('#report-open');
    await p.select('#report select', 'Other');
    await p.type('#report textarea', 'Check this time.');
    await p.click('#report [type=submit]');
    await p.waitForSelector('#report form[hidden]');
    ok(body.link === '#sidi-bou-zid@1943-02-14T07:35:00' && !body.email, 'Dated link and optional email');
    breakLoad = true;
    await p.goto(base + '?failure#cowpens');
    await p.waitForSelector('#report-error', { visible: true });
    await p.click('#report-error');
    ok(await p.$eval('#report p', el => el.textContent === 'Loading cowpens'), 'Load failure identifies Cowpens');
    await shot('error');
  } finally { await br.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
