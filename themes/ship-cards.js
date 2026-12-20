// The map uses shipKind for the plan view. The card can show finer
// differences in rig, armour, bridge height and armament.
import { isShip } from '../sound.js';

// The earlier batteries count crewmen. Use the ship's name, not the
// unit type, to recognise them. Use the full name even on a short map.
const gleaves = {
  // Gleaves class at Omaha
  emmons:457, carmick:493, doyle:494, mccook:496, frankford:497, baldwin:624, harding:625,
};
const fletcher = {
  // Fletcher class at Tarawa
  ringgold:500, schroeder:501, sigsbee:502, dashiell:659,
};

export function shipKit(u,war) {
  if (!isShip(u)) return null;
  // A later clause may name another vessel firing alongside this one.
  const name=(u.name || '').split(/[,:]/,1)[0];
  const royal=u.side==='british';
  const profile=(model,label,number)=>({model,label,number,war,royal});
  if (/floating batter/i.test(name)) return profile('battery','Floating battery');
  if (war==='revolution' || war==='war-of-1812') {
    if (/Somerset|ship of the line/i.test(name)) return profile('third-rate','Third-rate ship of the line');
    if (/^HMS (Lively|Glasgow)\b/i.test(name)) return profile('sixth-rate','Sixth-rate post ship');
    if (/transport/i.test(name)) return profile('merchant','Armed transport');
    if (/schooner/i.test(name)) return profile('schooner','Schooner');
    return profile('sloop','Sloop of war');
  }
  if (war==='civil-war') {
    if (/timber[- ]?clad|side[- ]wheel/i.test(u.name)) return profile('timberclad','Timberclad gunboat');
    if (/New Ironsides/i.test(name)) return profile('ironsides','Broadside ironclad');
    if (/Monadnock/i.test(name)) return profile('miantonomoh','Miantonomoh-class monitor');
    if (/Canonicus|Mahopac|Saugus/i.test(name)) return profile('canonicus','Canonicus-class monitor');
    if (/sloop/i.test(u.name)) return profile('steam-sloop','Steam sloop');
    return profile('gunboat','Gunboat');
  }
  const ship=name.replace(/^USS /i,'').split(' ')[0].toLowerCase();
  if (Object.hasOwn(gleaves,ship)) return profile('gleaves','Gleaves-class destroyer',gleaves[ship]);
  if (Object.hasOwn(fletcher,ship)) return profile('fletcher','Fletcher-class destroyer',fletcher[ship]);
  if (/LST-779/i.test(name)) return profile('lst-542','LST-542 class',779);
  if (/Doyen/i.test(name)) return profile('doyen','Doyen-class attack transport');
  if (/transport/i.test(u.name)) return profile('transport','Transport');
  if (/\bLST\b/i.test(name)) return profile('lst','Tank landing ship');
  return profile('destroyer','Destroyer');
}

// Original broadside drawings in a 224 by 140 frame. Each bow points
// to the right. Leave room at the bow for a flash at the muzzle.
const ink='#1b252d', blue='#244469', cream='#fff2cc', gold='#e4ae55';
const wood='#8c4b2a', red='#b63227', iron='#41484a', grey='#788c91', steel='#384b59';
const light='#fff7cd87', shade='#14172662', canvas='#e6c996';

