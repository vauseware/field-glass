// Representative dress for the unit card. A side can contain several
// armies, and the same army can change its headgear during a war.
import { hash } from '../sim.js';

const navy='#234671', scarlet='#bb3829', green='#285640', buff='#e6cf98';
const black='#282b2b', leather='#704126', linen='#fff0cd', red='#a32e22';
const fieldGrey='#606f62', khaki='#81734a', olive='#626539';
const troopTypes = new Set(['infantry','light_infantry','riflemen','militia','cavalry']);

export function troopKit(u,war,battle) {
  if (!troopTypes.has(u.type)) return null;
  return dress(u,war,battle,u.side);
}

function dress(u,war,battle,side) {
  const name=u.name || '';
  const year=Number(String(battle.date).slice(0,4));
  const army=battle.sides[u.side].name;
  const mounted=u.type==='cavalry' && !/armou?red reconnaissance|dismounted/i.test(name);
  const british=side==='british', german=side==='german' || side==='de';
  const militia=u.type==='militia' || /mounted (militia|volunteers|gunmen)/i.test(name);
  const variant=hash(u.id)%3;
  const dark=/Colou?red Troops|U\.?S\.?C\.?T\b|free men of colou?r|company of colou?red men|West India Regiment|African American/i.test(name);
  const kit=(hat,coat,trim,cap=coat,belt=linen,pattern='plain')=>
    ({hat,coat,trim,cap,belt,pattern,mounted,dark,side,variant,modern:war==='ww1' || war==='ww2',
      beard:war==='civil-war' && (variant===2 || mounted),
      bayonet:u.type!=='riflemen' && u.type!=='militia'});

  if (war==='revolution' || war==='war-of-1812') {
    if (side==='redstick' || /^(the )?(cherokee|lower creek|six nations|mohawk|grand river|western indians)|first nations/i.test(name)) {
      return kit('wrap',side==='redstick' ? '#a44d35' : '#456885',buff,red,leather,'sash');
    }
    if (war==='revolution') {
      if (british && /British Legion|Legion infantry/i.test(name)) return kit(mounted?'dragoon':'cocked',green,black,black);
      if (british && /jäger/i.test(name) && !/^British/i.test(name)) return kit('cocked',green,red,black);
      if (british && /Hess(e|ian)|Brunswick|Knyphausen|Lossberg|Regiment Rall|Ansbach|von Bose|Wiederhold|Altenbockum|German/i.test(name)) {
        return kit(/grenadier|fusilier/i.test(name)?'mitre':'cocked','#243f60',red,black);
      }
      if (side==='french') return kit('cocked',/Deux-Ponts/i.test(name)?'#5178a0':linen,navy,black);
      if (militia || side==='patriot' || side==='loyalist' || u.type==='riflemen') {
        return kit('slouch',side==='loyalist'?'#735543':'#b09365',leather,'#48372c',leather,'hunting');
      }
      if (mounted) return kit('dragoon',british?scarlet:navy,linen,black);
      if (british) return kit(/grenadier/i.test(name)?'bearskin':'cocked',scarlet,navy,black);
      return kit('cocked',navy,year<1778?buff:red,black);
    }
    if (militia || (!british && u.type==='riflemen')) return kit('slouch','#a77b48',buff,'#4b3826',leather,'hunting');
    if (mounted) {
      const shako=year>=1814 && british && /19th Light Dragoons/i.test(name);
      return kit(shako?'shako':'dragoon',navy,british?buff:scarlet,black);
    }
    if (british && /95th|Glengarry|rifles/i.test(name)) return kit('shako',green,black,black,black);
    const grey=year===1814 && /\b(9th(?: and 22nd)?|11th|25th) US Infantry/i.test(name);
    return kit('shako',british?scarlet:grey?'#858984':navy,british?navy:black,black);
  }
  if (war==='civil-war') {
    const union=side==='union', coat=union?'#203957':'#898476';
    if (/zouaves?/i.test(name)) return kit('fez',navy,scarlet,red,black);
    if (/Berdan/i.test(name)) return kit('kepi',green,black,green,black);
    return kit(mounted || !union?'slouch':'kepi',coat,mounted?'#e8b947':union?'#7295b1':'#afc0c4',
      mounted || !union ? union?black:'#655039' : navy,black);
  }
  if (war==='ww1') {
    const early=year<1916;
    if (side==='french') {
      if (early && /Zouave|Moroccan/i.test(name)) return kit('fez',navy,red,red,leather);
      return early ? kit('kepi',navy,red,red,black) : kit('adrian','#7692a5','#45657a','#455f70',leather);
    }
    if (german) return kit(early?'spike':'stahl',fieldGrey,red,early?'#918966':'#414d48',black);
    const us=side==='american';
    const cloth=side==='australian' ? '#947f55' : side==='canadian' ? '#726849' : khaki;
    return kit(early?'peak':'brodie',us?olive:cloth,us?'#aea274':'#675536',us?'#66683f':'#736e47',mounted?leather:'#b6a578');
  }

  if (side==='japan' || side==='japanese') return kit('star','#a6894b','#803327','#746442',leather);
  if (side==='axis' && /bersaglieri/i.test(name)) return kit('plume','#989170',fieldGrey,olive,leather);
  if (german || side==='axis') {
    const desert=side==='axis' || year===1943;
    return kit('stahl',desert?'#a18a56':fieldGrey,'#2e453d',desert?'#a69161':'#414e49',black);
  }
  if (british || side==='polish' || (side==='allied' && /Gore|Leicestershire|26th Armoured Brigade/i.test(name))) {
    const air=side==='polish' || /parachute|airborne|glider|independent company/i.test(name);
    return kit(air?'para':'brodie',air?'#a2925a':khaki,side==='polish'?red:'#534329',olive,'#b3a47c',air?'smock':'plain');
  }
  const marine=/marines?\b/i.test(name+' '+army);
  const airborne=/parachute|pathfinder|airborne|50[578]th/i.test(name);
  return kit('m1',marine?'#677857':'#918963','#535737',olive,'#b8ab7b',marine?'cover':airborne?'net':'plain');
}

