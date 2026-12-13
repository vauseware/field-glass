# ADR-0043: A scripted take varies each time it plays

**Status:** proposed, 2026-12-13. Dave asked for it: every volley in the Revolution sounded the same.

## Context

A scripted sound plays the take its cue names (ADR-0038). It played the take the same way every time: at rate 1, at
the gain the ear gives it, from its start. The Revolution's battles name a few volley takes over and over
(`common/volley-5` by 52 cues, `volley-4` by 44, `volley-7` by 38, `volley-1` by 18), so a viewer hears one recording
again and again, and notices it.

The layers of the mix already vary each event: guns, ships and small arms play at rate 1 ± 4 % to 5 % and gain ± 2 dB
(`hearLayer` in `sound.js`). Scripted sounds did not.

## Decision

Each play of a scripted take varies a little. `vary` in `sound.js` gives the rate and the gain for one play, from an
`rng`, so the check can test it.

- The rate is 1 ± 3 %. Pitch and length move together, as they do on a real source played faster or slower. The
  range is smaller than the layers' because a scripted take is heard in the open, under the narrator, and is often
  the only sound.
- The gain is ± 1.5 dB, on top of what the ear gives for the cue's unit.
- A take always plays from its start. Many cues time the take's first shot to a word, so a random start would break
  that. No take is marked as continuous fire today, and marking them would need a new manifest field and its check,
  so there is no start offset for any take.
- A held sound (ADR-0040) varies its gain only, once for the whole hold. Its rate stays 1, because `loopPlan` works
  out where each repeat comes in from the take's length at rate 1. One rate scaled through the whole plan would also
  work, but it adds maths to keep right for little gain: a hold is long, so a small change of pitch is not what makes
  it sound fresh.

## Consequences

- The sound log that journeys read (`fg.sound().log`) gives each scripted play its `rate` and its variation in dB
  (`vary`). `scripted-variety.cjs` checks on the real page that one take plays at different rates and gains, and that
  a held sound still holds for its `hold` and no longer.
- The sound studio still plays a take as recorded, so what Dave auditions is the centre of what a viewer hears.
- A shot timed to a word lands up to 3 % of its offset into the take earlier or later. For a shot in the first second
  of a take that is 30 ms at most.
