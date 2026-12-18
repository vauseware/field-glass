# What Changed

A visible tab offers Reload after a deploy. A return visit shows the notes once.

## Sub-features

- The notice leaves focus and play alone. Close or Esc dismisses this build.
- Reload returns to the displayed chapter, playing or paused as before.
- Last 10 releases opens Release notes in Credits in a new tab. Each version links to its source.
- First visits and the reload itself skip the return notice.

## How to get to it (user POV)

- Return to a tab left open across a deploy. Change chapters and choose Reload.
- Visit again after another deploy to see the missed changes.

## Driving it with fg.sh

Use `fg.sh up <dir> dist`, then `fg.sh doctor <dir>` and
`fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/updates.cjs`.
Look at the playing, releases, resumed, return and paused screenshots in the run folder.

## Gotchas

The journey serves an older page in Chrome and switches to the local build. It needs no live
deploy. The source tree and `,warp` skip update checks. The first visit uses empty storage.
