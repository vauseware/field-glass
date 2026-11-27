# ADR-0022: Panels never cover the chapter's focus, and map furniture keeps to the right edge

**Status:** accepted, 2026-11-15

## Context

On Fort Fisher, 13 January, Dave saw two things cover the action. The scale of feet and its north arrow sat near
the middle of the map, beside the caption. The caption itself covered the fort's units.

The scale moved to the middle because the gunboats stood in the window's bottom right corner. `freeCorner` then fell
back to the corner of the clear rect, which on a wide window is the space above the caption.

The caption covered the fort because the action box for "The landing" spanned almost the whole map: the fleet, the
fort's guns, Battery Buchanan, the reinforcements marching up from it, and a focus that reached 800 m past the north
edge of the sheet. Follow never zooms out past the map filling the window (ADR-0006), so a box that big cannot fit in
the clear rect. Follow then centred the box and gave way to the map's edges, and the fort ended up under the caption.

Dave set the rule: the map scale, the compass and the captions never cover the action.

## Decision

- **Map furniture keeps to the right edge.** `freeCorner` tries the bottom right corner above the bar, then the top
  right corner under the clock. It slides each one left along its edge, no further than the window's middle, until
  it is clear of every panel and unit. When no edge spot is clear, the skin does not draw it.
- **The focus stays clear of the panels.** `actionBox` stops the chapter's focus at the map's edge, because nothing
  happens off the sheet, and passes the focus on as `core`. When the whole box does not fit the clear rect along an
  axis, `followAim` keeps `core` inside the clear rect along that axis, then gives way to the map's edge so no bare
  paper shows beside it. The box's outskirts are what get cropped, and they may pass under a panel.
- **Follow still never zooms out past the map filling the window.** Dave chose this over a camera that pulls back
  until the whole box fits, which would make every mark smaller than the skins draw for.
- **Fort Fisher's "The landing" points at the fort and the fleet**, `[1100, 250]` with a 1400 m view, not at the
  empty beach north of the fort. The landing itself is off the sheet.

## Consequences

- A chapter's `at` and `view` now matter more: they are what the caption must not cover. A focus aimed at an empty
  place keeps that empty place clear and can push the real action under a panel. Aim each chapter at the units its
  text is about.
- A unit far out on the box's edge can still pass under the caption. On Fort Fisher at 1536×830, the Mound Battery
  and the column from Wilmington do on 13 January.
- The motion audit (`tools/motion-audit.mjs`) is about flat across all battles: camera jolts 212 to 205, aim jumps
  1189 to 1216.
