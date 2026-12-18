# ADR-0056 — Naval salvos on the sheets

**Status:** accepted, 2026-12-18.

## Context

[ADR-0025](0025-amphibious-landings.md) puts naval gunfire on the target.
That covers the bombardment at Iwo Jima from beyond the map. At Omaha the
record also puts individual destroyers off the beach. The reader should be
able to follow a shell from a ship's gun to the strongpoints.

## Decision

Give a ship's firing key an optional shore aim point in map metres. Keep it
through turns and changes of station until fire stops or the aim changes.
The same key works for the ships drawn as artillery in earlier battles.
The battle author chooses the point from the recorded area of fire and
marks any inference in the generator.

Where an active gunfire area has the same centre, use its spread and
salvo size for the ship. Draw that area's bursts independently only while
no ship on the map is firing at it. Favour dry ground within the area,
including on a narrow island or a shore with a moving tide.

Use seconds of play for the spacing and flight of representative salvos.
Hold the launch point as the ship moves. Let shots in flight land after
the last discharge. Pause freezes the picture and a seek clears old shots.
Reduced motion holds a still salvo.

## Consequences

The bursts illustrate the bombardment. They change no unit strength,
position or state. The replay clock, sound mix and narration stay as recorded.
