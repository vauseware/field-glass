# ADR-0039: A scripted sound may be shifted from its words

**Status:** accepted, 2026-12-11. Dave asked for it while finishing the scripted sounds in the sound studio.

## Context

A cue's take plays on the first of its words (ADR-0038). The words are the right anchor for the clock, but not always
for the sound. A volley may sound better a moment before "fired", so the word lands on the crack. A long rumble may
need to start a second after its words, so it does not cover the next phrase. The only way to move a sound was to
pick other words for `at`, and that also moves the battle's clock, which must keep its anchor.

## Decision

- **A cue may have `shift`,** in seconds from -5 to 10. Its take sounds that many seconds before (less than 0) or
  after (more than 0) its words. The clock, `t` and the order of the cues do not change. `sim.js` `cueSecond` gives the
  second of the line the take sounds at, and never a second before the line starts.
- **A shift needs a take.** `validate` refuses a shift on a cue with no take, and one outside -5 to 10 seconds.
- **It holds only while the line is read.** With no line read, a cue's take still sounds as the clock passes its `t`.
- **Every battle's `cue()` helper in `make.py` takes `shift`.** The sound studio writes it there: the timing row on a
  scripted sound moves it by 0.1, 0.25 or 1 second (keys `,` `.` `<` `>`), Enter plays it under the narrator, and
  **Save timing** writes it to `make.py` and regenerates `battle.json`. **On the words** takes the shift out again.

## Consequences

- No battle has a shift yet, so no `battle.json` changed and every battle sounds as it did.
- A shifted take is placed by hand, by ear. If a line is recorded again, its words move with it and the shift stays,
  but a shift made for the old reading may need another listen.
