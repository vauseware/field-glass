# ADR-0017: Unit symbols that tell the states apart

**Status:** accepted, 2026-11-14

## Context

Issue #127 asked for better unit symbols in all five war skins, shown rendered before anything was built. The reader
is a military historian watching on a laptop, and at map scale the old symbols lost what he looks for:

- **A charge read as a march.** Every skin drew the same point or arrow for both.
- **A rout was only a fade.** A routed unit was the same shape at half strength, and on the Second World War print
  the faded bracket was lost.
- **Horse read as foot.** Only the taller dots told them apart, and the dots go when the camera pulls back.
- **Every ww2 bracket carried an arrow,** standing or moving, so a held line was a row of arrows.
- **Cantigny's tanks were a block** of dots under an ink rule.

Two options per war were drawn on the real page at one moment of one battle each, beside the current symbols, and
Dave picked from the renders.

| War | Option A | Option B | Picked |
| --- | --- | --- | --- |
| Revolution | The plate, refined: the washed block and inked point stay; horse cut corner to corner, the rear half inked | The engraver's signs: foot half coloured and half hatched, guns as the gun sign alone, a line of march engraved ahead of a moving body | A |
| War of 1812 | The flag tells the arm: square for foot, swallow-tailed for horse, a pennant for militia; a point replaces it on the move | The chart's wash: a white block washed in the side's colour along its front, a navy arrow on the move | A |
| Civil War | Flags that tell: Bachelder's ruled block stays, the flag shrinks with the regiment | The colours themselves: a plain block flying its side's own colours | B |
| Great War | The overprint, refined: the block stays, a charge goes over in waves | The line screen: a tint of ruled lines the map reads through, solid in a charge | B |
| Second World War | The bracket, refined: a tick when standing, an arrow only on the move, an oval for armor | The staff's signs: the FM 21-30 sign for each arm, upright on the front | B |

## Decision

- **One reading of a unit's state.** `themes/marks.js` derives it for every skin: `stand`, `march`, `charge`,
  `retreat`, `rout` or `surrender`, and whether the unit is in open order (skirmishing or `loose`, not in column, not
  guns or armor). The marks the skins share live there too. Each skin's `unit` draws its own pick with them.
- **The shared grammar.** A point on the front is bold on the march, doubled in a charge and hollow when withdrawing.
  Open order is a chain of small pieces. A routed body is broken into pieces at full strength, the same pieces every
  frame. A surrendered one is an empty grey frame. Militia and riflemen keep the lighter shade and gain a broken
  outline.
- **Revolution.** The washed block keeps its inked point, standing or moving. Horse are cut corner to corner with the
  rear half inked.
- **War of 1812.** A standing unit flies a flag in its side's colour whose cut names the arm: square for foot,
  swallow-tailed for horse, a pennant for militia and riflemen. Guns fly none. On the move the point takes the flag's
  place. Horse also carry a slash.
- **Civil War.** The block loses its company ruling. Each regiment flies its side's own colours, upright whatever its
  facing and smaller for a small regiment: stripes and a blue canton for the Union, a red field and blue saltire for
  the Confederacy. The side is matched by its name; any other side, as in a `?theme=` preview, flies its plain colour.
  Horse carry a slash and a swallow-tailed flag. A routed regiment's colours are down.
- **Great War.** A unit prints as the overprint prints a tint, in ruled lines of its side's colour behind a heavy rule
  of its dark shade, so the trenches and contours under it still read. In a charge it prints solid. Armor is a tank of
  1918 for each vehicle behind the rule. A routed unit is scraps of tint and a surrendered one a grey tint.
- **Second World War.** Each unit wears its arm's sign from the Army's situation maps (FM 21-30), upright on the
  middle of a chinagraph line along its front: a crossed box for infantry, an oval in the box for armor, a dot for
  artillery, one slash for horse. Only a unit on the move has an arrow, doubled in an attack and broken when
  withdrawing. A routed unit's box is broken and askew; a surrendered one is grey and struck through. The counter sits
  11 px further behind the front, clear of the sign. Guns are no longer drawn in pits.
- **Vehicles are thinned.** A tank is drawn larger than life, so where a troop's tanks would overlap only every
  second or third is drawn.
- **The Legend says what is drawn.** It gains a row for a charge and one for withdrawing when the battle has those
  states. Those rows and armor face right so their marks fit the swatch, and a skin that stands a flag on a unit's
  front tells the swatch how high (`legend.rise`).

## Consequences

- Nothing else in a skin changed: terrain, chrome, fonts, side colours and the selection ring are as they were.
- The Confederate flag is the red field and blue saltire for every battle, First Manassas in July 1861 included,
  months before that flag was issued. It is the default until Dave says which flag 1861 should fly.
- The Second World War start screen still draws its backdrop's units with the old bracket and arrow (`splash.js`).

Deferred:

- **The selection ring** is unchanged.
- **Light infantry** has no sign of its own; it reads as foot unless it is in open order.
- **Horse on the Great War map** have only their taller specks, and on the Second World War table open order is not
  drawn as a chain: the picked options draw neither.
- **The 1861 flag.**
