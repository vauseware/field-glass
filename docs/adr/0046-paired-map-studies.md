# ADR-0046 — Compare two maps for each war

**Status:** proposed, 2026-12-14. Applies only to the ten study links.

## Context

Sidi Bou Zid put the viewer at a table after the battle. A fixed sheet let the reader go back
to a hill long after the account had moved on. It also put the speed control out of sight.
We want to try that same seat across the five wars and keep time and speed together.
Putting two designs on the same ground at the same instant makes the differences easier to judge.

## Decision

Keep the existing defaults. In the studies, extend the flat sheet in [0045](0045-sidi-bou-zid-situation-map.md)
to every battle. This replaces the presentation in 0002, 0004, 0006–0008 and the view and
reading decisions listed in 0045 for those links. Both designs show the whole square, north up.
The clock, date and speed stay above the cover, chapter list and account. The speed selector
shows the running rate rounded for reading, including time-lapse. When paused it shows the
selected speed. A narration hold can keep the clock still at that setting.

A explains a convention of the drawing in the margin. B lets the reader move a west–east
section up and down the map. The dot follows the pointer. The trace spans the full sheet,
with heights in metres scaled to the range of the terrain grid. Height is exaggerated. The
grid describes modern ground and can disagree with a shoreline in the account. To keep modern
piers out of historical water, draw the outer edge of the combined water masks.

Use the battle's recorded sides and keys. Signs have a fixed size. A solid underline means
firing or skirmishing and a broken one means rout. A stroke through a sign means surrender.
A dashed track stops at the sign and runs back up to one hour through the replay. A dot marks
a position too crowded for a sign. Use the card for details.

For 0011, 0013, 0024–0026 and 0031, use a sign for a ship unit, an outline for an active landing
or drop area, an arc for a cave mouth and a dashed circle for an attack area. The sheets omit
aircraft and individual landing craft. They give no new location to troops still hidden. The
existing battle selects the mix. The studies make no decision about the next tilted view or
audio timing. ADR-0001 still governs every replay.

## Sources and limits

The [gallery](../map-studies/index.html) links to period sheets at the Library of Congress.
The art is drawn from the battle files. No map image is part of a replay.

- The [Guilford plan](https://www.loc.gov/resource/g3902g.ar151600/) suggested the repeated tree
  crowns and short ranks. The [Yorktown manuscript](https://www.loc.gov/resource/g3884y.ar146600/)
  suggested a wash under fine ink. The green elevation bands are a new reading aid.
- The two plans of New Orleans put the [river](https://www.loc.gov/resource/g4014n.ct007413/)
  and the [lines across the fields](https://www.loc.gov/resource/g4014n.ct011149/) in the foreground.
  The compass web and letterpress treatment are design choices. The bearings show no route.
- Compare the spare roads of the [Gettysburg sketch](https://www.loc.gov/resource/g3824g.cwh00159/)
  with the denser [printed map](https://www.loc.gov/resource/g3824g.cw0325000a/).
- The [trench sheets](https://www.loc.gov/resource/g5831s.ct011982/) suggested the contrast between
  a faint base and strong works. The blue print reverses that contrast. The local grid measures
  metres from the map centre. It cannot supply a historical grid reference.
- The [12 August 1944 sheet](https://www.loc.gov/resource/g5701s.ict21068/) suggested the overprint.
  B lights the elevation grid from the northwest. The film edges and grey tones are illustrative.
  The view carries no evidence from aerial photography.

## Consequences

The [browser journey](../../.claude/skills/verify-field-glass/journeys/map-studies.cjs) reads the
gallery links and captures each pair paused at the same clock. It checks the rate, visible unit
count and space for the account. The gallery stays in the source checkout. Only an explicit study
link loads the extra drawing code.

On the ordinary Sidi Bou Zid link at 14:50 on 15 February, both studies measured 0.23 ms per frame
at DPR 1 in Chrome on Apple Metal. The [earlier main measurement](../sidi-bou-zid.md) was 0.56 ms.
The layers took 42 ms for A and 25 ms for B against 48 ms on main. On the Somme at 07:33 the
studies took 0.28 and 0.27 ms per frame. The motion audit covers the shared Follow camera and
formation dots. These fixed sheets use neither.

The cost of fitting the whole field is clearest on the Somme. A reader needs to zoom to separate
neighbouring formations. Next, test the chosen drawings with a reader following a named unit
through the crowd and back out to the full field.
