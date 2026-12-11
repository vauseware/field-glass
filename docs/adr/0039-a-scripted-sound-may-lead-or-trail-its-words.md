# ADR-0039: A scripted sound may lead or trail its words

**Status:** proposed, 2026-12-11. Dave asked for it while auditioning the scripted sounds in the sound studio.

## Context

A scripted sound plays as the narrator speaks its cue's first word (ADR-0038). That moment is found by forced
alignment, and it is right for the clock. It is not always right for the ear. A volley that starts on the word "fired"
covers the word. A drum that the line is about to name reads better a beat early. Some takes have a slow start, so
their loud part lands late.

Dave wants to move a sound forward or backward against the script, one sound at a time, by ear.

## Decision

A cue may carry `shift`, in seconds. Its take sounds that long after the cue's words, or before them when `shift` is
negative. The most is 5 seconds either way (`CUE_SHIFT` in `sim.js`). A cue with no take has no `shift`, and zero is
left out.

`shift` moves only the sound. The cue's words still anchor the clock where they are spoken, so the map keeps to the
narrator as before. A sound shifted to before its line starts plays as the line starts.

With no line read, a cue sounds as the clock passes its `t`, as before. `shift` is real seconds against a voice, and
there is no voice then, so it does not apply.

## Consequences

- The sound studio sets `shift` from the bench and plays the result under the narrator's line before it is saved.
- `studio.py` adds a `shift` argument to a battle's `cue()` helper in `make.py` the first time that battle needs one.
- `validate` refuses a `shift` with no take, a zero, or one past the limit. The sync audit is unchanged: it measures
  the words against the action, and `shift` moves neither.
