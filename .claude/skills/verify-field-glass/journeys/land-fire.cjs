// Watch the map canvas. A displaced sign must never be the source of fire.
const puppeteer = require('puppeteer-core');
const [exe,base,dir] = process.argv.slice(2);
const ok = (c,m) => console.log((c?'PASS ':'FAIL ')+m);
(async () => {
  const browser = await puppeteer.launch({executablePath:exe,headless:'shell'});
  try {
    const p = await browser.newPage();
    await p.setViewport({width:1440,height:900});
    const motion = value => p.emulateMediaFeatures([{name:'prefers-reduced-motion',value}]);
    await motion('no-preference');
    p.on('pageerror',e=>ok(false,e.message));
    await p.evaluateOnNewDocument(()=>{
      const proto=CanvasRenderingContext2D.prototype, {fillRect,drawImage}=proto;
      proto.fillRect=function(...args) {
        if (this.canvas.id==='map' && args[3]===innerHeight) window.field={};
        return fillRect.apply(this,args);
      };
      proto.drawImage=function(image,...args) {
        const kind=image.dataset?.fieldFire;
        if (this.canvas.id==='map' && kind) {
          const pt=this.getTransform().transformPoint({x:args[0]+args[2]/2,y:args[1]+args[3]/2});
          (field[kind] ??= []).push([pt.x,pt.y,args[2]]);
        }
        return drawImage.call(this,image,...args);
      };
    });
    const read=()=>p.evaluate(()=>field);
    const shot=name=>p.screenshot({path:dir+'/fire-'+name+'.png'});
    async function open(link,name,...marks) {
      await p.goto('about:blank');
      await p.goto(base+'#'+link+',warp');
      await p.waitForFunction(()=>window.field && document.querySelector('output')?.value);
      const frame=await read();
      ok(marks.every(k=>frame[k]?.length),name+' shows '+Object.keys(frame).join(', '));
      await shot(name);
    }
    async function bars(...ids) {
      const lit=await p.evaluate(ids=>ids.filter(id=>{
        const u=fg.rings().find(u=>u.id===id);
        const sign=u.callout || u;
        return field.firing?.some(([x,y])=>Math.abs(x-sign.x)<1 && y>sign.y && y-sign.y<=12);
      }),ids);
      ok(lit.length===ids.length,'firing bars on '+lit.join(', '));
    }
    async function card(link,id,kind) {
      await open(link+',select='+id,'card-'+id);
      await p.waitForSelector('#card:not([hidden])');
      const swatch=await p.$eval('#card-swatch',c=>[c.dataset.ordnance,c.clientWidth]);
      const sign=await p.evaluate(id=>fg.rings().find(u=>u.id===id),id);
      ok(swatch[0]===kind && swatch[1]>50 && sign.width===22 && !sign.callout,
        id+' keeps its original sign and shows '+kind+' on the card');
    }
    const desert='sidi-bou-zid@1943-02-14T10:05';
    await open(desert,'armour','firing','flash','powder','shell');
    await bars('h1ar','tigers','a91','pg69');
    const first=await read();
    const source=await p.evaluate(()=>fg.rings().find(u=>u.id==='h1ar'));
    const dist=([x,y])=>Math.hypot(x-source.x,y-source.y);
    ok(first.flash.some(pt=>dist(pt)<source.r+8),'the first flash comes from H Company');
    await p.click('#play');
    await p.waitForFunction(prev=>JSON.stringify(field.firing)!==prev,{},JSON.stringify(first.firing));
    ok(true,'the gold bars pulse during play');
    await p.waitForFunction(()=>field.impact?.length && field.smoke?.length);
    await shot('burst');
    await p.click('#play');
    const frozen=await read();
    await new Promise(r=>setTimeout(r,500));
    ok(JSON.stringify(frozen)===JSON.stringify(await read()),'pause holds the fire');
    await shot('pause');
    await p.$eval('#scrub',el=>{
      el.value=Date.parse('1943-02-14T04:00Z')/1000;
      el.dispatchEvent(new Event('input'));
    });
    await p.waitForFunction(()=>!field.flash && !field.shell && !field.powder && !field.smoke && !field.firing);
    ok(true,'a seek back before the action clears the bursts');
    await shot('quiet');
    await open('new-orleans@1815-01-01T09:20','duel','firing','flash','shell');
    await card(desert,'tigers','heavy');
    await card('amiens@10:40','grgun','rail');
    await card('yorktown@1781-10-16T15:00','amgrand','siege');
    await open('bunker-hill@1775-06-17T16:11','ranks','volley','wisp');
    await bars('prescott','gridley');
    await p.click('#legend-label');
    ok(await p.$eval('#legend-list',el=>el.textContent.includes('the bar flashes gold')),'Legend explains the flashes');
    await shot('legend');
    await open('thames@16:07','mounted','wisp');
    await bars('b41lt','itec','iosh','umr1','umr2','utr2');
    await p.click('#play');
    await p.waitForFunction(()=>field.carbine?.length);
    const riders=await p.evaluate(()=>fg.rings().filter(u=>u.id==='umr1' || u.id==='umr2'));
    const mounted=await read();
    ok(mounted.carbine.some(([x,y])=>riders.some(u=>Math.hypot(x-u.x,y-u.y)<35)),'flash beside the mounted volunteers');
    await shot('carbine');
    await motion('reduce');
    await open('new-orleans@1815-01-01T09:20','still','shell');
    await p.click('#play');
    await p.waitForFunction(()=>fg.state().playing);
    const still=await read();
    await new Promise(r=>setTimeout(r,500));
    const held=await read();
    ok(JSON.stringify(still.shell)===JSON.stringify(held.shell) && JSON.stringify(still.firing)===JSON.stringify(held.firing),
      'reduced motion holds the shots and firing bars while the clock runs');
    await shot('reduce');
  } finally {await browser.close();}
})().catch(e=>{console.log('FAIL',e);process.exit(1);});
