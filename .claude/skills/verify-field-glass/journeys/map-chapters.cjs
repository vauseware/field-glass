const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const cases = [
  ['guilford@14:02', 'folio'], ['queenston-heights@07:30', 'admiralty'],
  ['gettysburg@1863-07-03T15:00', 'atlas'], ['somme@1916-07-01T07:33', 'trench'],
  ['sidi-bou-zid@1943-02-14T07:35', 'situation'],
];
const ok = (c,m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
(async () => {
  const browser = await puppeteer.launch({executablePath:exe,headless:'shell'});
  try {
    const p = await browser.newPage();
    p.on('pageerror',e => ok(false,e.message));
    const frame = () => p.evaluate(() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    const shot = name => p.screenshot({path:dir+'/'+name+'.jpg',type:'jpeg',quality:93});
    for (const [link,id] of cases) {
      await p.setViewport({width:1440,height:900});
      await p.goto('about:blank');
      await p.goto(base+'#'+link+',warp');
      await p.waitForFunction(()=>window.fg && document.querySelector('output')?.value,{timeout:6000});
      await frame();
      ok((await p.evaluate(()=>document.body.dataset.study))===id, id+' default');
      ok(await p.evaluate(() => !document.querySelector('#speed,#lapse') &&
        ![...document.querySelectorAll('#keys-list kbd')].some(k => k.textContent === 'T') &&
        document.querySelector('#clock-box output').value.endsWith('×')), id+' read-only rate and automatic time-lapse');
      const layout = () => p.evaluate(() => {
        const $ = s=>document.querySelector(s), box=s=>$(s).getBoundingClientRect();
        const top = $('#top'), active = box('.ch.on > button'), list = box('#chapter-list');
        return top.clientWidth >= top.scrollWidth && top.clientHeight >= top.scrollHeight &&
          box('#clock-box').bottom <= top.getBoundingClientRect().top && box('#clock small').right < box('.speed').left &&
          active.top >= list.top-1 && active.bottom <= list.bottom+1 && box('.chapter-menu').bottom <= list.top &&
          $('#chapter-list').clientWidth >= $('#chapter-list').scrollWidth;
      });
      await shot('index-'+id);
      ok(await layout(),id+' current chapter and clock in view');
      await p.setViewport({width:1280,height:700});
      await frame();
      await p.click('.chapter-menu button:nth-child(2)'); await frame();
      if(id==='situation') await shot('details');
      await p.click('#outcome summary'); await frame();
      ok(await p.$('#outcome[open]') && await p.$('#chapter-list[hidden]'),id+' outcome');
      await p.click('#src-btn'); await frame();
      ok(await p.$('#sources[open]'),id+' sources');
      if(id==='situation') await shot('sources');
      await p.keyboard.press('Escape');
      await p.click('.chapter-menu button:first-child'); await frame();
      await p.evaluate(()=>document.querySelectorAll('.ch > button')[1].click()); await frame();
      ok(await layout() && await p.$eval('.ch.on > button',b=>b===document.querySelectorAll('.ch > button')[1]),id+' jump on laptop');
      await shot('small-'+id);
      await p.click('.chapter-progress button');
      ok(await p.$eval('.ch.on p', x => !x.getClientRects().length), id+' list only');
      if (id==='situation') await shot('compact');
      await p.click('.chapter-progress button');
      ok(await p.$eval('.ch.on p', x => x.getClientRects().length), id+' show text');
      await p.click('#top-close'); await frame();
      await shot('map-'+id);
      await p.click('#play'); await p.click('#info-btn'); await frame();
      ok(await p.evaluate(()=>fg.state().playing && !!document.querySelector('#top.open')),id+' drawer while playing');
    }
  } finally { await browser.close(); }
})().catch(e=>{console.log('FAIL',e);process.exitCode=1;});
