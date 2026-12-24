# ADR-0066: Wait for a wider window before starting the atlas

**Status:** accepted, 2026-12-24

## Context

ADR-0012 allowed visitors to dismiss the notice and try a replay on a phone. The maps and controls
are hard to use in that space. A saved dismissal also hid the advice on later visits.

## Decision

Replace the banner exception in ADR-0012. At 640 pixels wide or less, show the notice and offer
to copy the full URL. Wait for a wider window before starting the atlas. Use a split desktop view
to check the notice. Phone layouts remain out of scope.

## Consequences

Narrow desktop windows also show the notice. Widening the window lets the original link open.
The old dismissal setting no longer applies.
