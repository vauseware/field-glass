// Sample the actual hulls and men printed on the map, in screen coordinates.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
(async () => {
  const browser = await puppeteer.launch({ executablePath:exe, headless:'shell' });
  try {
    const p = await browser.newPage();
    await p.setViewport({width:1440,height:900});
    p.on('pageerror',e => ok(false,e.message));
    await p.evaluateOnNewDocument(() => {
      const proto = CanvasRenderingContext2D.prototype;
      const { fillRect, drawImage } = proto;
      proto.fillRect = function (...args) {
        if (this.canvas.id === 'map' && args[3] === innerHeight) window.sea = {};
        return fillRect.apply(this,args);
      };
      proto.drawImage = function (image,...args) {
        const kind = image.dataset?.vessel;
        if (this.canvas.id === 'map' && kind) {
          const {a,b,e,f} = this.getTransform();
          (sea[kind] ??= []).push([e,f,a,b,...args]);
        }
        return drawImage.call(this,image,...args);
      };
    });
    const shot = name => p.screenshot({path:dir+'/sea-'+name+'.png'});
    const read = () => p.evaluate(() => sea);
    async function open(link,name,...marks) {
      await p.goto('about:blank');
      await p.goto(base+'#'+link+',warp');
      await p.waitForFunction(() => window.fg && window.sea && document.querySelector('output')?.value);
      const frame = await read();
      const counts = Object.entries(frame).map(([k,v]) => k+' '+v.length).join(', ');
      ok(marks.every(k => frame[k]?.length),name+' '+counts);
      await shot(name);
    }
    await open('omaha-beach@06:28','fleet','destroyer','boat');
    const ship = await p.evaluate(() => fg.rings().find(u => u.id === 'dd_mccook'));
    await p.mouse.click(ship.x,ship.y);
    await p.waitForSelector('#card.show #card-strength:not(:empty)');
    ok(await p.evaluate(() => fg.state().selected === 'dd_mccook'),'clicking the hull selects McCook');
    await shot('mccook');
    await p.click('#card-close');
    await p.click('#play');
    await p.waitForFunction(() => fg.state().playing && sea.boat?.length);
    const before = (await read()).boat[0];
    await new Promise(r => setTimeout(r,750));
    await p.click('#play');
    const paused = await read();
    ok(paused.boat[0][1] > before[1], 'boats approach the sand from y='+before[1]+' to '+paused.boat[0][1]);
    await new Promise(r => setTimeout(r,350));
    ok(JSON.stringify(paused) === JSON.stringify(await read()), 'pause holds the landing');
    await shot('paused');
    const seek = async t => {
      await p.$eval('#scrub',(el,t) => { el.value=t; el.dispatchEvent(new Event('input')); },t);
      await p.waitForFunction(t => fg.state().t === t,{},t);
    };
    const touchdown = 6*3600+31*60;
    await seek(touchdown+30);
    await p.waitForFunction(() => sea.ashore?.length);
    const beach = await read();
    ok(beach.boat.length && beach.ashore.length && beach.wader?.length,
      beach.wader?.length+' groups wading and '+beach.ashore.length+' dry at 06:31:30');
    await shot('unload');
    await seek(touchdown+59);
    await p.waitForFunction(() => !sea.wader && sea.ashore?.length);
    ok((await read()).ashore.length > beach.ashore.length,'the men clear the shallows before the signs take over');
    await shot('clear');
    await seek(touchdown+60);
    await p.waitForFunction(() => !sea.ashore);
    ok(await p.evaluate(() => fg.rings().some(u => u.id === 'f116')), 'the company sign remains at 06:32');
    await shot('formed');
    await seek(touchdown+30);
    await p.waitForFunction(() => sea.ashore?.length);
    ok((await read()).ashore.length === beach.ashore.length, 'seeking back restores the sections');
    await open('tarawa@1943-11-20T09:15','reef','boat','lvt','ashore','wader');
    await p.click('#legend-label');
    ok(await p.$eval('#legend-list', el => ['Landing boat','Tracked landing vehicle','Ship'].every(s => el.textContent.includes(s))), 'Legend explains both craft and ships');
    await shot('legend');
    await p.keyboard.press('Escape');
    const z = await p.evaluate(() => fg.state().cam.zoom);
    await p.mouse.move(766,514);
    for (let i=0; i<5; i++) await p.mouse.wheel({deltaY:-190});
    await p.mouse.move(20,20);
    await p.waitForFunction(z => fg.state().cam.zoom > 2*z,{},z);
    ok((await read()).ashore.length > 0,'sections stay visible on zoom');
    await shot('sand');
    await open('iwo-jima@1945-02-19T08:59','approach','lvt');
    await open('iwo-jima@1945-02-19T09:10','rally','lvt','ashore');
    await open('fort-fisher@1865-01-13T09:00','ironclads','steam','monitor','twin');
    await open('bunker-hill@1775-06-17T13:00','sails','sail');
  } finally { await browser.close(); }
})().catch(e => { console.error('FAIL',e); process.exitCode=1; });
