# ADR-0048 — Elevation on all five maps

**Status:** accepted, 2026-12-14.

## Context

The square maps in [0047](0047-selected-war-maps.md) already fit the height of the window.
At 1536 × 830, hiding the margin and bar enlarged the map from 728 to 786 pixels across.
The caption then covered part of the southern edge. The Civil War atlas already showed
the slope under the pointer without moving the map or covering the ground.

## Decision

Keep the account beside the map. All five wars and both comparison designs use the atlas's
west–east profile. Move the illustrated reading tips to the legend. The plot spans the
whole sheet at every zoom. It exaggerates height to show small changes in relief.
The readout gives the elevation in metres from the modern terrain grid.

This replaces the expanded flat view in 0045 and 0047 and the choice of margin in 0046.
Full screen, dragging, zoom and fit remain. On a sheet the I key does nothing and an old
`,immersive` link keeps its time and other flags. The earlier animated player on `?theme=`
links retains its controls and [tilted view](0028-immersive-mode-in-3d.md).

## Consequences

The profile shares the account's space with Chapters. Close Chapters to see it.
As on the atlas, windows 650 pixels high or shorter give that space to the account.
The profile shows one slice of the ground. Its horizontal scale stays fixed as the
pointer moves and its vertical scale depends on the range of heights in that battle.
