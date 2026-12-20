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
  ['cowpens@07:10', 'gun1', 'folio'],
  ['chippawa@17:30', 'ra6', 'admiralty'],
  ['chancellorsville@1863-05-02T12:00', 'carter', 'atlas'],
  ['chancellorsville@1863-05-02T12:00', 'dilger', 'atlas'],
  ['amiens@10:40', 't5b', 'trench'],
  ['amiens@10:40', 'w6', 'trench'],
  ['sidi-bou-zid@1943-02-14T10:05', 'tigers', 'situation'],
  ['kasserine@1943-02-20T11:00', 'fr75', 'situation'],
  ['bunker-hill@1775-06-17T13:00', 'somerset', 'folio', 'survey'],
  ['bunker-hill@1775-06-17T13:00', 'symmetry', 'folio'],
  ['new-orleans@1814-12-23T19:31', 'carolina', 'admiralty', 'broadside'],
  ['shiloh@1862-04-06T16:01', 'tyler', 'atlas'],
  ['fort-fisher@1865-01-13T09:00', 'monadnock', 'atlas', 'sketch'],
  ['fort-fisher@1865-01-13T09:00', 'canonicus', 'atlas'],
  ['tarawa@1943-11-20T08:28', 'ringgold', 'situation'],
  ['tarawa@1943-11-20T08:28', 'dashiell', 'situation'],
  ['tarawa@1943-11-21T06:00', 'doyen', 'situation'],
  ['omaha-beach@06:30', 'dd_mccook', 'situation', 'contact'],
  ['iwo-jima@1945-02-23T07:00', 'lst779', 'situation'],
  ['kasserine@1943-02-20T11:00', 'menton3', 'situation'],
  ['cowpens@07:10', 'washington', 'folio'],
  ['cowpens@07:10', 'legioncav', 'folio'],
  ['cowpens@07:10', 'ld17', 'folio'],
  ['cowpens@07:10', 'howard', 'folio'],
  ['cowpens@07:10', 'connelly', 'folio'],
  ['cowpens@07:10', 'triplett', 'folio'],
  ['cowpens@07:10', 'varight', 'folio'],
  ['thames@16:07', 'itec', 'admiralty'],
  ['chancellorsville@1863-05-02T12:00', 'va2', 'atlas'],
  ['first-marne@1914-09-05T09:00', 'g22r', 'trench'],
  ['amiens@10:40', 'g27', 'trench'],
  ['amiens@10:40', 'kbays', 'trench'],
  ['tarawa@1943-11-20T10:15', 'ryan', 'situation'],
  ['tarawa@1943-11-20T10:15', 'j_beak', 'situation'],
  ['celles@1944-12-24T14:45', 'r', 'situation'],
];
(async () => {
  const browser = await puppeteer.launch({ executablePath: exe, headless: 'shell' });
  try {
    const p = await browser.newPage();
    p.on('pageerror', e => ok(false, e.message));
    await p.setViewport({ width: 1280, height: 700, deviceScaleFactor: 1.5 });
    const art = new Map();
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
          const title = el('card-title').firstChild;
          const wholeWords = [...title.textContent.matchAll(/\S+/g)].every(match => {
            const r = document.createRange();
            r.setStart(title,match.index);
            r.setEnd(title,match.index+match[0].length);
            return r.getClientRects().length===1;
          });
          return {
            design: document.body.dataset.study,
            title: el('card-title').textContent, name: el('card-name').textContent,
            side: el('card-side').textContent, cmd: el('card-cmd').textContent,
            leader: el('card-cmd-label').checkVisibility(), strength: el('card-strength').textContent,
            state: el('card-state').textContent,
            troop: mark.dataset.troop, model: mark.dataset.model, ship: mark.dataset.ship,
            kind: el('card-kind').textContent, wholeWords,
            sign: mark.getContext('2d').getImageData(0,0,mark.width,mark.height).data.some(x => x),
            target: [close.width, close.height],
            fits: card.left >= box('top').right && card.top >= 0 && card.right <= innerWidth &&
              card.bottom <= box('bar').top &&
              box('card-kind').right <= close.left && el('card').scrollWidth <= el('card').clientWidth &&
              el('card-details').scrollWidth <= el('card-details').clientWidth,
          };
        });
        const label = design+'-'+id;
        const expected = id==='r' ? 'binoculars' : {
          infantry:'crossed-arms',light_infantry:'bugle',riflemen:'target',militia:'powder-horn',cavalry:'sabres',
        }[u.type];
        ok(data.troop === expected,label+' shows '+(expected || u.type));
        const model = {gun1:'light-gun',ra6:'field-bronze',carter:'napoleon',dilger:'napoleon',
          t5b:'mark-v',w6:'whippet',g1ar:'sherman',tigers:'tiger',fr75:'field-75'}[id];
        if (model) ok(data.model===model,label+' shows '+model);
        const ship = {somerset:'third-rate',symmetry:'merchant',carolina:'schooner',tyler:'timberclad',
          monadnock:'miantonomoh',canonicus:'canonicus',ringgold:'fletcher',dashiell:'fletcher',
          doyen:'doyen',dd_mccook:'gleaves',lst779:'lst-542'}[id];
        ok(data.ship===ship && (ship ? data.wholeWords && !data.model && data.kind!==u.type : data.kind===u.type.replace('_',' ')),
          label+' shows '+data.kind+' with the right illustration');
        if (expected || model || ship) art.set(id,await p.$eval('#card-swatch', el=>el.toDataURL()));
        ok(data.target.every(n => Math.round(n) >= 44), label+' close target '+data.target.join(' × '));
        ok(data.design === design && data.title === u.short && data.name === u.name && data.sign &&
          data.cmd === u.commander && data.leader === !!u.commander && data.side === battle.sides[u.side].name,
          label+' shows its illustration, map label, full name, side and recorded command');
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
    const cowpens=['connelly','howard','triplett','varight','washington'];
    ok(cowpens.every(id=>art.has(id)) && new Set(cowpens.map(id=>art.get(id))).size===5,
      'Cowpens has distinct emblems for infantry, light infantry, riflemen, militia and cavalry');
    for (const [a,b] of [['legioncav','ld17'],['washington','legioncav'],['g22r','g27'],['ryan','j_beak'],
      ['gun1','ra6'],['carter','dilger'],['t5b','w6'],['g1ar','tigers'],['somerset','symmetry'],
      ['monadnock','canonicus'],['dd_mccook','ringgold'],['ringgold','dashiell'],['doyen','lst779']]) {
      ok(art.get(a)!==art.get(b),a+' and '+b+' have distinct illustrations');
    }
  } finally { await browser.close(); }
})();
