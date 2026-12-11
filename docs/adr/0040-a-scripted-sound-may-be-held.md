# ADR-0040: A scripted sound may be held

**Status:** proposed, 2026-12-11. Dave asked for it while auditioning the scripted sounds in the sound studio.

## Context

A scripted sound is one take, played once (ADR-0038). A take is at most 10 seconds, or 30 for aircraft and transports.
Some of what a line names goes on for longer than that: drums on the march, a bombardment, rain, a long firefight.
Dave wants such a sound to loop for a while, to hear the loop before he trusts it, and to set where it crossfades.

A held layer of the mix never loops a take (ADR-0027). It fades from one take of a pool to the next. A scripted sound
has one take, not a pool. `loop = true` on a source is no answer either: AAC pads the ends of a file, and the takes
have fades baked in, so a plain loop clicks or dips.

## Decision

A cue may carry `hold`, in seconds, 120 at the most (`CUE_HOLD` in `sim.js`). Its take then sounds for that long.

The take plays once from its start. Before it ends a repeat comes in, and rises as the first falls. The repeat starts
after the take's baked fade in and the fall ends before its baked fade out, so only full-level sound overlaps. The rise
and fall are equal-power curves, so the level holds through the join. This goes on until `hold` seconds have passed,
and the last repeat fades out there. A `hold` shorter than the take cuts it short with a fade.

The overlap is the take's own: `loop` in its manifest entry, in seconds, at most half the take. A take with none
overlaps by half a second. A take's fades are its own too: `fade: [in, out]` in its entry, baked in when it is cut.

`loopPlan` in `sound.js` works out the voices. The game and the sound studio both play from it, so what Dave auditions
is what a viewer hears.

A held sound stops when play stops: on pause, on a seek, and in the opening shot. It does not start again by itself.

## Consequences

- The sound studio sets `hold` on a cue ("Lasts"), the overlap and the fades on a take, and plays the loop.
- `studio.py` adds a `hold` argument to a battle's `cue()` helper in `make.py` the first time that battle needs one,
  and takes it away again when no cue uses it.
- `validate` refuses a `hold` with no take, or one past the limit. The check refuses a `loop` or a `fade` longer than
  half its take.
- A held sound counts as several voices while two repeats overlap. Scripted sounds skip the director's budget, as
  before, so a long hold over a busy chapter adds to the mix. That is for the ear to judge in the studio.
- With no line read, a cue sounds as the clock passes its `t`, and `hold` applies there too.
