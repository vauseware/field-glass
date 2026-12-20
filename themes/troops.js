// Equipment emblems for the unit cards. The same branch keeps its
// silhouette across wars. Headgear and weapons follow the formation.
const navy='#234671', scarlet='#b7372a', green='#285640', buff='#e7c786';
const black='#272b30', leather='#734029', linen='#fff0cd', red='#9f2822';
const khaki='#827447', olive='#64683f';
const emblems={
  infantry:'crossed-arms',light_infantry:'bugle',militia:'powder-horn',
  riflemen:'target',cavalry:'sabres',
};

export function troopKit(u,war,battle) {
  let emblem=emblems[u.type];
  if (!emblem) return null;
  const name=u.name || '', side=u.side;
  const year=Number(String(battle.date).slice(0,4));
  const british=side==='british', german=side==='german' || side==='de';
  const militia=u.type==='militia' || /mounted (militia|volunteers|gunmen)/i.test(name);
  const cavalry=u.type==='cavalry';
  if (cavalry && /armou?red reconnaissance/i.test(name)) emblem='binoculars';
  else if (cavalry && /dismounted/i.test(name)) emblem='carbine';
  const kit=(hat,cap,band,trim=buff,pattern='plain')=>({emblem,war,hat,cap,band,trim,pattern});

  if (war==='revolution' || war==='war-of-1812') {
    if (side==='redstick' || /^(the )?(cherokee|lower creek|six nations|mohawk|grand river|western indians)|first nations/i.test(name)) {
      return kit('wrap',side==='redstick'?'#ab4934':'#416585',buff,red);
    }
    if (war==='revolution') {
      if (british && /British Legion|Legion infantry/i.test(name)) return kit(cavalry?'dragoon':'cocked',black,green);
      if (british && /jäger/i.test(name) && !/^British/i.test(name)) return kit('cocked',black,green,red);
      if (british && /Hess(e|ian)|Brunswick|Knyphausen|Lossberg|Regiment Rall|Ansbach|von Bose|Wiederhold|Altenbockum|German/i.test(name)) {
        return kit(/grenadier|fusilier/i.test(name)?'mitre':'cocked',black,navy,red);
      }
      if (side==='french') return kit('cocked',black,linen,navy);
      if (militia || side==='patriot' || side==='loyalist' || u.type==='riflemen') {
        return kit('slouch','#755039',side==='loyalist'?red:leather);
      }
      if (cavalry) return kit('dragoon',black,british?scarlet:navy,linen);
      if (british) return kit(/grenadier/i.test(name)?'bearskin':'cocked',black,scarlet);
      return kit('cocked',black,navy,year<1778?buff:linen);
    }
    if (militia || (!british && u.type==='riflemen')) return kit('slouch','#54402e',navy);
    if (cavalry) return kit(year>=1814 && british && /19th Light Dragoons/i.test(name)?'shako':'dragoon',black,navy,british?buff:scarlet);
    if (british && /95th|Glengarry|rifles/i.test(name)) return kit('shako',green,black);
    return kit('shako',black,british?scarlet:navy,british?buff:linen);
  }
  if (war==='civil-war') {
    const union=side==='union';
    if (/zouaves?/i.test(name)) return kit('fez',red,navy);
    if (/Berdan/i.test(name)) return kit('kepi',green,black);
    return kit(cavalry || !union?'slouch':'kepi',union?navy:'#897f68',cavalry?'#e1ad39':union?'#7798b3':'#4c4034');
  }
  if (war==='ww1') {
    const early=year<1916;
    if (side==='french') {
      if (early && /Zouave|Moroccan/i.test(name)) return kit('fez',red,navy);
      return early ? kit('kepi',red,navy) : kit('adrian','#547589',navy);
    }
    if (german) return kit(early?'spike':'stahl',early?'#847b54':'#46544f',black);
    const us=side==='american';
    return kit(early?'peak':'brodie',us?olive:khaki,us?'#a99263':'#635331');
  }

  if (side==='japan' || side==='japanese') return kit('star','#82734a',leather);
  if (side==='axis' && /bersaglieri/i.test(name)) return kit('plume',olive,green);
  if (german || side==='axis') return kit('stahl',side==='axis' || year===1943?'#ab905d':'#49564e',black);
  if (british || side==='polish' || (side==='allied' && /Gore|Leicestershire|26th Armoured Brigade/i.test(name))) {
    const air=side==='polish' || /parachute|airborne|airlanding|glider|independent company/i.test(name);
    return kit(air?'para':'brodie',olive,side==='polish'?red:khaki,linen,air?'net':'plain');
  }
  const marine=/marines?\b/i.test(name+' '+battle.sides[side].name);
  const airborne=/parachute|pathfinder|airborne|50[578]th/i.test(name);
  return kit('m1',olive,'#a99462',linen,marine?'cover':airborne?'net':'plain');
}

