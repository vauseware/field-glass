# ADR-0050 — The replay sets the pace

**Status:** accepted, 2026-12-14.

## Context

On the five maps in ADR-0047, dragging the map switched off Follow. That also stopped
the clock from waiting for the narrator. At Chickamauga the last chapter starts at the
end of the battle, so stopping the clock there skipped the line entirely.

The old audit counted 201 gaps over 22 seconds. It left out the spoken cues. The old
runtime model left out waits for the voice. Neither measured the replay people saw.

## Decision

Show the rate beside the clock. Remove the speed menu, Time-lapse switch and T shortcut
from the flat maps. Framing has no effect on timing. The earlier animated views keep
their controls. At default settings both players use the same clock.

Each recording sets the clock through the last timed phrase. After that, or from the
start of a line with no timed phrase, fit the remaining battle time around the remaining
words. Leave a second after the line unless the next chapter joins it. A closing note
at the final time plays over the final frame. Replay and Outcome wait for it.

Aim for at most four seconds between recordings on still ground. Add a second for
each ten seconds of action at the base pace, up to a twelve-second target. Split the
remaining time at changes of activity or unit velocity. Give the fastest visible unit
in each stretch at least eight seconds per map width on average. Allow at most one
battle day per second on average. Both limits take priority over the gap target.
Ease between rates while keeping every timed phrase at its recorded position.

Use the whole fitted map as the measure even when the viewer zooms in. Turning down
the voice on the flat maps keeps the same clock and caption marks. A seek interrupts
the current line. No historical time, position or outcome changes.

## Consequences

This replaces the fixed hurry in ADR-0035, the clock between cues in ADR-0038 and
the speed controls on the maps in ADR-0047. The player, runtimes and audits share
`chapterClock` in `sim.js`. The script budget still measures room at the base pace.
