// Unit cards on the five maps and their comparison sheets, at laptop size.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
const cases = [
  ['lexington-concord@1775-04-19T05:00', 'lexington', 'folio', 'survey'],
  ['chippawa@17:30', 'r9', 'admiralty', 'broadside'],
  ['chancellorsville@1863-05-02T12:00', 'graham', 'atlas', 'sketch'],
  ['somme@1916-07-01T07:40', 'rif1', 'trench', 'blueprint'],
  ['sidi-bou-zid@1943-02-14T07:35', 'g1ar', 'situation', 'contact'],
  ['omaha-beach@06:30', 'dd_mccook', 'situation'],
  ['kasserine@1943-02-20T11:00', 'menton3', 'situation'],
];
(async () => {
  const browser = await puppeteer.launch({ executablePath: exe, headless: 'shell' });
  try {
    const p = await browser.newPage();
    p.on('pageerror', e => ok(false, e.message));
    await p.setViewport({ width: 1280, height: 700, deviceScaleFactor: 1.5 });
    for (const [link, id, primary, alt] of cases) {
      const battle = await (await fetch(base+'battles/'+link.split('@')[0]+'/battle.json')).json();
      const u = battle.units.find(u => u.id === id);
      for (const design of [primary, alt].filter(Boolean)) {
        const query = design === primary ? '' : primary === 'atlas' ? '?study=a' : '?study=b';
        await p.goto('about:blank');
        await p.goto(base+query+'#'+link+',select='+id+',warp');
        await p.waitForSelector('#card.show #card-strength:not(:empty)');
        const data = await p.evaluate(() => {
          const el = id => document.getElementById(id), box = id => el(id).getBoundingClientRect();
          const card = box('card'), close = box('card-close'), mark = el('card-swatch');
          return {
            design: document.body.dataset.study,
            title: el('card-title').textContent, name: el('card-name').textContent,
            side: el('card-side').textContent, cmd: el('card-cmd').textContent,
            leader: el('card-cmd-label').checkVisibility(), strength: el('card-strength').textContent,
            state: el('card-state').textContent,
            sign: mark.getContext('2d').getImageData(0,0,mark.width,mark.height).data.some(x => x),
            target: [close.width, close.height],
            fits: card.left >= box('top').right && card.top >= 0 && card.right <= innerWidth &&
              card.bottom <= box('bar').top &&
              box('card-kind').right <= close.left && el('card').scrollWidth <= el('card').clientWidth &&
              el('card-details').scrollWidth <= el('card-details').clientWidth,
          };
        });
        const label = design+'-'+id;
        ok(data.target.every(n => Math.round(n) >= 44), label+' close target '+data.target.join(' × '));
        ok(data.design === design && data.title === u.short && data.name === u.name && data.sign &&
          data.cmd === u.commander && data.leader === !!u.commander && data.side === battle.sides[u.side].name,
          label+' shows its sign, map label, full name, side and recorded command');
        ok(data.fits && data.state && data.strength.endsWith(({armor:'vehicles',ship:'ship'})[u.type] ?? 'men'),
          label+' fits beside the panels with '+data.strength+' '+data.state);
        await p.screenshot({ path: dir+'/'+label+'.png' });
        await (await p.$('#card')).screenshot({ path: dir+'/card-'+label+'.png' });
        if (design === 'situation' && id === 'g1ar') {
          const sign = () => p.$eval('#card-swatch', el => el.toDataURL());
          const before = await sign();
          await p.keyboard.press('ArrowRight');
          await p.waitForFunction(() => document.querySelector('#card-state').textContent === 'withdrawing');
          const strength = await p.$eval('#card-strength', el => el.textContent);
          ok(data.state === 'firing' && before !== await sign() && strength !== data.strength,
            label+' steps from '+data.strength+' firing to '+strength+' withdrawing and changes sign');
          await p.screenshot({ path: dir+'/withdrawing.png' });
        }
        await p.click('#card-close');
        ok(await p.$eval('#card', c => c.inert && !c.classList.contains('show')), label+' closes');
      }
    }
  } finally { await browser.close(); }
})();