const ink='#222428',gold='#dfaa48',steel='#77838b',ivory='#ffefc6';
const shade='#110e1952',shine='#fff8d875';

// Draw in a 144 by 120 frame. Keep the centre of the crossed arms
// below the headgear so both silhouettes read at card size.
export function troop(g,k) {
  const {hat,cap,band,trim,war,emblem}=k;
  const modern=war==='ww1' || war==='ww2';
  g.save();
  g.lineCap=g.lineJoin='round';
  function path(d,c,line=ink,w=2.6) {
    const p=new Path2D(d);
    if (c) {g.fillStyle=c;g.fill(p);}
    if (line) {g.strokeStyle=line;g.lineWidth=w;g.stroke(p);}
  }
  const paint=(d,c)=>path(d,c,null);
  const pen=(d,c=ink,w=2)=>path(d,null,c,w);
  function dot(x,y,r,c,line,w=2) {
    g.beginPath();g.arc(x,y,r,0,2*Math.PI);
    if (c) {g.fillStyle=c;g.fill();}
    if (line) {g.strokeStyle=line;g.lineWidth=w;g.stroke();}
  }
  function wash(c,x,y,w,h) {
    const grad=g.createLinearGradient(x,y,x+w,y+h);
    grad.addColorStop(0,ivory);grad.addColorStop(.16,c);
    grad.addColorStop(.53,c);grad.addColorStop(1,ink);
    return grad;
  }
  function piping(d,c=gold,w=4) {
    pen(d,ink,w+3);pen(d,c,w);pen(d,shine,1.1);
  }
  function star(x,y,r,c) {
    g.save();g.translate(x,y);g.scale(r/10,r/10);
    path('M0 -10L2.5 -3L10 -3L4 1L6 9L0 5L-6 9L-4 1L-10 -3L-2.5 -3Z',c,ink,1.4);
    g.restore();
  }
  function badge(x,y) {
    dot(x,y,7,ink);dot(x,y,5.5,gold);dot(x,y,3,band);
    dot(x-2,y-2,1.4,ivory);
  }

  function headgear() {
    const cloth=wash(cap,43,16,64,22);
    if (hat==='cocked') {
      path('M41 39Q49 12 72 12Q95 12 103 39Z',cloth);
      path('M30 22Q44 32 59 30L72 21L85 30Q100 32 114 22L102 51Q71 59 42 51Z',cloth);
      pen('M34 27Q50 37 61 32L72 24L83 32Q95 37 110 27',trim,3);
      path('M40 43Q72 51 104 43L101 51Q72 58 43 51Z',band,ink,1.6);
      badge(88,39);
    } else if (hat==='slouch') {
      path('M46 39L51 15Q61 10 72 15Q87 10 94 16L99 41Z',cloth);
      path('M47 30Q71 35 97 30L99 42H45Z',band,ink,1.7);
      path('M28 33Q44 46 72 40Q98 46 116 33L109 47Q70 60 35 47Z',cloth);
      pen('M33 39Q46 46 71 43Q96 47 110 39',shine,2.5);
      badge(89,36);
    } else if (hat==='shako' || hat==='bearskin' || hat==='mitre' || hat==='fez') {
      const tall=hat==='shako';
      path(tall?'M41 12Q72 6 103 12L96 53H48Z':
        hat==='fez'?'M46 48L51 13Q72 9 93 13L98 48Q72 54 46 48Z':
        'M46 54Q38 7 72 5Q106 7 98 54Z',cloth);
      if (hat==='fez') {piping('M72 14Q49 4 40 21L37 42',navy,5);return;}
      if (tall) pen('M44 16Q72 11 100 16',trim,3);
      if (hat==='mitre') path('M53 48Q54 20 72 8Q90 20 91 48Z',gold);
      path('M47 42Q72 37 97 42L96 51H48Z',band);
      path('M48 51Q72 45 96 51Q87 65 72 61Q57 65 48 51Z',black);
      pen('M53 53Q72 50 91 53',shine,2);
      star(72,30,10,gold);
    } else if (hat==='kepi' || hat==='peak') {
      path(hat==='kepi'?'M43 42L39 16Q51 6 88 15L101 27V45Z':
        'M45 44L32 24Q36 12 72 12Q108 12 112 24L99 44Z',cloth);
      pen('M44 18Q57 12 87 18',shine,3);
      path('M43 33Q72 28 101 33V47H43Z',band);
      path('M42 47Q72 40 102 47Q97 59 72 59Q47 59 42 47Z',black);
      pen('M47 49Q72 45 97 49',shine,2.4);
      piping('M48 40Q72 36 96 40',gold,2.6);
      badge(72,29);
    } else if (hat==='wrap') {
      path('M39 39Q40 16 72 15Q104 16 105 39L98 52H46Z',cloth);
      pen('M45 31Q75 25 100 41M45 44L95 23',band,4);
      path('M98 36L112 52L100 49L107 64L92 53Z',cap);
    } else {
      helmet(cloth);
    }
  }
  function helmet(cloth) {
    const broad=hat==='brodie' || hat==='adrian';
    const crest=hat==='dragoon' || hat==='spike';
    const dome=broad?'M38 41Q39 13 72 13Q105 13 106 41Z':
      hat==='stahl'?'M36 45L40 37Q38 11 72 10Q106 11 104 37L108 45V57L95 59L89 47H55L49 59L36 57Z':
      'M37 49L39 35Q40 11 72 10Q104 11 105 35L107 49L96 54H48Z';
    path(dome,cloth);
    g.save();g.clip(new Path2D(dome));
    if (k.pattern==='cover') {
      paint('M31 33Q48 20 62 30L77 22L63 4H22ZM67 55L77 38Q94 43 106 17L116 42L95 56Z','#a99a64');
      paint('M38 40L52 32L57 46L43 54ZM73 8L90 26L104 16Z','#704530');
    } else if (k.pattern==='net') {
      for (let x=0;x<156;x+=12) pen('M'+x+' 5l40 44m-40 -44l-40 44',shade,1.9);
    }
    paint('M40 42Q48 8 75 14Q51 21 54 44Z',shine);
    g.restore();
    if (broad) {
      path('M39 37Q72 41 105 37L118 45Q109 52 72 52Q35 52 26 45Z',cloth);
      pen('M33 45H111',shine,2);
    } else {
      path('M40 40Q72 35 104 40L101 48Q72 44 43 48Z',crest?band:cap);
      pen('M45 42Q72 38 99 42',shine,2);
    }
    if (crest) {
      if (hat==='spike') path('M62 15L69 10L72 3L75 10L82 15Z',gold);
      else path('M52 19Q37 13 42 5Q72 1 96 8L88 20Q72 11 52 19Z',band);
      piping('M45 34Q72 61 99 34',gold,3);
      badge(72,29);
    }
    if (hat==='adrian') {
      path('M59 15L64 8H80L85 15Z',cap);badge(72,31);
    }
    if (hat==='star') star(72,28,9,gold);
    if (hat==='plume') path('M99 32Q124 2 122 29Q120 19 113 45L111 36L104 50Z',black);
    if (hat==='para') pen('M51 36H93',band,5);
  }

  // Each arm points along the local x axis, with the lock below the crossing.
  function longGun() {
    const old=war==='revolution' || war==='war-of-1812';
    const stock=wash(old?'#a25e32':'#85472b',0,-6,0,17);
    path('M-46 2Q-42 16 -32 11L-29 3Z',null,ink,2);
    path('M-69 -5L-46 -6L-38 -3H39L47 1L43 5H-38L-65 12Z',stock);
    pen('M-64 -1H-49L-42 1H30','#d99957',2.3);
    piping('M-68 -5L-65 11',old?gold:steel,3);
    const bayonet=!modern && (emblem==='crossed-arms' || emblem==='bugle');
    piping('M-35 -3H'+(bayonet?65:78),steel,3.8);
    if (!modern) {
      if (bayonet) path('M62 -7L80 -5L62 -1Z',steel,ink,1.7);
      else pen('M70 -5V-9M77 -6V0',ink,3);
      pen('M-33 -3L-37 -10L-31 -11M-23 -3L-20 -8',ink,3);
      dot(-32,0,3.4,gold,ink,1.5);
    } else {
      path('M-35 -6H-13V3H-35Z',steel);
      pen('M-31 -4H-17',ivory,1.8);
      pen('M69 -5V-10M75 -6V0',ink,3);
      if (war==='ww2') path('M-18 5H-5L-7 14H-18Z',steel);
      else {pen('M-32 -6L-35 -11',ink,3);dot(-35,-11,3,steel,ink,1);}
    }
    for (const x of [13,36]) pen('M'+x+' -6v11',ink,3.5);
  }

  function sabre() {
    path('M-41 -5Q35 6 84 -14Q54 15 -41 6Z',wash(steel,0,-6,0,14));
    pen('M-39 -2Q24 7 70 -6',ivory,2);
    piping('M-67 0H-41',black,7);
    for (let x=-61;x<=-47;x+=5) pen('M'+x+' -4l-2 8',gold,1.6);
    piping('M-67 0Q-66 18 -43 13L-40 0L-42 -12',gold,4);
    dot(-67,0,4,gold,ink);
  }

  function arm(draw,dir) {
    g.save();
    g.translate(72,emblem==='crossed-arms'?69:66);
    g.scale(dir,1);
    g.rotate(emblem==='crossed-arms'?-.54:-.61);
    draw();
    g.restore();
  }
  function horn() {
    // Hunting horn with a rolled bell and cord.
    piping('M48 69Q41 93 66 94Q88 96 94 73',gold,9);
    piping('M46 67Q70 81 86 66',gold,5);
    path('M83 76Q82 58 89 49L106 68L93 83Z',wash(gold,85,55,14,20));
    piping('M88 50L107 68',gold,4);
    pen('M59 85L55 104M68 88L67 106',red,3);
    piping('M42 68L48 63',gold,4);
  }
  function powderHorn() {
    pen('M40 61Q83 27 105 85',leather,4);
    path('M37 60Q53 86 98 64L106 92Q51 105 37 60Z',wash('#c79458',64,62,6,42));
    pen('M46 70Q62 85 96 70',ivory,2.6);
    piping('M96 64L105 92',leather,6);
    pen('M40 64L34 56',ink,5);
    pen('M84 71L90 94',leather,3);
  }
  function target() {
    for (const [r,c] of [[25,leather],[21,ivory],[16,red],[11,ivory],[6,red]]) dot(72,77,r,c,ink,1.5);
    dot(76,74,3,ink);
  }
  function shoe() {
    const arc='M53 59C35 116 109 116 91 59';
    piping(arc,gold,10);
    pen('M46 57H59M85 57H98',ink,4);
    for (const x of [51,93]) {
      dot(x,68,2,ink);dot(x,78,2,ink);
    }
    dot(56,89,2,ink);dot(88,89,2,ink);
  }
  function glasses() {
    path('M42 78L47 50H60L64 73H80L84 50H97L102 78Z',wash(olive,41,53,67,15));
    pen('M47 50H60M84 50H97M65 64H79',ink,6);
    for (const x of [53,91]) {
      dot(x,81,17,steel,ink,3);
      dot(x,81,12,wash('#315569',x-12,73,22,20),ink);
      dot(x-4,77,3,ivory);
    }
  }

  const swords=emblem==='sabres' || emblem==='binoculars';
  if (swords || emblem==='carbine') arm(sabre,-1);
  if (emblem==='crossed-arms') arm(longGun,-1);
  arm(swords?sabre:longGun,1);

  g.save();
  const size=emblem==='crossed-arms' ? .78 : .73;
  g.translate(72,3);g.scale(size,size);g.translate(-72,0);
  headgear();
  g.restore();

  if (emblem==='sabres') {
    g.translate(72,92);g.scale(.75,.75);g.translate(-72,-80);
    shoe();
  } else if (emblem==='binoculars') {
    g.translate(0,8);glasses();
  } else if (emblem==='bugle') {
    g.translate(10,-6);g.scale(1.16,1.12);
    horn();
  } else if (emblem==='target') {
    g.translate(27,5);target();
  } else if (emblem==='powder-horn') {
    g.translate(18,7);
    powderHorn();
  }
  g.restore();
}
