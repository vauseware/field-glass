# ADR-0053 — Aircraft on the sheets

**Status:** accepted, 2026-12-18.

## Context

[ADR-0052](0052-the-flat-sheets-are-the-only-design.md) left the target and landing area
on the map. The viewer lost the direction of the attack and the flyby sound lost its clock.

## Decision

Restore the aircraft on the sheets. A small flight stands for a raid or a drop while its
feature is active. The heading and target come from the record. The aircraft spacing,
bursts and smoke illustrate the action. They have no effect on units, losses or Follow.

The flight and its sound share a seven-second pass in real play time. Pause holds the
picture. Seeking starts a fresh pass near the target. Reduced motion holds the flight still.

## Consequences

This revises the aircraft part of ADR-0052. We keep the sheets' dashed outlines and
the existing sound mix. The map needs no particle history or new battle data.
