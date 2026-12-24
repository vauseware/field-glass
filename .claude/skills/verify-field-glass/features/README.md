# Field Glass verification map

This folder is the maintained source for verifying what a Field Glass viewer can see and do. Read this index before you drive the page, then use the matching feature file as the recipe. The skill's files live at `.claude/skills/verify-field-glass/` for every agent; `.agents/skills/verify-field-glass` is a link to that folder for Codex.

**Last whole pass:** none recorded. A whole pass of this map (the skill's "Keeping the feature map current") writes its commit here.

## Baseline preconditions

- Run `bash .claude/skills/verify-field-glass/fg.sh up <dir>` with a new `<dir>` outside the repo.
- Require `fg.sh doctor <dir>` to print only `ok` lines, and note the commit it reports.
- Use the battles listed in `battles/index.json` at that commit. The recipes use `cowpens` (Revolution) and `sidi-bou-zid` (Second World War) because both exist today.
- Never drive a server this run did not start.

## Driving conventions

- Drive through `fg.sh drive` journeys (puppeteer-core in chrome-headless-shell) or `fg.sh shot` links.
- Use the handles named in each feature file: element ids, `data-war`, `data-id` and `aria-label`, not coordinates.
- Wait for a state (`waitForFunction` on the hash, `#splash` hidden, `#title` loaded), not a fixed sleep. Use fixed sleeps only to let the clock run.
- Space plays or pauses on the map and sliders. On a focused button or switch it activates that control.
- An `@time` link opens paused with the drawer open over the left of the map; `,play` opens with it shut. A bare link opens on the cover (`opening-shot.md`) with every panel hidden, so a check that needs the paused open uses the battle's start time. Sources lives in the drawer; All battles and the ? and L line sit on the bar for the whole battle.

## Proof and skip reporting

- Each check prints `PASS` or `FAIL` with the observed before and after values.
- Save a screenshot after each step that changes what the viewer sees, and look at it.
- Record the entry point you used. Do not report a path as verified through a different path.
- Report an unreachable path with the command you ran and the precondition it lacked.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the viewer-visible behavior. It then has exactly four H2 sections in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with fg.sh`, and `Gotchas`.

## Features

- [Report a problem](./reports.md) covers the form and replay context.
- [Start screen](./start-screen.md) covers the war timeline, each war's card, opening a battle, All battles and Back.
- [What Changed](./updates.md) covers the reload prompt, the chapter after a reload and notes on a return visit.
- [Battle playback](./battle-playback.md) covers play and pause, Space, the scrubber, the arrow keys, the read-only rate, Follow, aircraft, ships, naval gunfire, land fire, gun and tank cards, landings, Legend and Sources.
- [Chrome](./chrome.md) covers the docked bar with All battles, the Settings gear, Full screen, the elevation profile, the ? and L line and the shortcuts panel, the [×] closers, the ticks and their tip, the margin and the clear rect, the caption and its pages, the clock, the Follow switch, the volume sliders, and how much of the map the chrome covers.
- [Opening shot](./opening-shot.md) covers the cover, the whole map, the title and the cut that open a battle from its start, what skips it, and reduced motion.
- [Chapters](./chapters.md) covers the drawer and its chapter list, its menu of Chapters, Details and Sources, and the Settings panel; the account always shows.
- [Unit links](./unit-links.md) covers the unit names in the story that open a unit's card and ring it where it stands, the arrow to a unit off screen, by pointer and keyboard, a name off the field, a shared name, and unit cards with branch emblems and equipment by army and period, and ships by navy and class.
- [Narration](./narration.md) covers the chapters read aloud on the narrated battles, the clock held until a line ends, the caption turned by the voice, pause, Follow off, a row click, the scrubber, the Narration slider and `,warp`.
- [Dedication](./dedication.md) covers the dedication a first visit shows over the start screen, its Close and Esc, the Dedication button that reopens it, and its Sidi Bou Zid link.
- [Phone banner](./phone-banner.md) covers the redirect to About, sharing the original link and reopening it in a wider window.
- [Screenshot links](./screenshot-links.md) covers `#<battle>@<time>,play,select=,warp,legend,outcome,opening` links that open a battle at a set moment.
