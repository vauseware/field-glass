# ADR-0035: The clock hurries after a narrated line

**Status:** accepted, 2026-12-09

## Context

Every war was narrated in #285. Dave then heard a chapter's line end, and minutes pass with no voice before the next
line (#297). The audit measured the whole set on 2026-12-09: speech was 304 of 1,117 minutes of play, or 27%. The
median gap between one line and the next was 39 seconds. 832 of 908 gaps were over the 6-second limit, and the
longest was 416 seconds.

The gaps come from long chapters, not short scripts. Kasserine's "The Leicesters' ridge" covers eight hours of battle
at 60× and is 454 seconds on screen, with a 38-second line. Units move all through it, so Time-lapse never cuts in.
More script cannot close the gaps: about 800 minutes of silence would be hundreds of thousands of characters.

A faster `speed` for each chapter closes them too, but it takes about 650 edits, and it also hurries the map while
the narrator speaks. The spec already slows the clock while a line plays, so that the line fits. The gap is the
opposite case. Dave chose a clock that hurries after the line, at up to four times the chapter's pace, so that the next
line starts within 20 seconds.

## Decision

- **After the line, the clock hurries.** With Follow on and the chapter's own speed, once the chapter's line has ended,
  no joined line waits, and a one-second beat has passed, the clock runs at the rate that brings the next chapter 20
  seconds after the line ended. The rate is at least the chapter's speed and at most four times it. It eases in over
  one second, and the next chapter resets the speed as before. The closing chapter hurries the same way to the
  battle's end.
- **Time-lapse is not shortened.** A quiet stretch already runs at the battle's `lapse` rate, so the rate is worked out
  on the busy part of the rest only. A joined chapter's line counts from where it starts, as the line before it ends.
- **One rule in `sim.js`.** `HURRY` holds the 20 seconds, the cap, the beat and the ease. `hurryRate` and `hurryAt` give
  the rate. The page, the start screen's runtimes (`playTime`) and the audit's dead air check (`chapterSeconds` with
  each chapter's line) use the same rule.
- **It reads like Time-lapse.** While the clock hurries, the speed under the clock reads `»` and the rate in the
  accent.
- **Only for a line that was read.** A chapter with no file, a line that could not play, the Narration slider at zero,
  Follow off, a speed the viewer picked, a scrub or an arrow key: the clock keeps its pace.
- **The audit's limit is 22 seconds** (`narration.json` `audit.maxAir`): the 20 seconds, each file's edge silence, up
  to 0.8 seconds at each end, and the ease-in.

## Consequences

- Play is about 45% shorter. The Somme falls from about 50 minutes to 22, and every runtime on the start screen
  changes.
- 202 gaps stay over 22 seconds, in chapters too long for four times. Each is fixed with data: a faster `speed`, a
  moved `t`, or a new chapter with its own line. Or Dave accepts it as a quiet stretch.
- Units move up to four times faster between lines. Follow looks ahead at the hurried rate, so the camera keeps up.
- A script that tells events ahead of its chapter's clock is not fixed by the hurry. #297 lists those.
