# ADR-0058 — A longer gap while units move

**Status:** accepted, 2026-12-18.

## Context

ADR-0050 ends each chapter soon after its line: at most four seconds on still ground, and one second more
for each ten seconds of action, up to twelve. A chapter with a long march under a short line then runs the
clock fast to finish. Units race across the frame. Dave, 2026-12-18: a chapter does not have to fit its
narration by speeding up time, and troops racing at high speed look wrong.

At Bastogne's "Three teams" the columns crossed 11% of Follow's frame each second while the line was read.

## Decision

While units move, the gap after a line may grow to thirty seconds.

The gap grows by one second for each three seconds that a unit moves at the chapter's pace, after the last
timed phrase. It starts from the four seconds of still ground and stops at thirty. A chapter with more
movement than that is still compressed, to its line and thirty seconds.

One second for each second was measured first. It cut the racing chapters to 122, but all the replays
together ran 10 h 46 min and 523 gaps passed the dead-air limit. One for two gave 129 and 412, and one for
five gave 157 and 108.

Nothing else in ADR-0050 changes. Still ground keeps the four-second gap. Action with no movement, such as
a firing line, keeps the twelve-second target. The limit of eight seconds for a unit to cross the map, the
limit of one battle day per second, and the timed phrases all stand.

`PACING.moving` in `sim.js` is the thirty seconds, and `PACING.share` the three.

## Consequences

Measured on all 51 battles, before and after:

| | Before | After |
|---|---|---|
| All replays, end to end | 7 h 22 min | 9 h 26 min |
| Chapters where a unit crosses more than 8% of the frame a second | 196 | 145 |
| Gaps over the audit's dead-air limit of 22 seconds (`audit.maxAir`) | 0 | 247 |
| Timed cues that miss their words | 0 | 0 |

- Every battle but Chattanooga plays longer. Gettysburg goes from 884 to 1251 seconds.
- At the old dead-air limit of 22 seconds the narration audit reports 247 gaps. `audit.maxAir` is now 31
  seconds: the thirty-second gap and the one-second beat. No gap passes it.
- 145 chapters still race. A lower chapter `speed` now slows the units, up to the thirty seconds; under
  ADR-0050 it did not.
- The tools read the clock at the nearest step. Rounding down read one frame early, which reported a hurry
  that the page does not have where a chapter ends on a lapse.
- The start screen's running times come from the same clock, so they change with it.

This replaces the gap target in ADR-0050 for chapters where units move.
