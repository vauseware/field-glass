# ADR-0032: A bare battle link opens on a click-to-start cover

**Status:** accepted, 2026-12-09

## Context

A battle link loaded straight into the browser, such as `#cowpens`, opened paused with the info drawer open, and the
opening shot waited for the first Play (ADR-0009). A battle chosen on the start screen plays at once. Dave wanted a
direct link to get the reader into the battle too (issue #296).

Browsers block sound until the reader clicks or presses a key on the page. So a bare link cannot start the opening
with narration and battle sound on load. The choices were a silent start, with sound joining on the first click, or a
cover that waits for that click. Dave chose the cover (#296, "Decisions (9 December 2026)").

## Decision

- **A bare link opens on a cover.** The cover is the opening shot held at its title: the whole map, the battle's name
  over its date at full strength, and "Click to begin" under the date. The panels are hidden and the drawer is shut.
  The clock is still and nothing sounds.
- **The first click, or any key but Esc, runs the opening on from the title**, with narration and sound, as the start
  screen does. That input does nothing else, so Space plays rather than pausing, and a click picks no unit. A scroll
  or Esc leaves the cover up, because neither lets a page start sound.
- **The cover is the opening, held.** It is the same `opening` object with a `cover` flag and a hold at the end of
  the title's fade in, so it reuses the title's look in every skin. The click starts the opening again from that
  moment, and the landing is worked out then, against the panels as they are at that time.
- **Links with a time or a flag keep their behaviour.** `#cowpens@07:45` opens paused with the drawer open, and the
  screenshot flags work as before. Play never runs the opening any more, so the first-Play rule in ADR-0009 goes.
- **Back and Forward** into a battle reload the page on its bare link, so they show the cover too.
- **No `,pause` flag.** Every journey and tool that wanted the old paused open now loads the battle's start time.

## Consequences

- A bare link costs the reader one click before the battle, and the title is already up when they click, so the
  opening after it is 2.2 s shorter than from the start screen.
- A resize on the cover builds the cover again, where a resize during a running opening ends it.
- The All battles button, Play and the drawer cannot be reached on the cover. The first click takes the reader into
  the battle, and they are all there once the opening ends or is cut short.
