# ADR-0018: Follow action on the clock card

**Status:** accepted, 2026-11-14

## Context

ADR-0014 put the clock, the speed and the Time-lapse switch in the clock card at the top right, and Follow the action
in Settings beside Chapter titles, Captions and the volume sliders. Follow is a time control: it decides what the
camera shows as the clock runs, as Time-lapse decides how fast the clock runs. Dave's father watches on a laptop
without help, and he should find every time control in one place. Issue #133 asked for that.

## Decision

- **The clock card** holds the clock, the speed, and a column of two switches: **Time-lapse** (`t`) and under it
  **Follow action** (`f`), in the same switch dress.
- **The switch keeps its id,** `#follow`, its key and its on-by-default state. Only its place and its label change.
- **Settings** holds Chapter titles, Captions and the three volume sliders.

What this changes in ADR-0014:

- Settings no longer holds Follow the action. It moves to the clock card, renamed Follow action.

## Consequences

- The clock card is one switch taller: 94 px, up from 59. Its top and bottom padding shrink from 6 px to 2 px, so the
  chrome still covers at most 22% of a 1536 x 830 window: 21.8% on Antietam at 8 AM, up from 20.4% (`chrome.cjs`).
- The card ends 463 px above the caption strip at 1536 x 830 and 333 px at 1280 x 700 (`chrome.cjs`).
- The card carries `data-clear`, so the camera already frames the map below it.
