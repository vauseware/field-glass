# Battle playback

A battle link opens paused at its first moment with its map, the drawer (title, sides, outcome, chapters, Sources) and the caption strip. The bar at the foot holds All battles, plays and pauses and scrubs time across the chapter ticks; the clock card in the top right corner sets the speed and holds the Time-lapse and Follow action switches. The clock and the caption follow the battle's time.

## Sub-features

- `pb-play` starts and pauses the clock with the Play button or Space.
- `pb-scrub` seeks with the scrubber; the caption changes to that moment's chapter.
- `pb-step` steps forward and back with the arrow keys.
- `pb-speed` sets the speed from the Speed menu.
- `pb-toggles` turns Follow action (`f`, or its switch on the clock card), Time-lapse (`t`) and Chapter titles (`c`, see `chapters.md`) on and off.
- `pb-legend` opens the Legend dialog with the skin's key, from "press L for Legend" under the clock or `l`.
- `pb-sources` opens the Sources dialog listing the battle's sources.

## How to get to it (user POV)

- Choose a battle on the start screen.
- Open a battle link such as `#cowpens`.
- Use the bar at the foot, the clock's speed and switch, the bar's and the drawer's buttons, or the keys Space, ←, →, `f`, `t` and `l`.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/playback.cjs cowpens`. Every line is `PASS`, and `<dir>/playback-cowpens-*.png` show the opening, the midway seek, the Legend and the Sources.
- **Opens paused.** Load `#cowpens`. `#play` has `aria-label="Play"`, and `#scrub` is at its `min`.
- **Play and pause.** Click `#play`. The first Play from the start runs the opening shot (`opening-shot.md`): wait for `#opening` to be hidden, then wait 3 s. The label is `Pause` and `#scrub`'s value has grown. Click again, and the value holds still.
- **Space.** Blur the focused element, then press Space. Play toggles, and the value grows while playing.
- **Scrub.** Set `#scrub` halfway and fire `input`. `#clock` and `#cap-title` change to the chapter at that time.
- **Arrow keys.** Pause with `#play`, so focus stays on it, then press ArrowRight. `#scrub` moves forward by at least 30 s.
- **Speed.** Choose the last option in `#speed`. Its value is that option. The options are `1, 2, 5, 10, 20, 30, 60, 120`.
- **Follow and Time-lapse.** With focus on `#play`, press `f` and `t`. `fg.state().follow` and `#lapse.checked` flip.
- **A steady camera.** `journeys/motion.cjs <id> <time> [secs] [tag]` plays that stretch with Follow on and reads `fg.state().cam` every frame. It passes when the zoom turns round at most once and the view jolts at most twice. It saves `motion-<tag>-NNN.png` every half second and `motion-<tag>.json`. For every battle at once, without a browser, run `node tools/motion-audit.mjs` (ADR-0016).
- **Legend.** With the drawer shut by Play, `#home` is on the bar and `#legend-label` under the clock. Click `#legend-label`. `#legend-dlg` is open and `#legend-list` has entries. Press Escape to close it. Blur, then press `l`: it opens; `L` closes it.
- **Sources.** Click `#info-btn` to open the drawer, then `#src-btn`. `#sources` is open and `#src-list` has entries.

## Gotchas

- `#clock` shows minutes only, so a few seconds of play may not change it. Compare `#scrub`'s value in seconds.
- After a click, focus stays on that button. The arrow keys, `f`, `t` and `c` still reach the app, but Space clicks the button itself rather than going through the app's key handler. Blur before Space, or a passing check proves the wrong path.
- The canvas animates with requestAnimationFrame, which runs in puppeteer but not under `shot.sh`'s virtual time. Use a `warp` link for still frames (see `screenshot-links.md`).
- A battle defaults to a speed above 1×, so a short wait can cover a minute or more of battle time.
