// Serve an older shell in one tab, then let the real dist/ take over, as on a deploy.
// Run with fg.sh up <dir> dist, then fg.sh drive <dir> .../journeys/updates.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);

(async () => {
  const shell = await (await fetch(base)).text();
  const current = await (await fetch(base + 'version.json')).json();
  ok(shell.includes(JSON.stringify(current).replaceAll('<', '\\u003c')), 'the page and version.json carry the same build and notes');
  const old = { build: 'before', changes: current.changes.slice(0, -2) };
  const previous = shell.replace(/(<script type="application\/json" id="build">).*?<\/script>/,
    (_, start) => start + JSON.stringify(old).replaceAll('<', '\\u003c') + '</script>');
  const browser = await puppeteer.launch({ executablePath: exe, headless: 'shell' });
  try {
    const p = await browser.newPage();
    await p.setViewport({ width: 1440, height: 900 });
    p.on('pageerror', e => ok(false, e.message));
    // Observe the Fetch cache mode before request interception strips transport headers.
    await p.evaluateOnNewDocument(() => {
      const send = window.fetch;
      window.fetch = (url, opts) => {
        if (url === 'version.json') window.pollCache = opts.cache;
        return send(url, opts);
      };
    });
    let vintage = true, response = old;
    await p.setRequestInterception(true);
    p.on('request', req => {
      if (req.isNavigationRequest() && vintage) return req.respond({ contentType: 'text/html', body: previous });
      if (req.url() === base + 'version.json' && response) {
        if (response === 'offline') return req.abort('internetdisconnected');
        return req.respond({ contentType: 'application/json', body: JSON.stringify(response) });
      }
      return req.continue();
    });
    const ready = () => p.waitForFunction(() => window.fg && (!document.querySelector('#splash').hidden || document.querySelector('.ch.on')));
    const shot = name => p.screenshot({ path: dir + '/updates-' + name + '.png' });
    const hidden = () => p.$eval('#updates', el => el.hidden);
    const notes = () => p.$$eval('#updates li', els => els.map(el => el.textContent));
    const refocus = async () => {
      const poll = new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error('No version check on focus')), 5000);
        const done = req => {
          if (req.url() !== base + 'version.json') return;
          p.off('requestfinished', done).off('requestfailed', done);
          clearTimeout(timer);
          resolve();
        };
        p.on('requestfinished', done).on('requestfailed', done);
      });
      // Headless shell has no window manager to switch focus between windows.
      await p.evaluate(() => window.dispatchEvent(new Event('focus')));
      await poll;
      await p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    };
    const reload = async () => {
      await Promise.all([p.waitForNavigation(), p.click('#reload')]);
      await ready();
    };

    await p.goto(base + '?plan=cowpens#cowpens@07:21');
    await ready();
    ok(await hidden(), 'no notes on a first visit');
    await refocus();
    ok(await hidden() && await p.evaluate(() => window.pollCache === 'no-store'), 'same build stays quiet and refocus bypasses the cache');
    for (response of ['offline', { build: 'bad', changes: [1] }]) {
      await refocus();
      ok(await hidden(), 'failed or malformed poll leaves the page alone');
    }
    await p.click('#play');
    const start = await p.evaluate(() => fg.state().t);
    vintage = false;
    response = null;
    await refocus();
    await p.waitForSelector('#reload', { visible: true });
    await p.waitForFunction(t => fg.state().t > t, {}, start);
    ok(await p.evaluate(() => fg.state().playing && document.activeElement.id === 'play'), 'the prompt leaves play and focus alone');
    ok(JSON.stringify(await notes()) === JSON.stringify(current.changes.slice(-2).reverse()), 'only new notes, newest first');
    await shot('playing');
    const popup = new Promise(resolve => p.once('popup', resolve));
    await p.click('#updates a');
    const historyPage = await popup;
    await historyPage.waitForSelector('#releases li', { visible: true });
    const entries = await historyPage.$$eval('#releases li', rows => rows.map(row =>
      row.querySelector('a').textContent + ' ' + row.querySelector('span').textContent));
    const expected = await (await fetch(base + 'credits/releases.json')).json();
    ok(entries.length === 10 && entries.every((entry, i) => entry === expected[i].split(' (PR')[0]),
      'the notice opens ten releases with their notes in order');
    await historyPage.setViewport({ width: 1440, height: 1200 });
    await historyPage.evaluate(() => scrollTo(0, 0));
    await historyPage.screenshot({ path: dir + '/updates-releases.png', fullPage: true });
    await historyPage.click('nav a[href="#project"]');
    await historyPage.waitForSelector('.byline', { visible: true });
    await historyPage.click('nav a[href="#releases"]');
    await historyPage.waitForSelector('#releases li', { visible: true });
    ok(await historyPage.$$eval('#releases li', rows => rows.length === 10), 'Credits reopens the same ten notes');
    await historyPage.close();
    await p.click('#info-btn');
    await p.click('#chapter-list .ch:nth-of-type(7) > button');
    await p.waitForFunction(() => document.querySelector('#cap-title').textContent === 'The main line', { timeout: 4000 });
    await reload();
    ok(await p.evaluate(() => fg.state().playing && !fg.state().opening && document.querySelector('#cap-title').textContent === 'The main line' &&
      location.search === '?plan=cowpens' && !history.state), 'Reload uses the chapter at the click and resumes play only once');
    ok(await hidden(), 'no duplicate notes after accepting the update');
    await p.waitForFunction(() => +getComputedStyle(document.querySelector('#caption')).opacity > .95);
    const audio = await p.evaluate(() => [fg.sound().state, fg.state().speaking]);
    ok(audio[0] === 'running' && audio[1], 'resumed sound and narration: ' + audio);
    await shot('resumed');
    await p.reload(); await ready();
    ok(await p.evaluate(() => fg.state().opening?.cover), 'ordinary reload still opens the cover');

    await p.setViewport({ width: 1280, height: 700 });
    response = { build: 'later', changes: [...current.changes, 'Added a battle.'] };
    await refocus(); await p.waitForSelector('#reload', { visible: true });
    await p.click('#updates-close'); await refocus();
    ok(await hidden() && await p.evaluate(() => fg.state().opening?.cover), 'dismissal lasts for this build and does not start the cover');
    response = { build: 'another', changes: [...current.changes, 'Corrected a unit position.'] };
    await refocus(); await p.waitForSelector('#reload', { visible: true });
    await p.keyboard.press('Escape');
    ok(await hidden() && await p.evaluate(() => fg.state().opening?.cover), 'a later build prompts again and Esc leaves the cover in place');

    response = null;
    await p.evaluate(() => {
      localStorage.setItem('fieldglass.dedication', 'seen');
      localStorage.setItem('fieldglass.version', JSON.stringify({ build: 'past', count: 0 }));
    });
    await p.goto(base + '?plan=cowpens#revolution'); await ready();
    await p.waitForFunction(() => document.querySelector('.plate-name').textContent.length);
    ok(!await hidden() && await p.$eval('#reload', el => el.hidden) && (await notes()).length === current.changes.length, 'return visit shows all missed notes without Reload');
    await shot('return');
    await p.keyboard.press('Escape');
    ok(await hidden(), 'Esc closes What Changed');
    await p.reload(); await ready();
    ok(await hidden(), 'no repeat on the same build');

    // The visitor last saw the 21 notes of changes.txt. The release tags carry every note after those.
    const revisit = async count => {
      await p.evaluate(n => localStorage.setItem('fieldglass.version', JSON.stringify({ build: 'past', count: n })), count);
      await p.reload(); await ready();
    };
    await revisit(21);
    const missed = await notes();
    ok(!await hidden() && missed.length > 0 && missed.length === current.changes.length - 21 &&
      missed.at(-1).startsWith('Land fire on the sheets') && !missed.some(n => /no release notes|#\d/.test(n)),
      'a return visit lists the merges since the last one: ' + missed.join(' | '));
    await shot('since-last-visit');
    await revisit(current.changes.length);
    ok(await hidden(), 'a return visit to a build with no new notes stays quiet');

    vintage = true;
    await p.goto(base + '?study=b#gettysburg@1863-07-02T12:20');
    await ready();
    vintage = false;
    response = null;
    await refocus(); await p.waitForSelector('#reload', { visible: true });
    await reload();
    ok(await p.evaluate(() => !fg.state().playing && !fg.state().opening && fg.state().t === Date.UTC(1863,6,2,12)/1000 &&
      location.search === '?study=b'), 'a paused multi-day battle returns paused at the chapter start with its chosen map');
    await shot('paused');

    // Speed up only the three-minute timer. Simulate a background tab with storage blocked.
    await p.evaluateOnNewDocument(() => {
      Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('Blocked', 'SecurityError'); } });
      Object.defineProperty(document, 'hidden', { configurable: true, value: true });
      const interval = window.setInterval;
      window.ticks = 0;
      window.setInterval = (fn, ms, ...args) => ms === 180000
        ? interval(() => { window.ticks++; fn(); }, 200)
        : interval(fn, ms, ...args);
    });
    vintage = true;
    await p.goto(base + '?study=a#cowpens@07:30');
    await ready();
    await p.waitForFunction(() => window.ticks > 0, { timeout: 4000 });
    ok(await hidden() && !await p.evaluate(() => window.pollCache), 'a hidden tab skips the timer');
    await p.evaluate(() => { delete document.hidden; });
    await p.waitForSelector('#reload', { visible: true, timeout: 4000 });
    ok((await notes()).length === 2, 'the timer offers updates even with storage blocked');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
