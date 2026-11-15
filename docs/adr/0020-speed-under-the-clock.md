# ADR-0020: The speed under the clock, level with Time-lapse

**Status:** accepted, 2026-11-14

## Context

ADR-0018 left the clock card one row of three parts: the clock (dial, time over date), the speed, and a column of two
switches, Time-lapse over Follow action. Each part had its own height and baseline, so nothing lined up. Issue #140
asked for the speed under the clock.

## Decision

- **The clock card has two columns.** On the left the clock, and under it the speed, its `10×` in line with the time.
  On the right, past a hairline, Follow action over Time-lapse: the reverse of ADR-0018.
- **Two rows.** The clock sits level with Follow action and the speed level with Time-lapse, each row 44 px. The two
  controls of how fast the clock runs share a row.
- **The lapse readout hides the speed's arrow.** `» 7200×` runs wider than the speed's own text, so the arrow would sit
  on it.

## Consequences

- The card is 103 px tall, up from 94, and about 90 px narrower. Its top and bottom padding go back to 6 px from
  ADR-0018's 2 px: with 2 px the time touched the frame of the Civil War skin.
- The chrome covers less: 21.2% of a 1536 x 830 window on Antietam at 8 AM, down from ADR-0018's 21.8% (`chrome.cjs`).
  The card ends 453 px above the caption strip at 1536 x 830 and 323 px at 1280 x 700.
