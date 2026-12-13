# ADR-0044: The black-powder wars have a far rumble too

**Status:** accepted, 2026-12-13

## Context

Dave listened to the scripted sounds on 2026-12-13. He said there is still a lot of silence while the action goes
on. Lexington and Concord was his example: the militia chase the regulars back to Boston, fighting the whole way.

The data marks that fighting. From Meriam's Corner to the turn for Charlestown, units are marked firing for every
minute of every chapter. But a battle whose cues name takes plays no chance events of guns, ships or small arms
(ADR-0038), and today every battle has cues. So a chapter sounds only when the narrator reaches a cue's words, and
each take plays once. In the chapters where the map shows fighting for at least half the time, the takes fill about
a third of the narration across all battles. In Lexington's Menotomy chapter, the hardest fighting of the day, one
9 s volley plays in 27 s of narration. "The turn for Charlestown" has no take at all.

The World War battles have a bed under that fighting: the far rumble of ADR-0027, recorded distant guns that rise
and fall with the weight of fire on screen. ADR-0027 left the black-powder eras out only because they had no
recording for it, just the audition page's synth rumble, and no synth plays in the mix.

## Decision

- **The far rumble plays in every era.** `rumblePool()` takes the era's unparked `field` takes with a file, in the
  black-powder eras as in the World Wars. In `flintlock` and `percussion` those are recordings of massed musketry
  and cannon heard from far off. A synth entry still never plays.
- **Nothing else about the rumble changes.** It is held, it follows the weight of fire on screen (`fight`, full at
  1.5), it is dark (700 Hz) and centred, its fader is the rumble's (−9 dB), and fire off screen adds nothing.
- **The audit counts it.** `needs()` lists the far rumble for every battle with units: `far guns` in the World Wars,
  `far fire` in the black-powder eras. A thin pool shows in `npm run audit:sound` and on the studio's Finish tab.
- **ADR-0038 stands.** The rumble is a held layer, which ADR-0038 already lets play in a scripted battle. The chance
  events stay silent there, and the scripted takes stay the story's sounds.

## Consequences

- Fighting on screen is never silent once an era has `field` takes. The scripted takes play over the bed.
- With no `field` take an era plays nothing, as before, so this change is safe to ship before the takes.
- The black-powder takes are proposals until Dave hears them in the studio.
