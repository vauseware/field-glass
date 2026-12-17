# Opening shot

A battle started from its beginning opens on the whole map, with every unit in its starting place. The bar and the account are hidden, and the drawer closes first. The clock stays at the head of the margin. The battle's name, its date and its place show in the margin. The title fades in over 1 s and fades out from 2.5 s. At 3.3 s the map cuts once to the frame Follow gives the first chapter and the page fades back. The opening ends at 3.8 s, and only then does the battle clock start. On a narrated battle the first chapter's line starts as the opening ends; nothing is read during it.

## Sub-features

- `os-start` runs the opening when a battle is chosen on the start screen, and on the first click or key on a bare link's cover.
- `os-cover` opens a bare link such as `#cowpens` on the cover: the opening held at its title (`e` 1) over the whole map, with "Begin replay" under the place, the drawer shut, paused and silent. Browsers allow sound only after a click or a key, so the cover waits for one. A click or any key but Esc runs the opening on from the title, with sound and narration; the input does nothing else, so Space plays rather than pausing. A scroll or Esc leaves the cover up. A resize rebuilds it. Back and Forward into a battle reload its bare link, so they land on the cover too.
- `os-wide` is the opening's frame: the whole map inside the clear rect (`fg.state().opening.wide`, the sheet's `fit`).
- `os-not` skips it for a link with a time or a flag (`#cowpens@07:45`, `,play`, `,warp`): Play there never runs it, even at the start. It runs once per load.
- `os-skip` ends a running opening on any pointerdown, key or wheel, and on a resize: the camera cuts to the landing, the page comes back, and the input then does what it does. Space therefore ends the opening and then pauses, which also pauses the line that just started.
- `os-voice` starts the first chapter's line at the landing on a narrated battle. `narration.cjs` checks every battle's first line, and `opening.cjs` checks that the cover's click is what lets the narrator speak.
- `os-still` under `prefers-reduced-motion: reduce` shows the title from 1 s to 3.6 s, then cuts to the landing at 4 s with no fade.
- `os-link` holds the opening at its title for a screenshot: `#cowpens,opening`.

## How to get to it (user POV)

- Choose a battle on the start screen.
- Open `#cowpens`, then click the map or press a key.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/opening.cjs [ids] [clip]`. Every line is `PASS`. `<dir>/opening-cover-cowpens.png` and `opening-<id>-cover.png` show the cover; `opening-<id>-field.png`, `-title.png` and `-landing.png` show the opening at 0.5 s, at 2 s and just before its end, at 1536x830. With `clip`, `<dir>/clip/f000.jpg` to `f060.jpg` are 15 fps frames of the first battle's opening; `ffmpeg -framerate 15 -i <dir>/clip/f%03d.jpg -pix_fmt yuv420p out.mp4` makes the clip.
- **Title still.** Run `fg.sh shot <dir> '#sidi-bou-zid,opening' sbz-title 1536 830`. The whole map sits right of the margin with no bar, and the battle's name, date and place fill the margin.
- **State.** Under puppeteer, `navigator.webdriver` is true and the page exposes `window.fg`: `fg.state()` returns `{ cam, t, playing, voice, speaking, follow, clear, selected, linked, arrow, opening }`, where `opening` is `{ e, wide, target, cover }` or `null`, and `fg.hold(e)` holds a running opening at `e` seconds.

## Gotchas

- This mini has Reduce motion on (`defaults read com.apple.universalaccess reduceMotion` prints 1), so headless Chrome reports `prefers-reduced-motion: reduce` and runs the still opening unless a journey calls `page.emulateMediaFeatures` with `no-preference`.
- `requestAnimationFrame` runs in real time under puppeteer, so the opening moves on between two screenshots. Read `fg.state()` in the same `evaluate` as what you check against it, or hold it with `fg.hold(e)`.
- `fg.hold` stops the opening's clock, not the panels' CSS fade. To hold that too, pause `document.getAnimations()` and set their `currentTime`, as the journey's clip does.
- A bare link opens on the cover, with the bar hidden: `#play` and the drawer cannot be reached. Click the map (`page.mouse.click`) to run the opening, and wait for `#opening` to hide before checking the clock. A check that needs the paused open with the drawer uses the battle's start time instead, such as `#cowpens@06:40` (`start` in `battle.json`, with `T` for its space).
- `#clock-box` stays visible through the opening. To tell whether the page is back, read the bar, not the clock.
- `narration.cjs` launches Chrome with `--autoplay-policy=no-user-gesture-required`, so it cannot show that the cover's click is what lets the narrator speak. `opening.cjs` runs without that flag and checks it.
