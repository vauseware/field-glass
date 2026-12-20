# Chrome

Every battle opens on a flat sheet. The account sits in a margin at the left, beside the map, and a bar runs along the foot. Full screen keeps both in view.

## Sub-features

- `cr-margin` is `#top`, as wide as `--rail` (492 px at 1536 x 830, 410 px at 1280 x 700). Its head holds the battle's title and `#info-btn` (it reads "Chapters" and is named "Details and chapters"). Under the head are the clock, the caption, the sides and the elevation profile. The button opens the drawer over the margin at the same width, so the map does not move (`chapters.md`).
- `cr-clear` is the clear rect, `fg.state().clear`: the window right of the margin and above the bar. Follow frames the action inside it.
- `cr-profile` is the elevation profile under the account. It tracks the pointer in metres while the pointer is over the map. Leaving the map restores the reading at the map's centre. The legend holds the map tips.
- `cr-bar` is 58 px high and full width: `#home` (a house, named All battles), the `cr-keys` line, a hairline rule, `#play`, the scrubber, `#settings-btn` (a gear, icon only, named Settings, with `aria-expanded` and `aria-controls`), `#sound-btn` (a speaker, icon only, Mute/Unmute, `m`) and `#fullscreen-btn`, which ends the bar. The scrubber is at least 800 px wide at 1536 x 830 and 545 px at 1280 x 700.
- `cr-fullscreen` is `#fullscreen-btn`, icon only: a click asks for full screen or leaves it; its `aria-label` ("Full screen" or "Exit full screen") and `aria-pressed` follow `document.fullscreenElement`. Hidden when `document.fullscreenEnabled` is false.
- `cr-ticks` draws one `#marks i` a chapter at the knob's centre for its time (`--f`, `--thumb`); the current one is taller in the accent. Ticks are not controls.
- `cr-tip` shows `#tick-tip` with the nearest chapter's name and time when the pointer is within 12 px of a tick on the scrubber, and hides it when the pointer leaves. A click seeks as before.
- `cr-caption` is `#caption`, in the margin. It shows the chapter's place in the battle (`#cap-when`), its name (`#cap-title`) and its story (`#cap-text`) in pages of whole sentences, six lines each, with a dot a page (`#cap-pips`). The battle clock turns the page (`captionPage` in `sim.js`), or, while narration reads the chapter, the voice's progress through the line (`voicePage` in `app.js`). Unit names in the story are links (`unit-links.md`). The caption does not fade.
- `cr-clock` is `#clock-box`, at the head of the margin above the caption: the sheet's dial, the time over its date, and the rate in `.speed output`. The rate is read-only: the page sets the pace (`battle-playback.md`).
- `cr-follow` is `#follow`, the Follow switch beside the clock (`#clock-box .switches`), on by default. It reads On or Off, has `role="switch"`, and `f` flips it, even with the switch focused.
- `cr-keys` is `#bar .keys`, after `#home` and no more than 96 px wide: `#keys-label` (a ? key cap over the word "keys", named "Keyboard shortcuts (?)") and `#legend-label` (an L key cap over "legend", named "Legend (l)"), both `aria-haspopup="dialog"`, the cap 13 px or more over a word of 12 px or more, 44 px high, on the same top, with no button dress (ADR-0023). A click does what the key does. `?` or `#keys-label` opens `#keys-dlg`, which lists every row of `SHORTCUTS` in `app.js` (`#keys-list`): Space, K, ←, →, F, P, M, S, L, ? and Esc. `?` again closes it.
- Press P to toggle `#fps` at the top left of the map. It starts hidden and counts redraws even on pause.
- `cr-close` is `.x`: a 44 px [×] named "Close …" on the drawer (`#top-close`), the Legend and shortcuts dialogs, and the unit card. Settings has none: the gear, `s`, Esc or a click outside closes it. Esc closes one layer a press: an open dialog, then Settings, then the drawer, then the unit card. Opening one dialog closes any other.
- `cr-volume` is `#vol-sound`, `#vol-music` and `#vol-narration`, 0 to 100, starting at 60, 40 and 80, kept as `fieldglass.volume` JSON. Sound sets the battle sound level live (`sound.js`); Music sets the music's level live (`music.js`, ADR-0042); the speaker, `m` and the Battle sound switch mute both; Narration sets the voice's level live, and at 0 nothing is read (`narration.md`).
- Keys pressed with Cmd, Ctrl or Alt go to the browser, and every key is ignored while focus is in an input (`#scrub`, a slider).

## How to get to it (user POV)

- Open `#cowpens`. Start playback.
- Move the pointer across the map and watch the elevation profile.
- Run the pointer along the scrubber.
- Click Settings and move a slider.
- Click Full screen, and click it again to leave.
- Click "? keys" on the bar (or press `?`), then its [×].

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/chrome.cjs`. Every line is `PASS`. It measures the scrubber, the bar, the clock's place, the Follow switch and the clear rect on Antietam at 8 AM at both laptop sizes. It checks the margin's head and the drawer, toggles Full screen, opens the shortcuts and every dialog and closes each by [×] and Esc, and reads the gear. It hovers ticks on Sidi Bou Zid, New Orleans, Antietam and every tick of the Somme's dense run, pages every chapter of those four at both sizes, and drives the sliders. `<dir>/chrome-4-somme-tip.png` shows the tip where the Somme's chapters bunch.
- **Sheets.** Run `fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/map-chapters.cjs`. Check the five `map-*.jpg` stills and `legend.jpg`.
- **Still frame.** Run `fg.sh shot <dir> '#somme@1916-07-01T07:33,play,warp' somme-caption 1536 830` for the Somme's caption in the margin.

## Gotchas

- On a battle with no narration, or one being dragged or scrubbed, the page showing depends on the battle time only, not the rate: scrub back and the earlier page shows. While a line is read, the page follows the voice.
- `laptop.cjs` and `stacking.cjs` test the chrome too: no scroll, nothing covered, 16 px text (the ? and L key caps 12 px, ADR-0023), 44 px targets, and the unit tip and card above the caption and the tick tip.
- Headless Chrome grants full screen and grows the page to the screen's size; a screenshot then is 1920 px wide.
- `page.mouse.move` onto a tick needs the tick's centre from `#marks i`'s rect and the scrubber's vertical middle; the tip ignores the pointer anywhere else.
