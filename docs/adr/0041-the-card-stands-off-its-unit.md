# ADR-0041: The unit card stands off its unit, and its ring is a turning circle

**Status:** proposed, 2026-12-13. Supersedes three points of ADR-0032: the ring's shape ("One ring": "It keeps its
shape, a rectangle round the body"), the rule that a card opened by a click on the map closes only by its [×], Esc or
its unit leaving the field ("How long it holds"), and the card waiting at the clear rect's edge for a unit out of sight
("Consequences"). The rest of ADR-0032 stands.

## Context

Dave reported on 2026-12-13, at Lexington Green, that Parker's "Lexington's company" card opened right beside the
unit, covering it and the ground towards Parsons, and that the selected unit's ring was a faint red diamond. He asked
for four changes:

1. The card should open near its unit where it covers neither the unit, the units near it nor the action, joined to
   the unit by a pointer or leader line.
2. The ring should be a true circle round the whole unit that slowly pulses and turns, like the marker under the player
   a sports game hands you.
3. A click anywhere on the screen should close the card.
4. The card should have some style: frosted glass, partly clear over a blurred map, still easy to read on a busy map.

The card rode 14 px beside the unit's body on whichever of four sides covered the body least, inside the clear rect.
It counted only its own unit. It did not count the units round it or their names. When the clear rect was tight, the
card was pushed back over the unit. The ring was the rectangle round the body from ADR-0032, turned to the unit's
heading, so a unit facing north-east wore a diamond.

## Decision

- **Placement is a scored choice among fixed spots** (`cardSpot` in `sim.js`, tested in `tools/check.mjs`). There are
  eight sides, east first and on round the compass. Each side is tried at four distances past the ring (44, 120, 220
  and 340 px). A side straight beside or above the unit is also slid along itself by a quarter or two fifths of the
  card. Each spot is pushed inside the room, and scores what it covers and how far it is:
  - the unit's own ring, with its arcs and glow, at 40 a pixel, so the unit is never covered while any spot is free;
  - every other unit's ring at 7 a pixel, and 14 for a unit that moves or fights (the action);
  - their names at 4, the card's own unit's name at 20, and the chapter's spot (`at`) at 3;
  - the panels (the drawer, the clock, the caption, immersive mode's way out) at 100, dearer than the unit;
  - how far the spot was pushed or slid, and how long the leader runs, dearer the longer it runs, so a far spot wins
    only to clear a crowd;
  - a slight lean to the east and the south, so equal sides choose the same way every time.
- **The side in use is sticky.** The side the card stood on last frame scores 0.8 of itself, less 1500, so the card
  does not hop as units move. It still eases to its new place at the same rate as before.
- **The room is the window above the bar,** not the one clear rect. The panels are things to keep off, so the card can
  sit under the clock or beside the caption where the map shows. Bastogne's long card names first showed why: the one
  clear rect had no spot that missed the unit.
- **A leader line** in the ring's halo and colour runs from the ring's edge, with a dot there, to the card's nearest
  point. It is drawn on the map's own canvas, after the arrow, and fades with the card. When the arrow shows (the unit
  out of sight), there is no leader.
- **The ring is a circle round the whole body.** Its centre is the body's middle, and its radius takes in the body's
  corners plus 8 px, never under 18 px. It has a soft glow inside, a solid ring in the skin's halo and line, and three
  arcs just outside it. The arcs turn once in 8 s, and the whole ring breathes once in 3 s, its glow and a 4% change in
  size. The skin's `ring` colours and glow (ADR-0032) are unchanged. The flat map draws it over the units. The tilted
  view draws it on the ground, where it lies flat round the unit like a marker on the pitch.
- **Reduced motion turns the movement off.** Under `prefers-reduced-motion: reduce` the ring does not turn or breathe.
  It holds at the top of the breath. The card still eases to its place, as it always has.
- **A click anywhere closes the card,** however it was opened: on the bare map, the drawer, the clock, the caption, the
  bar or their buttons, Play included. A click on the card keeps it. A click on a unit hands the card on, and a name
  in the story does the same. A drag or a pinch of the map does not close it, and nor does the mouse wheel. Esc keeps
  its order from ADR-0032: the drawer first, then the card.
- **The controls that change only how the moment is seen keep the card:** immersive mode's way in and out (ADR-0033
  keeps the card across it), Settings and its gear, and full screen. A literal "anywhere" would have closed the card
  on the Immersive button, which ADR-0033 promised to keep.
- **The card is frosted glass.** Its background is the skin's paper at 80% to 60% cover, down a diagonal gradient, over
  `backdrop-filter: blur(14px) saturate(1.25)`. It has rounded corners, the skin's frame, a deeper shadow and a light
  inner edge. A browser without `backdrop-filter` gets the solid paper.

## Consequences

- At Lexington Green, Parker's card stands north of the Green on a 44 px leader, clear of Parker's company, Parsons
  and Pole. The `unit-card.cjs` journey checks this, and measures busy moments in five battles. In those, the card
  covers none of its own unit and no panel. The worst case is Antietam at 6:30, where it covers part of one other unit.
- A card on a crowded field can stand up to 340 px off its unit. The leader line shows which unit it belongs to.
- `fg.state().card` gives the ring and the side for the journeys, and `fg.rings()` gives every unit's ring on the
  window.
- The scoring runs every frame: 96 spots against every unit's rect. With 100 rects it takes about 0.03 ms a frame
  in Node on the Mac mini.
- `measureSafe` no longer keeps a separate rect for the card in immersive mode.
