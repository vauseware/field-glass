# ADR-0054 — Flights and airborne landings on the sheets

**Status:** accepted, 2026-12-18.

## Context

The seven-second pass in [ADR-0053](0053-aircraft-on-the-sheets.md) could end in view.
The sheets also lost the walk from the landing to the unit in [ADR-0011](0011-airborne-drops.md).

## Decision

Keep the seven seconds between strikes. Give each flight its own pass number so the
next flight can enter while its predecessor flies out. After the last burst, only
flights already in view continue. A seek starts with a fresh picture.

Draw a representative group of transports along each run. Use battle time for the
whole lift so the same moment always shows the same tow, release, landing and rally.
The plan uses the chapter rate at the drop to set the speed. This replaces the live
rate in [ADR-0013](0013-gliders-at-the-transports-pace.md). The glider decelerates
and turns on approach. A parachute leaves its transport and drifts to a point in
the zone. Each surviving group walks to its place in the unit's first visible key.

Cast the outline of each aircraft and canopy onto the elevation grid along the
sheet's north-west light. Sample along the wings so slopes change the shadow.
The aircraft keeps its shape.

## Consequences

The number of sprites, flight heights and individual tracks illustrate the recorded
lift. The unit keys still decide when each unit appears and how many men it has.
The replay speed, sound spans, Follow and battle data stay unchanged.