export function shipCard(g,k,state) {
  const {model,war,royal,number}=k;
  const firing=state==='firing' || state==='skirmish';
  const sail=war==='revolution' || war==='war-of-1812';
  const civil=war==='civil-war';
  g.save();
  g.lineCap=g.lineJoin='round';
  function path(d,c,line=ink,w=2.2) {
    const p=new Path2D(d);
    if (c) {g.fillStyle=c;g.fill(p);}
    if (line) {g.strokeStyle=line;g.lineWidth=w;g.stroke(p);}
  }
  const pen=(d,c=ink,w=1.6)=>path(d,null,c,w);
  const paint=(d,c)=>path(d,c,null);
  function line(x,y,X,Y,c=ink,w=1.6) {
    g.beginPath(); g.moveTo(x,y); g.lineTo(X,Y);
    g.lineWidth=w; g.strokeStyle=c; g.stroke();
  }
  function dot(x,y,r,c) {
    g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fillStyle=c;g.fill();
  }
  function block(x,y,w,h,c,edge=ink) {
    g.fillStyle=c;g.fillRect(x,y,w,h);
    if (edge) {g.lineWidth=1.9;g.strokeStyle=edge;g.strokeRect(x,y,w,h);}
  }
  function wash(c,x,y,w,h) {
    const grad=g.createLinearGradient(x,y,x+w,y+h);
    grad.addColorStop(0,cream);grad.addColorStop(.26,c);
    grad.addColorStop(.65,c);grad.addColorStop(1,ink);
    return grad;
  }
  function windows(x,y,n,step,c=ink,w=4,h=4) {
    for (let i=0;i<n;i++) block(x+i*step,y,w,h,c,null);
  }
  function water(y) {
    g.save();g.translate(0,y);
    paint('M3 1Q35 -5 86 -2L190 -3L221 0L189 4L205 6L162 7L174 10L48 10L59 7L11 5L33 3Z','#608e94ab');
    pen('M15 0H206M39 4H87M120 4H177','#27485a',2.4);
    pen('M9 2L25 -1L37 2L48 0M87 5H108M167 2L187 -2L196 1L212 -3',cream,2.5);
    pen('M29 11H49M75 13H117M141 11H159M179 10H195','#487887',1.6);
    g.restore();
  }
  function ensign(x,y,foot) {
    line(x,foot,x,y-2,ink,2);
    g.save();g.translate(x,y);
    const flag='M0 0Q-7 -3 -15 0T-30 0V17Q-23 20 -15 17T0 17Z';
    path(flag,royal?red:cream,ink,1.5);
    g.clip(new Path2D(flag));
    if (!royal) {
      const stripes=war==='war-of-1812'?15:13;
      for (let i=0;i<stripes;i+=2) {
        g.save();g.translate(0,(i+.5)*17/stripes);
        pen('M0 0Q-7 -3 -15 0T-30 0',red,17/stripes);
        g.restore();
      }
    }
    block(-15,-3,16,12,blue,null);
    if (royal) {
      // The British canton predates the addition of St Patrick's saltire.
      pen('M-15 -1L0 9M-15 9L0 -1M-8 -2V9M-16 4H0',cream,2.8);
      pen('M-8 -2V9M-16 4H0',red,1.6);
    } else {
      const rows=war==='war-of-1812'?3:4;
      for (let i=0;i<rows;i++) for (let j=0;j<5;j++) dot(-13+2.8*j,1+i*8/rows,.8,cream);
    }
    g.restore();
  }
  function flash(x,y,scale=1) {
    if (!firing) return;
    g.save();g.translate(x,y);g.scale(scale,scale);
    for (const [a,b,r] of [[12,-6,8],[19,-12,7],[12,-16,5]]) dot(a,b,r,'#90857375');
    path('M0 0L9 -10L8 -4L21 -7L13 0L21 5L9 4L10 10Z','#ffbd32','#a74318',1.8);
    paint('M0 0L10 -4L7 0L13 2Z',cream);
    g.restore();
  }
  function sailors(x,y,n) {
    for (let i=0;i<n;i++,x+=8) {
      line(x,y,x,y-6,ink,4);
      dot(x,y-8,2.4,'#bc8050');
      line(x-2,y-10,x+2,y-10,sail?ink:cream,2.4);
    }
  }

  // A topsail bellies to the right. Taut stays and the slacker foot
  // give the rig its shape even when the card is only 80 pixels tall.
  function square(x,y,w,h) {
    g.save();g.translate(x,y);g.scale(w/44,h/23);
    path('M-20 0H19Q16 11 23 22Q3 17 -23 23Q-17 14 -20 0Z',wash(canvas,-22,0,45,12),ink,1.6);
    paint('M-18 2H6Q-2 8 -2 17L-19 20Q-15 12 -18 2Z',light);
    pen('M-10 2Q-8 9 -11 18M5 2Q5 9 9 18','#91704e',1.1);
    pen('M-24 0H24',ink,2.6);
    g.restore();
  }
  function mast(x,y,deck,size,furled=false) {
    line(x,deck,x,y,ink,3);
    line(x-1,deck,x-1,y+24,gold,1.1);
    line(x-18,deck,x,y+14,ink,1.4);
    line(x+15,deck,x,y+14,ink,1.4);
    for (const dir of [-1,1]) line(x+dir*9,deck,x,y+26,wood,1);
    line(x-8,y+25,x+8,y+25,ink,4);
    if (furled) {
      for (const d of [10,26,42]) {
        const w=size*(10+d*.26);
        line(x-w,y+d,x+w,y+d,ink,3);
        line(x-w+2,y+d+2,x+w-3,y+d+2,canvas,1.8);
      }
    } else {
      square(x,y+6,32*size,18*size);
      square(x,y+10+16*size,43*size,25*size);
      if (deck-y>72) square(x,y+14+39*size,47*size,26*size);
    }
  }
  function rig() {
    const big=model==='third-rate', merchant=model==='merchant';
    const small=model==='sloop', schooner=model==='schooner';
    const deck=big?85:94;
    pen('M156 98L215 68',ink,3.6);
    pen('M168 96L213 67',gold,1.6);
    if (schooner) {
      pen('M30 91L78 10L151 27L215 67M86 97L78 10M157 96L151 27',ink,2.5);
      path('M81 81L19 86Q29 61 25 42L76 20Z',wash(canvas,22,39,74,9));
      path('M151 82L96 88Q107 65 99 52L149 32Z',wash(canvas,97,51,69,17));
      pen('M16 86L84 81M22 42L77 19M93 88L154 82M98 52L150 31',wood,2.7);
      pen('M35 47Q42 59 35 79M61 31L67 77M112 52L114 81M134 42L139 77','#a2855c',1.3);
      path('M156 35L208 67L163 86Z',cream,ink,1.6);
      ensign(47,20,85);
    } else {
      const top=small?17:6;
      pen('M23 91L56 28L106 '+top+'L156 22L215 68M44 92L106 '+top+'L166 97M94 99L156 22L192 88',ink,1.4);
      path('M160 29L209 68L183 80Z',wash(canvas,170,45,52,18),ink,1.6);
      mast(56,28,deck,small?.65:.79,merchant);
      mast(106,top,deck,small?.83:1,merchant);
      mast(156,22,deck,small?.74:.87,merchant);
      path('M106 '+top+'q-12 -5 -28 1l13 2l-4 4l19 -2Z',red,ink,1);
      ensign(36,43,deck);
    }
    sailors(119,deck+2,3);
    const belt=royal?gold:cream;
    path(big?'M16 76L49 78L58 85H151L158 81H193L184 104L165 119H46L24 106Z':
      'M16 85L57 89L68 95H151L162 90L193 88L177 109L154 119H48L25 108Z',wash(wood,0,deck-7,0,42));
    pen('M25 99Q87 110 182 98',ink,10);
    pen('M26 99Q87 110 182 98',belt,6);
    if (big) {
      pen('M22 86Q80 96 186 86',ink,9);
      pen('M22 86Q80 96 186 86',belt,6);
    }
    const ports=big?14:merchant?6:schooner?7:small?8:10;
    for (let i=0;i<ports;i++) {
      const t=i/(ports-1), x=38+t*132, y=99+Math.sin(t*Math.PI)*4;
      block(x,y-2,6,5,ink,null);
      if (big) block(x-3,y-14,6,5,ink,null);
    }
    pen('M37 109Q88 119 172 109',ink,3.4);
    windows(24,big?78:88,4,6,cream,3,4);
    pen('M21 83L28 106M31 108L42 115',gold,2);
    line(177,99,190,96,ink,3.6);flash(190,96);
    broadside(103);
    water(119);
  }
  function broadside(y) {
    if (firing) {
      g.save();g.translate(0,y-103);
      for (const x of [53,98,141]) {
        dot(x,104,9,'#c9b79cc7');dot(x+4,98,7,'#dfd5bfbf');
        dot(x,103,5,'#d86923');dot(x,103,3,cream);
      }
      g.restore();
    }
  }

  function battery() {
    ensign(48,35,94);
    sailors(69,84,4);
    path('M22 79H61V70L103 66V87L151 88L161 72L181 78V102H31Z',wash(wood,0,65,0,49));
    pen('M27 86H174M32 95H174',gold,3);
    windows(37,89,10,13,ink,5,4);
    pen('M48 78L52 99M97 72V100M158 83V101',ink,4);
    path('M110 86L118 73H148L158 86Z',wood);
    pen('M115 66L188 58',ink,13);pen('M115 65L187 57',iron,8);
    pen('M118 62L184 55',light,2);pen('M186 52L188 64',ink,4);
    dot(125,78,8,ink);dot(125,78,5,wood);
    flash(190,58);water(102);
  }

  function smoke(x,y) {
    // Soft puffs trail aft from the funnels.
    for (const [a,b,r] of [[-2,-5,5],[-10,-10,8],[-21,-14,9],[-32,-14,7],[-41,-17,5]]) {
      dot(x+a,y+b,r,'#514b442e');
    }
  }
  function funnel(x,y,deck,w=13,colour=steel) {
    smoke(x,y);
    block(x-w/2,y,w,deck-y,wash(colour,x-w*.7,0,w*1.3,0));
    block(x-w/2-1,y-2,w+2,5,ink);
    line(x-w/2,y+9,x+w/2,y+9,ink,2);
    line(x-w/2+3,y+4,x-w/2+3,deck-2,light,1.4);
  }
  function turret(x,y,w,h,aft=false) {
    g.save();g.translate(x,y);
    if (aft) {g.translate(w,0);g.scale(-1,1);}
    for (let i=0;i<2;i++) {
      const v=-h*.62+i*6;
      line(w-4,v,w+24,v-4,ink,5.8);
      line(w-4,v-1,w+24,v-5,grey,2.3);
      if (!i) flash(w+25,v-4,aft?.64:.86);
    }
    block(0,-h,w,h,wash(steel,-6,0,w+6,0));
    line(-1,-h,w+1,-h,ink,4);
    block(w*.28,-h-9,w*.45,8,iron);
    windows(w*.35,-h-7,3,5,cream,2,2);
    windows(4,-4,7,(w-8)/6,light,1.8,1.8);
    line(6,-h+2,6,-3,light,1.3);
    line(w-7,-h+2,w-7,-2,ink,2);
    g.restore();
  }
  function monitor() {
    const twin=model==='miantonomoh';
    pen(twin?'M31 87L83 29L184 86M67 86L118 38L188 84':'M31 88L63 32L171 88',ink,1.4);
    ensign(35,51,89);
    if (twin) {
      line(83,27,83,84,ink,2.4);
      funnel(97,42,88,14);funnel(115,42,88,14);
      turret(44,89,39,23,true);turret(128,89,39,23);
    } else {
      line(63,31,63,88,ink,2.6);
      funnel(81,35,89,18);
      turret(112,89,50,28);
      sailors(91,88,2);
    }
    path('M9 88H209L198 102H26Z',wash(steel,0,86,0,22));
    pen('M16 91H202',grey,2.5);
    windows(26,95,19,9,light,2,2);
    water(102);
  }
  function timberclad() {
    ensign(38,43,94);
    pen('M34 83L98 30L172 79M72 81L115 31L184 81',ink,1.2);
    funnel(100,27,77,11);funnel(116,27,77,11);
    path('M16 91L29 57H85L96 68H170L189 90Z',wash('#966645',0,54,0,42));
    path('M19 91H194L176 111H39Z',wash(wood,0,91,0,24));
    block(124,47,26,20,'#b69b74');
    block(121,45,32,4,ink);
    windows(128,51,3,7,ink,4,9);
    pen('M28 61H84M24 73H172M31 97H187',cream,2.4);
    windows(27,78,11,14,ink,8,7);
    for (const x of [41,56,118,134,148,162]) line(x,72,x,91,ink,1.5);
    // The curved guard sits over a paddle wheel.
    g.save();g.translate(75,95);
    path('M-29 2V-6A29 29 0 0 1 29 -6V2Z',wash(wood,0,-37,0,42));
    for (let i=0;i<11;i++) {
      const a=Math.PI*(i/10);
      line(0,-2,25*Math.cos(a),-25*Math.sin(a)-3,gold,1.8);
    }
    pen('M-26 -3A26 27 0 0 1 26 -3',ink,3);
    dot(0,-3,7,ink);dot(0,-3,3,grey);
    g.restore();
    line(174,81,193,79,ink,6);
    flash(194,79);water(110);
  }
  function steamer() {
    const armoured=model==='ironsides', sloop=model==='steam-sloop';
    const deck=armoured?79:88;
    if (armoured) {
      pen('M43 81L68 33L111 47L155 28L194 81M68 33V83M155 28V84',ink,1.8);
      pen('M54 41H81M139 36H170',steel,3);
    } else {
      pen('M31 87L55 29L119 15L163 28L209 68M165 90L211 68',ink,2);
      mast(55,29,deck,.82,true);
      if (sloop) mast(119,15,deck,1,true);
      mast(163,28,deck,.86,true);
    }
    funnel(armoured?106:91,armoured?39:42,deck,armoured?20:14);
    ensign(36,53,deck+5);
    sailors(126,deck,3);
    if (armoured) {
      path('M16 90L35 77H175L203 91L185 111H33Z',wash(steel,0,74,0,47));
      pen('M22 91H198M33 104H189',ink,3);
      for (let x=40;x<184;x+=18) line(x,80,x,103,ink,1.4);
      windows(43,86,8,18,ink,11,10);
      windows(43,86,8,18,grey,10,3);
    } else {
      path('M12 80L46 84L56 90H160L167 84L198 82L177 108L150 114H36Z',wash(steel,0,76,0,42));
      pen('M27 92Q91 102 189 92',cream,7);
      windows(38,93,sloop?12:6,sloop?12:24,ink,7,7);
      pen('M39 108H171',wood,4);
    }
    if (armoured) broadside(91);
    else {
      line(172,87,194,84,ink,5);
      flash(195,84);
    }
    water(111);
  }

  function bridge(x,y,w,deck) {
    block(x,y,w,deck-y,wash(grey,x-4,y,w+7,1));
    block(x-3,y-2,w+6,4,steel);
    windows(x+3,y+5,4,(w-3)/4,ink,4,4);
    line(x,y+13,x+w,y+13,ink,2);
    line(x+4,y+16,x+4,deck-2,light,2);
  }
  function radar(x,y,deck) {
    line(x-45,deck,x,y+7,ink,1.25);
    line(x+34,deck,x,y+7,ink,1.25);
    line(x,deck,x,y-3,ink,2.7);
    line(x-14,y+18,x+14,y+18,ink,2.2);
    line(x-9,y+9,x+9,y+9,ink,2);
    block(x-9,y-2,18,8,grey);
    windows(x-6,y,3,5,ink,2,4);
    line(x+11,y+18,x+11,y+28,ink,1);
    block(x+7,y+24,7,5,red,null);
  }
  function mount(x,y,forward) {
    g.save();g.translate(x,y);g.scale(forward?1:-1,1);
    pen('M6 -8L24 -13',ink,3.5);
    pen('M6 -9L23 -14',light,1);
    path('M-8 0V-11L2 -13L9 -6V0Z',wash(grey,0,-16,0,20),ink,1.8);
    pen('M-10 0H10',ink,3);
    if (forward) flash(24,-13,.74);
    g.restore();
  }
  function hull(d,deck,numX,keel=111) {
    const colour=model==='fletcher'?'#526e86':'#71868e';
    path(d,wash(colour,0,deck-7,0,keel-deck+14));
    g.save();g.clip(new Path2D(d));
    paint('M10 98L37 95L46 106L77 89L124 103L151 92L206 109L198 119H15Z',shade);
    line(12,keel-3,211,keel-3,ink,3);
    windows(32,deck+5,14,8,ink,2.7,2.4);
    if (number) {
      g.font='bold 13px sans-serif';
      g.textAlign='center';g.textBaseline='middle';
      g.fillStyle=ink;g.fillText(number,numX+1,deck+11);
      g.fillStyle=cream;g.fillText(number,numX,deck+10);
    }
    g.restore();
    water(keel);
  }
  function destroyer() {
    const fletcher=model==='fletcher';
    const low=number===659;
    const deck=fletcher?88:93;
    ensign(37,55,deck);
    pen('M23 89L37 52L112 27L193 82',ink,1.2);
    radar(114,15,deck);
    funnel(75,fletcher?50:52,deck,14);
    funnel(99,fletcher?45:48,deck,15);
    block(43,77,116,deck-77,steel);
    block(89,69,30,8,grey);
    windows(91,71,4,7,ink,5,4);
    if (fletcher) {
      // Three aft mounts and a flush deck, with the later low bridge on Dashiell.
      mount(60,76,false);
      bridge(123,low?56:48,26,80);
      if (!low) block(128,38,13,9,steel);
      else block(119,51,33,6,grey);
    } else {
      bridge(119,54,25,79);
      block(124,44,13,9,steel);
      line(69,65,81,65,ink,3);
      block(69,70,15,7,grey);
    }
    mount(30,deck,false);mount(45,76,false);
    mount(155,76,true);mount(177,85,true);
    hull(fletcher?'M11 87L135 87L208 80L190 109L166 112H40L16 103Z':
      'M11 92H105L117 85H168L209 80L189 108L168 112H36L16 105Z',88,169);
  }
  function boat(x,y) {
    g.save();g.translate(x,y);
    path('M0 0H28L22 8H6Z',cream,ink,1.8);
    pen('M1 -2L4 -9V0M26 -2L23 -9V0',ink,1.4);
    g.restore();
  }
  function transport() {
    const landing=model==='lst-542' || model==='lst';
    ensign(36,51,87);
    if (landing) {
      radar(57,21,78);
      funnel(42,58,82,10);
      bridge(54,52,29,83);
      block(25,79,117,12,steel);
      boat(41,75);boat(78,75);
      sailors(121,85,3);
      path('M153 85V70H166L178 79L199 73V85Z',grey);
      pen('M157 69L161 62L171 57',ink,3);
      flash(172,57,.77);
      hull('M12 85L152 84L195 77L204 81L200 112H27Z',86,166);
      pen('M185 82L191 107M201 82L194 107',ink,2);
      line(186,86,191,86,light,2);
    } else {
      pen('M32 84L65 20L151 20L201 83M65 20L89 83M151 20L124 77',ink,1.3);
      for (const x of [65,151]) {
        line(x,83,x,19,ink,3);
        line(x-10,27,x+10,27,ink,3);
        line(x,78,x-26,39,steel,3);
        line(x,78,x+25,39,steel,3);
        line(x-26,39,x,22,ink,1.2);
        line(x+25,39,x,22,ink,1.2);
      }
      funnel(94,38,83,15);
      bridge(108,45,27,83);
      block(38,71,136,18,grey);
      for (let x=40;x<172;x+=33) boat(x,72);
      pen('M34 82H185',ink,3);
      mount(177,87,true);
      hull('M14 87H173L207 80L188 108L165 114L41 113L19 104Z',88,169,113);
    }
  }

  if (model==='battery') battery();
  else if (sail) rig();
  else if (model==='timberclad') timberclad();
  else if (model==='canonicus' || model==='miantonomoh') monitor();
  else if (civil) steamer();
  else if (['doyen','lst-542','transport','lst'].includes(model)) transport();
  else destroyer();
  g.restore();
}
