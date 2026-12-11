# ADR-0040: A take may set its own fades, and a cue may hold its take round a loop

**Status:** accepted, 2026-12-11. Dave asked for both while finishing the scripted sounds in the sound studio.

## Context

Every take was cut with 50 ms fades at each end (`export_pools.prepare`). Dave found the takes start and end too
abruptly: a long rumble or a crowd needs to swell in and die away over a second or more. He also wants some sounds to
go on for a while, longer than the take: fifes and drums under a whole sentence, or rain. A take is at most 10 seconds
(30 for aircraft), and a scripted cue played its take once.

## Decision

- **A take may have `fade`,** `[in, out]` in seconds, each from 5 ms to 5 s. The cut bakes them into the file, so the
  game needs nothing new to play them. A take with no `fade` keeps 50 ms at each end. `apply_trims.py` cuts again when
  only the fades change.
- **A take may have `loop`,** `{ a, b, x }` in seconds of the take: the loop's start, its end, and the crossfade
  between them. The loop is at least two crossfades long. When the take is cut again, the loop moves with the cut, and
  is dropped if the cut leaves it out.
- **A cue may have `hold`,** from 2 to 120 seconds, and only with a take. `sound.js` `loopPlan` turns the take, its
  loop and the hold into spans: the take from its start to the loop's end, the loop again and again, and last the
  loop's start to the take's own end, so its tail closes it. Each span crossfades into the next with equal-power curves
  (`fadeCurve`) over `x` seconds. It runs at least the hold and less than one more pass over it. A cue that holds a take
  with no loop plays the take once, and the check fails it.
- **The sound studio sets all three.** The editor has Fade in and Fade out under the wave, drawn as ramps from the
  marks, heard with Play selection, and baked by Cut to the marks. Its Loop row sets the loop start and end at the
  playhead in the Take view, and the crossfade. Play looped plays the take as the game holds it, and Save loop writes it
  to the take. Each cue has a Hold box, saved to `make.py`. Under the narrator plays a held cue as the game does.

## Consequences

- No take has `fade` or `loop` yet, and no cue has `hold`, so every battle sounds as it did.
- A held take is one scripted voice that lasts longer. It still skips the director's budget, as every scripted sound
  does (ADR-0038), so a long hold under a busy chapter can pile up sound. Dave judges that by ear.
- A loop is set by ear in the studio. A loop whose ends do not match in level or pitch is heard as a pulse at each
  pass, and the crossfade only hides part of it.
