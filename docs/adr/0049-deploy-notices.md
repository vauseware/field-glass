# ADR-0049 — Let the viewer choose when to reload

**Status:** proposed, 2026-12-14.

## Context

A tab can play a long battle across a deploy. A forced reload would cut off the narrator.
The clock can also run ahead of the chapter the viewer hears.

## Decision

Stamp the static page and `version.json` with the same content hash and notes.
Compare the running page with the latest build while the tab is visible. Leave play and
focus alone. On Reload, save the displayed chapter and play state in the current history
entry. Read and clear them once, leaving the link and Back button unchanged.
Look for the chapter by title in case its time moved. If the title changed or repeats,
use the chapter at the saved time.

## Consequences

A second deploy during a visit can offer a fresh update. A new tab knows what the browser
last loaded from local storage. An old tab still compares against its own build.
Notes stay in order in `changes.txt` so a count identifies which ones a visitor has read.
