# ADR-0016: Follow holds its frame, and formations change over time

**Status:** accepted, 2026-11-14

## Context

Issue #127 asked for a design pass on how troops move. `tools/motion-audit.mjs` plays all 25 battles as they open
(Follow and Time-lapse on) and found three faults, each with one cause:

- **The camera jolted and pumped.** Follow aimed at the action box of each frame. A unit that started or stopped
  moving changed the box at once, and the camera's ease started at full speed. Follow also looked ahead four seconds
  at the clock's present rate, so the look-ahead grew sixfold or more the moment Time-lapse cut in and shrank when it
  cut out. The audit counted 3,722 jolts and 567 zoom reversals within 20 seconds of the one before.
- **Dots jiggled inside units.** A unit's dots were laid out by a whole number of files. Each dot of men lost changed
  that number, and every dot in the rear rank slid one place. The audit counted 255 such hops a minute of play.
- **Formations snapped.** A unit's state is a step: at the key, a column eight metres wide became a line 140 metres
  wide in one frame.

ADR-0001 stands: a unit's position at any time is the record, and nothing here changes it.

## Decision

- **Follow holds a frame.** The frame is the action box with a margin of 15% of its longer side. Follow keeps it
  while the action stays inside. It frames afresh when the action pokes out, or when the action has filled less than
  55% of the frame for four seconds. `sim.js` `followBox` holds the frame between calls.
- **The camera is a spring.** `easeCam` moves the camera as a critically damped spring, so it gathers speed and sheds
  it. A new aim never starts it at full speed.
- **Follow looks four seconds of play ahead.** `lookAhead` walks the quiet and busy stretches as `advance` does and
  returns the battle time those four seconds will cover. It is continuous when Time-lapse cuts in or out. The action
  box takes every stretch between keys that overlaps that time, at both ends of the overlap, in place of five samples.
- **Each dot keeps its place.** A line fills file by file and its file count follows the strength without rounding,
  so a line that loses men closes up smoothly. A column or a rout keeps its files and loses its last rank.
- **A formation changes over time.** The dots walk from their places in one formation to their places in the next,
  over 60 battle seconds, or three seconds of play at the rate the clock then runs if that is longer. A formation is
  complete at the key that records it, so the change runs before that key, as a turn does. A unit breaks at its key
  and never before, so a change to `rout` or `surrender` runs after it. No change reaches past the keys that hold the
  unit in one state.

## Consequences

- Over all 25 battles the audit counts jolts, zoom reversals, hops and snaps before and after; the pull request for
  #127 gives the numbers. `motion.cjs` in the verify skill records the real page's camera for one stretch of a battle.
- The camera sits about 1.3 times further out than the tight fit, which is the margin. The action is outside the
  window as often as before.
- A state change bracketed by two keys a minute apart still changes in that minute, however fast the clock runs.
  Battles that play at 300× show those as quick changes. Widening the bracket in the battle's data slows them.
- The opening shot (ADR-0009) lands on the held frame. `tools/formal/opening-landing.mjs` now runs the page's own
  `followBox` and `lookAhead` and checks that the first playing step keeps the frame.
- Map edges were not extended. The held frame and its margin steadied the edge cases, such as Sidi Bou Zid's
  counterattack, without more terrain.