// Keep the same faces and uniforms on gun and vehicle cards.
export function crewDress(u,war,battle,side,tanker,desert) {
  const k=dress(u,war,battle,side);
  k.crew=true;
  if (/^(333rd|969th) Field Artillery/i.test(u.name)) k.dark=true;
  if (war==='revolution' || war==='war-of-1812') {
    k.coat=side==='british'?'#192e52':navy;
    k.trim=side==='american' && war==='war-of-1812'?black:scarlet;
    k.lace=side==='british'?gold:linen;
    if (/sailors|Baratarians|naval gun|marine battery/i.test(u.name)) {
      k.hat='slouch'; k.coat=linen; k.trim=navy; k.belt=leather;
    }
  } else if (war==='civil-war') {
    k.trim=scarlet;
    if (side==='confederate' && k.variant!==1) {
      k.hat='kepi'; k.cap=red;
    }
  } else if (war==='ww2' && side==='french') {
    k.hat='adrian'; k.coat=khaki; k.cap='#635d3b';
  } else if (war==='ww2' && tanker) {
    if (side==='british') {
      k.hat='beret'; k.cap=black;
    } else if (side==='german') {
      k.hat='sidecap'; k.cap=k.coat=desert?'#a58957':'#343337';
    } else {
      k.hat='tanker'; k.cap=side==='italian'?black:'#966638';
      k.coat=side==='italian'?'#656950':'#a79362';
    }
  }
  return k;
}

