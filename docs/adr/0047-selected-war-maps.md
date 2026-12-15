# ADR-0047 — Five maps and a place to read the account

**Status:** accepted, 2026-12-14.

## Context

The reader needs to find a chapter, follow the account and check a place on the map
without losing the clock. The old drawer repeated material above the chapter list.
It also changed the type and colours just when the reader had the most to read.

## Decision

Keep the reader beside the person going over the battle afterwards, as in
[0045](0045-sidi-bou-zid-situation-map.md). Use the choices Dave made in
[the paired studies](0046-paired-map-studies.md) on ordinary battle links.

| War | Choice | Map |
| --- | --- | --- |
| Revolution | A | The engraved folio |
| War of 1812 | A | The navigator’s chart |
| Civil War | B | The relief atlas |
| First World War | A | The trench sheet |
| Second World War | A | The situation map |

Show a recorded chapter on the start screen so the reader sees the map before choosing a
battle. Keep the war timeline from 0005. Each war uses its map's ink, type and colours in
the margin from the opening page through the outcome.

Keep the clock and playback speed together above the account. Chapters uses that same
margin. Show the current passage in the list, with the other titles and times close at hand.
List only makes long battles quicker to scan. Put the forces and outcome under Details
and keep Sources one click away. Opening the panel leaves the map in place.

## Consequences

This extends 0045 beyond Sidi Bou Zid and replaces the opt-in rule in 0046. For the
default maps it replaces the opening camera move in 0009, the lower third and drawer
in 0014–0015 and the placement of speed and controls in 0020–0021. The map stays
north-up and fitted until the reader moves it. Expanding it keeps it flat.
Explicit `?theme=` links retain the previous player and its tilted view.
Both designs remain available through `?study=` for comparison.

The clock, positions, chapter text and outcomes still come from the same replay.
A change of map adds no observations to the record. The Sidi Bou Zid mix stays
specific to that battle.
