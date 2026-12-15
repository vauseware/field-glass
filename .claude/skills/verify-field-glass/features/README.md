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
- Before Space, blur the focused element. After a click, focus stays on that control: Space then triggers a button's own click, and the app ignores every key aimed at an input or select.
- An `@time` link opens paused with the drawer open over the left of the map; `,play` opens with it shut. A bare link opens on the cover (`opening-shot.md`) with every panel hidden, so a check that needs the paused open uses the battle's start time. Sources lives in the drawer; All battles and the K and L line sit on the bar for the whole battle.

## Proof and skip reporting

- Each check prints `PASS` or `FAIL` with the observed before and after values.
- Save a screenshot after each step that changes what the viewer sees, and look at it.
- Record the entry point you used. Do not report a path as verified through a different path.
- Report an unreachable path with the command you ran and the precondition it lacked.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the viewer-visible behavior. It then has exactly four H2 sections in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with fg.sh`, and `Gotchas`.

## Features

- [Start screen](./start-screen.md) covers the war timeline, each war's card, opening a battle, All battles and Back.
- [What Changed](./updates.md) covers the reload prompt, the chapter after a reload and notes on a return visit.
- [Battle playback](./battle-playback.md) covers play and pause, Space, the scrubber, the arrow keys, speed, Follow, Time-lapse, Legend and Sources.
- [Chrome](./chrome.md) covers the docked bar with All battles, the Settings gear, Full screen, the elevation profile, the K and L line and the shortcuts panel, the [×] closers, the ticks and their tip, the caption strip and its pages, the clock cluster, the volume sliders, how much of the map the chrome covers, and the animated player’s immersive mode.
- [Opening shot](./opening-shot.md) covers the whole field, the title and the ease in that open a battle from its start, what skips it, reduced motion and the dawn cap.
- [Chapters](./chapters.md) covers the drawer and its chapter list, the Settings panel with Chapter titles and Captions, and the chapter title that fades in over the map.
- [Unit links](./unit-links.md) covers the unit names in the story that open a unit's card and ring it where it stands, the arrow to a unit off screen, by pointer and keyboard, a name off the field, a shared name, and each skin's dress.
- [Narration](./narration.md) covers the chapters read aloud on the narrated battles, the clock held until a line ends, the caption turned by the voice, pause, Follow off, a row click, the scrubber, the Narration slider and `,warp`.
- [Dedication](./dedication.md) covers the dedication a first visit shows over the start screen, its Close and Esc, the Dedication button that reopens it, and its Sidi Bou Zid link.
- [Phone banner](./phone-banner.md) covers the banner a phone-width window shows, Continue anyway, and where it never shows.
- [Screenshot links](./screenshot-links.md) covers `#<battle>@<time>,play,select=,warp,title,legend,outcome,opening` links that open a battle at a set moment.
