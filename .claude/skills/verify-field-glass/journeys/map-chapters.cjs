// The five sheets, one per war: the read-only rate, the chapter list, Details and Sources in the margin, elevation at
// the centre and the pointer, the legend, pan, zoom, fit, full screen, the outcome link and an old ?theme= link.
// Run: bash fg.sh drive <dir> journeys/map-chapters.cjs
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
    const { terrainGrid } = await import('../../../../sim.js');
    const p = await browser.newPage();
    await p.evaluateOnNewDocument(() => {
      if (location.protocol !== 'http:') return;
      localStorage.setItem('fieldglass.titles', 'off');
      localStorage.setItem('fieldglass.captions', 'off');
    });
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
        ![...document.querySelectorAll('#keys-list kbd')].some(k => ['T','C'].includes(k.textContent)) &&
        document.querySelector('#clock-box output').value.endsWith('×')), id+' read-only rate and automatic time-lapse');
      const layout = () => p.evaluate(() => {
        const $ = s=>document.querySelector(s), box=s=>$(s).getBoundingClientRect();
        const top = $('#top'), active = box('.ch.on > button'), list = box('#chapter-list');
        const header = ['#clock small', '#clock .sky', '#clock .time', '#clock-box output', '#follow'].map(box);
        return top.clientWidth >= top.scrollWidth && top.clientHeight >= top.scrollHeight &&
          box('#clock-box').bottom <= top.getBoundingClientRect().top &&
          header.every((r,i) => r.width>0 && (!i || header[i-1].right<r.left) && r.right<=box('#clock-box').right) &&
          active.top >= list.top-1 && active.bottom <= list.bottom+1 && box('.chapter-menu').bottom <= list.top &&
          $('#chapter-list').clientWidth >= $('#chapter-list').scrollWidth;
      });
      await shot('index-'+id);
      ok(await layout(),id+' current chapter and clock in view');
      await p.setViewport({width:1280,height:700});
      await frame();
      ok(await p.evaluate(() => document.querySelector('#clock-box #follow:checked') &&
        !document.querySelector('#settings :is(#follow,#titles,#captions)')), id+' Follow on the clock, no sidebar text switches');
      await p.click('#follow');
      ok(await p.evaluate(() => !fg.state().follow), id+' switch turns Follow off');
      await shot('manual-'+id);
      await p.keyboard.press('f');
      ok(await p.evaluate(() => fg.state().follow), id+' F restores Follow with switch focused');
      await p.click('.chapter-menu button:nth-child(2)'); await frame();
      ok(await p.$eval('#hint', el=>el.textContent.includes('elevation') && !el.textContent.includes('I key')),id+' sheet controls in Details');
      if(id==='situation') await shot('details');
      ok(await p.evaluate(() => document.querySelector('#chapter-list').hidden &&
        !document.querySelector('details#outcome,#outcome summary') &&
        ['#out-result','#out-body p'].every(s => document.querySelector(s)?.offsetHeight > 0)), id+' Details shows outcome and losses');
      await p.click('#src-btn'); await frame();
      ok(await p.$eval('#top.open #sources', el => {
        const $ = s => document.querySelector(s), box = el.getBoundingClientRect();
        return $('#src-btn').getAttribute('aria-pressed') === 'true' && !document.querySelector('dialog[open]') &&
          $('#battle-notes').hidden && $('#chapter-list').hidden && $('.chapter-progress').hidden &&
          box.top >= $('.chapter-menu').getBoundingClientRect().bottom && box.bottom <= $('#bar').getBoundingClientRect().top &&
          el.clientHeight > 0 && el.scrollWidth <= el.clientWidth && el.scrollHeight > el.clientHeight &&
          document.elementFromPoint(900,320).id === 'map';
      }),id+' Sources scrolls inside the sidebar and leaves the map accessible');
      await shot('sources-'+id);
      await p.hover('#sources'); await p.mouse.wheel({deltaY:400});
      await p.waitForFunction(()=>document.querySelector('#sources').scrollTop > 0);
      ok(await p.evaluate(()=>fg.state().follow && !document.querySelector('#top').scrollTop),id+' scrolling Sources leaves Follow on and the menu fixed');
      await p.keyboard.press('Tab');
      ok(await p.$eval('#sources', el=>el===document.activeElement),id+' Tab reaches the source list');
      await p.keyboard.press('End');
      await p.waitForFunction(()=>{
        const el = document.querySelector('#sources');
        return el.scrollTop + el.clientHeight >= el.scrollHeight - 1;
      }, {timeout:3000});
      ok(await p.$eval('#sources', el=>el.scrollTop > 0),id+' End reaches the last credit');
      await p.click('.chapter-menu button:first-child'); await frame();
      ok(await p.$eval('#sources', el=>el.hidden),id+' Chapters replaces Sources');
      await p.evaluate(()=>document.querySelectorAll('.ch > button')[1].click()); await frame();
      ok(await layout() && await p.$eval('.ch.on > button',b=>b===document.querySelectorAll('.ch > button')[1]),id+' jump on laptop');
      await shot('small-'+id);
      await p.click('.chapter-progress button');
      ok(await p.$eval('.ch.on p', x => !x.getClientRects().length), id+' list only');
      if (id==='situation') await shot('compact');
      await p.click('.chapter-progress button');
      ok(await p.$eval('.ch.on p', x => x.getClientRects().length), id+' show text');
      await p.click('#top-close'); await frame();
      ok(await p.evaluate(() => ['#cap-title','#cap-text'].every(sel =>
        document.querySelector(sel).checkVisibility({visibilityProperty:true}))), id+' sidebar ignores animated text preferences');
      const battle = link.split('@')[0];
      const data = async file => (await fetch(base+'battles/'+battle+'/'+file+'.json')).json();
      const grid = terrainGrid(await data('terrain'), (await data('battle')).extent);
      const read = () => p.$eval('.guide em', el => el.textContent);
      const height = (x,y) => Math.round(grid.sample(grid.Z,x,y))+' m';
      const centre = await read();
      ok(centre.includes('Map centre') && centre.endsWith(' '+height(0,0)), id+' '+centre);
      const { cam } = await p.evaluate(()=>fg.state());
      await p.mouse.move(1040,205); await frame();
      const at = await read(), expected = height(cam.x + (1040-640)/cam.zoom, cam.y - (205-350)/cam.zoom);
      ok(at.includes('Pointer') && at.endsWith(' '+expected) && await p.$eval('.guide canvas', c=>c.offsetHeight>0),
        id+' '+at+' against terrain '+expected);
      await shot('map-'+id);
      await p.mouse.move(40,80); await frame();
      ok(await read()===centre, id+' returns to centre');
      ok(await p.evaluate(()=>document.querySelector('#bar').lastElementChild.id === 'fullscreen-btn' &&
        !!document.querySelector('#fullscreen-btn').offsetWidth === document.fullscreenEnabled),id+' the bar ends at Full screen');
      if (id==='situation') {
        await p.keyboard.press('l'); await frame();
        ok(await p.$eval('#legend-dlg', el=>el.open && el.textContent.includes('Tight spacing') &&
          el.textContent.includes('West–east section')), 'legend explains contours and the profile');
        await shot('legend');
        await p.keyboard.press('Escape');
        await p.mouse.move(850,265); await p.mouse.wheel({deltaY:-600});
        await p.waitForFunction(()=>!fg.state().follow);
        const zoomed = await p.evaluate(()=>fg.state().cam);
        await p.mouse.down(); await p.mouse.move(930,300,{steps:6}); await p.mouse.up(); await frame();
        const moved = await p.evaluate(()=>fg.state().cam);
        ok(zoomed.zoom>cam.zoom && moved.x!==zoomed.x && (await read()).endsWith(' '+height(
          moved.x+(930-640)/moved.zoom,moved.y-(300-350)/moved.zoom)), 'profile tracks pan and zoom');
        await p.keyboard.press('f'); await frame();
        ok(await p.evaluate(z=>fg.state().follow && Math.abs(fg.state().cam.zoom-z)<1e-9,cam.zoom), 'F restores the chapter framing');
        if (await p.evaluate(()=>document.fullscreenEnabled)) {
          for (const full of [true,false]) {
            await p.click('#fullscreen-btn');
            await p.waitForFunction(on=>!!document.fullscreenElement===on,{timeout:4000},full);
            ok(await p.evaluate(()=>fg.state().clear.l>0 && document.querySelector('#caption').getClientRects().length>0),
              'account stays visible with fullscreen '+full);
          }
        }
      }
      await p.click('#play'); await p.click('#info-btn'); await frame();
      ok(await p.evaluate(()=>fg.state().playing && !!document.querySelector('#top.open')),id+' drawer while playing');
    }
    await p.goto(base+'#trenton-princeton@1776-12-26T08:15,warp,outcome');
    await p.waitForSelector('#battle-notes #out-body p', {visible:true});
    ok(await p.$eval('#outcome', el=>el===document.activeElement), 'outcome link opens Details at the result');
    await shot('trenton-details');
    await p.click('.chapter-menu button:first-child'); await frame();
    const state = () => p.evaluate(()=>fg.state());
    const trenton = await state();
    ok(await p.$('#clock .sky .cloud'), 'Trenton weather interval shows a cloud');
    const inFrame = ({cam,clear}, x,y) => {
      const px=640+(x-cam.x)*cam.zoom, py=350+(cam.y-y)*cam.zoom;
      return px>clear.l+15 && px<clear.r-15 && py>15 && py<clear.b-15;
    };
    const whole = (trenton.clear.b-44)/22000;
    ok(trenton.follow && trenton.cam.zoom>5*whole && inFrame(trenton,-700,-6500), 'close on Trenton');
    await shot('trenton');
    await p.mouse.move(840,320);
    await p.mouse.wheel({deltaY:12000});
    await p.waitForFunction(()=>!fg.state().follow);
    const manual = await state();
    ok(manual.cam.zoom>trenton.cam.zoom*.7 && manual.cam.zoom<trenton.cam.zoom, 'one wheel burst makes a bounded change');
    for (let i=0;i<8;i++) await p.mouse.wheel({deltaY:-12000});
    await frame();
    ok(Math.abs((await state()).cam.zoom/whole-10)<1e-6, 'repeated wheel bursts stop at 10×');
    await shot('zoom-limit');
    const chapters = await p.$$('.ch > button');
    await chapters[18].click(); await frame();
    const mill = await state();
    ok(mill.follow && mill.cam.zoom>4*whole && inFrame(mill,6150,5550), "chapter click follows Worth's Mill");
    await shot('worths-mill');
    await chapters[19].click(); await frame();
    const orchard = await state();
    ok(await p.$eval('#clock .sky', el=>el.getAttribute('aria-label')==='Day' && !el.querySelector('.cloud')), 'daylight at the orchard');
    ok(orchard.cam.zoom>mill.cam.zoom && inFrame(orchard,7250,5300) && inFrame(orchard,6150,5550), 'closer on the orchard with the mill in view');
    await shot('princeton-orchard');
    await p.goto('about:blank');
    await p.goto(base+'#trenton-princeton@1777-01-03T08:09:59');
    await p.waitForFunction(()=>window.fg && document.querySelector('output')?.value);
    const before = await state();
    await p.click('#play');
    await p.waitForFunction(z=>fg.state().cam.zoom>z*.99,{timeout:8000},orchard.cam.zoom);
    const followed = await state();
    ok(before.cam.zoom<orchard.cam.zoom*.8 && followed.playing && followed.t>=orchard.t &&
      inFrame(followed,7250,5300), 'playback follows the action into the orchard');
    await shot('orchard-replay');
    await p.goto(base+'?study=a#cowpens@07:00,warp');
    await p.waitForFunction(()=>window.fg && document.querySelector('.guide em')?.textContent);
    ok(await p.$eval('#clock .sky', el=>el.getAttribute('aria-label')==='Night'), 'moon before sunrise at Cowpens');
    await p.goto('about:blank');
    await p.goto(base+'?theme=revolution#cowpens@07:30,warp');
    await p.waitForFunction(()=>window.fg && document.querySelector('.guide em')?.textContent);
    ok(await p.evaluate(()=>fg.state().t===7.5*3600 && fg.state().clear.l>0 && document.body.dataset.study==='folio'),
      'an old ?theme= link opens the war\'s sheet at its time');
    await p.evaluateOnNewDocument(() => {
      window.labels = new Set();
      const proto = CanvasRenderingContext2D.prototype, draw = proto.fillText;
      proto.fillText = function(text, ...args) {
        window.labels.add(text);
        return draw.call(this, text, ...args);
      };
    });
    await p.goto('about:blank');
    await p.goto(base+'#long-island,warp');
    await p.waitForFunction(()=>window.fg && [...labels].some(s=>s.startsWith('≈ ')), {timeout:8000});
    ok(await p.evaluate(()=>![...labels].some(s=>/about here/i.test(s))), 'Long Island marks estimated places with ≈');
  } finally { await browser.close(); }
})().catch(e=>{console.log('FAIL',e);process.exitCode=1;});