// A small colour plate. Work in pen widths at 112 by 104. The horse
// shares the foreground with the rider, leaving both profiles legible.
const ink='#282422', gold='#e8b455', shade='#160f1559', shine='#fff2c966';
export function troop(g,k) {
  const {hat,coat,cap,trim,belt,pattern,modern,mounted}=k;
  const hair=k.dark?'#2d211e':['#422e23','#352725','#734631'][k.variant];
  const skin=k.dark?'#985936':['#df9b66','#c78151','#ecad7e'][k.variant];
  const sun=k.dark?'#c48051':['#ffd39a','#edb27b','#ffdbad'][k.variant];
  const shadow=k.dark?'#5b3426':['#a45736','#874a32','#ad6546'][k.variant];
  const wash=(color,x=20,y=40,w=55,h=6)=>{
    const grad=g.createLinearGradient(x,y,x+w,y+h);
    grad.addColorStop(0,color); grad.addColorStop(.42,color); grad.addColorStop(1,ink);
    return grad;
  };
  function path(d,fill,line=ink,width=1.6) {
    const p=new Path2D(d);
    if (fill) { g.fillStyle=fill; g.fill(p); }
    if (line) { g.strokeStyle=line; g.lineWidth=width; g.stroke(p); }
  }
  const paint=(d,c)=>path(d,c,null);
  const pen=(d,c=ink,w=1.5)=>path(d,null,c,w);
  const dot=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill();};
  const pin=(x,y,r=2)=>{dot(x,y,r+.7,ink);dot(x,y,r,gold);dot(x-.4,y-.6,r*.45,linen);};
  function strap(d,c,w) {
    pen(d,ink,w+2); pen(d,c,w); pen(d,shine,w*.3);
  }
  function uniform() {
    // Collar behind the jaw, shoulder roll and cartridge straps.
    path('M35 48L57 44L63 60L77 66Q87 71 91 98Q52 107 11 97L16 74Q19 65 36 60Z',wash(coat,30,54,72,30));
    paint('M17 79Q19 65 44 61L58 72L37 70Z',shine);
    paint('M40 71L57 95L40 100L15 97L24 92Z',shade);
    path('M36 47L58 46L60 64L50 69L34 59Z',skin);
    paint('M36 48L56 58L43 64L35 59Z',shadow);
    path('M31 51L53 64L62 58L65 67L52 75L31 61Z',trim);
    pen('M33 54L52 66L61 61',shine,2);
    if (modern) {
      path('M32 55L53 72L63 60L74 67L64 79L54 74L46 81L29 63Z',coat);
      paint('M42 79L54 74L64 82L71 100L52 100Z',shade);
      if (pattern==='smock') {
        paint('M21 68L37 66L44 75L29 81L17 76M51 88L74 76L84 85L67 95Z',green);
        paint('M21 94L39 78L50 83L41 96M60 73L74 64L80 74Z',leather);
      }
      pen('M54 75L62 99',ink,2);
      strap('M70 66L80 96',belt,7);
      strap('M32 64Q50 73 47 100',belt,10);
      path('M38 78L50 75L52 82L40 85Z',belt);
      pen('M41 80L48 78',ink,2);
      for (const x of [38,51,64]) {
        path('M'+x+' 88l11 -2l2 12l-11 2Z',belt);
        pen('M'+x+' 92l12 -2',ink,1);
        dot(x+6,93,1.3,ink);
      }
    } else {
      path('M45 70L53 73L61 68L70 99L54 101Z',trim);
      for (let i=0;i<4;i++) pin(55+i*2,77+i*6,1.35);
      if (pattern==='hunting') {
        pen('M15 76Q25 65 41 74',buff,5);
        for(let i=0;i<9;i++) pen('M'+(17+i*3)+' 72l-2 7',leather,1.3);
      }
      if (belt===linen) strap('M72 65Q65 80 40 100',belt,7);
      strap('M29 64L72 99',belt,8);
      if (pattern==='sash') strap('M72 65L34 99',red,7);
      if (belt===linen) {pin(55,85,4); pen('M53 84l4 2',leather,1.3);}
    }
    path('M15 72Q21 65 31 73Q39 82 37 100L8 96Z',wash(coat,16,70,23,8));
    paint('M13 93L18 73L23 72L19 87Z',shine);
    pen('M12 90L25 84M18 94L32 87M24 96L33 92',shade,1.7);
    if (pattern!=='hunting' && pattern!=='sash') {
      path('M16 68L34 62L42 67L22 74Z',mounted && !modern?gold:coat);
      if (k.side==='polish') {
        pen('M16 78Q22 73 32 78',red,5);
        pen('M17 78Q22 74 31 78',linen,1);
      }
      pin(36,66,1.45);
      pen('M20 69L32 65',shine,2);
    }
  }

  function face() {
    path('M30 35Q30 21 54 22Q70 22 70 32L69 38L76 47L70 48L70 52L68 53L70 55L68 61Q65 65 55 62L43 54L34 50Z',skin);
    paint('M54 32L70 30L69 40L75 46L69 44L64 39L60 43L53 41Z',sun);
    paint('M32 32L70 30L69 37L55 39L51 47L59 53L67 54L69 59L60 62L44 54L36 47Z',shadow);
    paint('M51 44L62 39L66 46L61 54L67 58L61 59L52 53Z',skin);
    pen('M56 38L62 36L67 37',hair,2.2);
    pen('M60 40L65 40M66 48L69 47M62 52L69 52',ink,1.35);
    dot(64,40.6,1.25,ink);
    pen('M68 40L72 45M53 44L59 43M64 56L68 56',sun,1.6);
    path('M29 26L53 29L48 40L45 50L40 47L35 53L28 50L24 43Z',hair);
    if (!modern && ['cocked','bearskin','mitre','dragoon'].includes(hat)) {
      path('M31 44Q26 57 14 55L9 50Q26 52 26 39Z',hair);
      pen('M20 52L26 48M30 36L33 43M36 35L37 44','#ba895a',1.5);
    }
    path('M46 40Q38 35 39 43Q41 52 46 48',skin,shadow,1.6);
    pen('M42 42L44 45',shadow,1.8);
    if (modern || mounted || hat==='shako') {
      pen('M46 35Q47 57 63 62',ink,3);
      pen('M46 36Q47 56 63 62',belt,1.4);
    }
    if (k.beard) {
      path('M44 45Q51 54 61 55L69 54Q70 62 61 68L50 61Z',hair);
      pen('M51 54L57 61M58 57L62 63M65 57L64 60','#966042',1.1);
    }
    if (mounted || k.beard || hat==='spike' || hat==='adrian' || (hat==='slouch' && k.variant===2)) paint('M68 50Q64 47 59 52L54 52Q59 57 65 52L70 52Z',hair);
  }

  function headgear() {
    if (hat==='tanker') {
      path('M24 34Q20 9 45 7Q68 4 73 28L61 32L56 40L33 51L25 46Z',wash(cap));
      pen('M30 30Q25 10 48 9M43 28Q39 12 54 8M58 24L60 13',shine,3);
      pen('M25 30L71 20',ink,5);
      path('M51 20L72 16L75 25L55 29Z','#819490');
      pen('M54 22L69 19',linen,2);
      for (const x of [31,40,49]) dot(x,19,2,ink);
    } else if (hat==='beret') {
      path('M24 34Q6 17 32 11Q59 1 73 15L69 30L37 33Z',cap);
      pen('M21 24Q24 13 51 11',shine,3);
      pen('M31 33L69 29',ink,5);
      pin(60,19,5);
    } else if (hat==='sidecap') {
      path('M27 34L25 16L63 5L72 10L69 30Z',wash(cap));
      pen('M27 23L51 23L68 12',shine,2);
      pin(62,22,2);
    } else if (hat==='cocked') {
      path('M23 30L22 14Q38 18 47 10Q61 8 68 18L82 13L72 31L44 35Z',black);
      pen('M24 16L46 26L79 15',k.lace||buff,2.5);
      paint('M26 19L46 30L65 22L58 30L40 32Z',shine);
      dot(45,24,6,ink); pin(45,24,3);
    } else if (hat==='slouch') {
      path('M27 29L33 12L52 10L64 13L72 29Q94 26 81 32Q46 38 15 29L10 21Q18 28 27 29Z',wash(cap));
      pen('M28 25Q52 30 68 25',ink,4);
      pen('M32 19L37 13L51 13M15 26Q40 37 79 31',shine,2);
      if (mounted) {pen('M36 23l8 5M36 28l8 -5',gold,1.8);pin(55,27,1.5);}
    } else if (hat==='shako' || hat==='bearskin' || hat==='mitre') {
      const tall=hat==='shako';
      path(tall?'M28 5L73 4L69 30L33 34Z':'M27 32Q21 3 48 2Q70 0 71 30L45 34Z',wash(black));
      if (hat==='mitre') path('M37 30Q42 4 59 3L70 30Z',gold);
      if (tall) {
        pen('M30 8L71 7M33 28L69 26',gold,2.5);
        path('M41 31L70 27L83 34L55 34Z',black);
        path('M37 15Q29 5 35 1Q41 2 39 15Z',linen);
        dot(37,15,4,red);
      }
      pin(58,21,5); pen('M55 20l6 1M58 18l0 6',leather,1.3);
    } else if (hat==='dragoon') {
      path('M21 32Q19 13 43 8Q62 4 72 22L69 30L81 34L47 33Z',black);
      path('M16 39Q10 8 43 3Q64 0 71 12Q31 4 16 39Z','#3a3128');
      pen('M19 20Q36 1 57 7',shine,2.5);
      pen('M26 26L69 23',gold,5); pin(43,24,5);
      path('M32 23Q21 16 28 4Q35 6 32 23Z',trim);
    } else if (hat==='fez' || hat==='wrap') {
      const wrap=hat==='wrap';
      path(wrap?'M30 32Q17 29 30 16Q57 4 71 20L73 29L43 35Z':'M29 31L36 10L64 11L71 30L47 34Z',wash(cap));
      if (wrap) pen('M28 26L60 15M34 31L69 21M47 34L72 25',buff,2);
      else pen('M53 10Q29 5 26 26L25 33',ink,3);
    } else if (hat==='peak' || hat==='kepi') {
      path(hat==='peak'?'M30 33L18 18L66 10L77 17L70 29Z':'M27 31L23 17L39 13L71 21L70 30L44 35Z',wash(cap));
      path('M28 27L72 24L70 31L36 34Z',coat);
      path('M46 32L70 28L83 33L65 36Z',black);
      pen('M29 28L69 25',shine,2); pin(60,28,2.2);
    } else {
      const brim=hat==='brodie' || hat==='adrian';
      if (hat==='spike') {
        path('M25 35Q23 12 44 14Q68 10 71 29L82 35L48 32L23 39Z',wash(cap));
        path('M36 15L41 12L45 1L49 12L54 14Z',cap);
        pen('M26 31L69 27',leather,3);
        pen('M32 23L42 17',shine,2);
        return;
      }
      path(brim?'M23 29Q27 9 50 10Q68 11 73 27L86 30Q87 35 16 34L11 31Z':
        hat==='stahl'?'M24 26Q25 7 51 8Q72 8 73 27L79 32L55 34L51 42L18 40Z':
        hat==='para'?'M22 32Q22 8 46 8Q72 7 74 32L48 35L40 39L24 38Z':
        'M22 35Q20 7 46 8Q70 6 73 29L80 32L52 34L41 40L21 39Z',wash(cap,28,3,38,37));
      if (hat==='adrian') path('M24 23Q31 2 57 7L67 13Q42 5 24 23Z',cap);
      if (hat==='star') paint('M61 16L63 21L69 21L64 25L66 30L61 27L56 30L58 25L53 21L59 21Z',gold);
      if (hat==='plume') path('M30 23Q7 24 5 52L14 41L11 51L30 37Z',green);
      if (pattern==='cover') paint('M30 22L39 12L44 18L38 26ZM52 24L60 16L66 19L63 29Z',leather);
      if (pattern==='smock' || pattern==='net') pen('M26 22L39 34M36 14L55 32M49 11L67 29M24 31L44 12M39 33L58 12M56 32L67 20',shade,1.8);
      pen('M30 22Q36 12 48 13',shine,3);
      pen(brim?'M18 31L76 29':'M26 34L46 33L55 29L71 29',shine,1.6);
      if (hat==='stahl' || hat==='m1') dot(39,24,2,ink);
    }
  }

  function rifle() {
    g.save(); g.translate(76,90); g.rotate(.31);
    path('M-5 11L-4 -29L-2 -53L3 -53L4 -13L7 11Z',leather);
    pen('M-2 -36L-1 -65',ink,4);
    pen('M-2 -38L-2 -65','#c1beb0',1.4);
    if (!modern && k.bayonet) path('M0 -60L4 -61L5 -83L7 -64L6 -59L0 -58Z','#bec7c3',ink,1.1);
    else if (modern) pen('M-2 -61L-6 -61',ink,2);
    for (const y of [-49,-28]) {
      pen('M-3 '+y+'h6',ink,5); pen('M-2 '+y+'h4','#c9c7ac',2);
    }
    path('M-18 7L-11 -9L-5 -13L6 -12L7 -7L3 0L-9 6Z',skin);
    pen('M-2 -9L6 -8M-3 -6L5 -5M-4 -3L3 -2',shadow,1.5);
    path('M-45 3Q-43 -2 -34 1L-17 -5L-9 7L-28 18Q-45 23 -45 3Z',coat);
    paint('M-42 5L-18 -3L-25 3Z',shine);
    pen('M-21 -2L-16 9',trim,4);
    pin(-20,6,1.5);
    g.restore();
  }

  function horse() {
    // Vary the mount and its blaze, keeping the same pair on each visit.
    const hide=['#9b4d29','#48342a','#b5a68b'][k.variant];
    path('M11 100Q29 72 45 57Q56 47 68 48L60 29Q69 31 76 44L81 28L85 47L91 54L96 72L109 88L105 98L95 100L77 83Q63 85 59 78L52 102Z',wash(hide,55,62,42,32));
    path('M12 99Q24 63 48 53L39 51Q53 45 67 47Q49 54 42 72L44 65L27 95L32 82Z','#35251d');
    paint('M80 45L82 34L84 48M57 61Q64 55 69 54L71 59Q63 57 57 61Z',shine);
    paint(k.variant===1?'M85 52L90 55L88 61L84 57Z':'M88 53L94 75L105 90L98 88L88 73L85 61Z',linen);
    pen('M27 87L33 75M34 75L46 64M43 63L51 59','#785440',1.8);
    paint('M61 76Q74 83 80 67L77 80L66 82L54 99Z',shade);
    path('M94 84L106 86L109 91L104 98L95 99L90 94Z','#58433b');
    pen('M89 50L74 53L82 46M65 51L73 61',ink,3);
    dot(83,63,3.6,ink);dot(84,62,1,linen);dot(104,90,2,ink);
    strap('M68 48L78 71L95 94',k.variant===1?'#a46939':leather,3.4);
    strap('M93 88L102 81',leather,3.2);
    pin(76,65,2.6);pin(95,94,3);
    pen('M94 94Q74 99 42 83M94 94Q58 111 41 85',ink,2.8);
    path('M28 82L41 78L48 83L46 90L38 90Z',buff);
    pen('M42 83L47 84M41 86L46 87',leather,1.2);
  }

  g.save();
  g.lineCap=g.lineJoin='round';
  if (mounted) {
    g.translate(-5,1);g.scale(.80,.92);
    path('M14 90L13 106L54 111L74 97Z',coat);
  }
  uniform(); face(); headgear();
  if (hat==='tanker' || hat==='sidecap') {
    pen('M41 39Q33 12 50 8',ink,4);
    dot(42,41,10,ink); dot(42,41,6,'#59524a');
    pen('M40 48Q33 62 49 86',ink,2);
  }
  if (!mounted && !k.crew) rifle();
  g.restore();
  if (mounted) {
    g.save(); g.translate(13,23); g.scale(.89,.78);
    horse(); g.restore();
  }
}
