# ADR-0065 — What Changed reads the release tags

**Status:** accepted, 2026-12-23.

## Context

What Changed listed the notes in `changes.txt`, which each change had to add by hand (ADR-0049). The last
note went in on 18 December. Every deploy after that had a new build and no new note, so each return visit
opened the panel to say "This update has no release notes." In those days the release tags carried a note
for every merge, and Credits showed them (ADR-0064).

## Decision

- The build makes one list: the 21 notes of `changes.txt`, then the note of each release tag after
  `v2026.12.18.10`, oldest first, without PR numbers. This replaces the hand-kept notes of ADR-0049.
- `changes.txt` is closed. The browser saves a count of the notes a visitor has read, so the list may only
  grow at its end. `npm run check` fails if the file gains or loses a line.
- On a return visit with no new notes, the panel stays closed. An open tab is still offered Reload.

## Consequences

- One release note serves both What Changed and Credits. Docs-only and chore merges appear in both.
- A deploy made before its merge is tagged leaves that note for the next deploy.
- The build needs the release tags. Without them it ships only the notes in `changes.txt`.
