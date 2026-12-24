# Start screen

The start screen shows one war at a time. A bar along the foot rules the years 1770 to 1950, labelled at 1800, 1850 and 1900, with a span and a button per war giving its name, years and battle count. Each war has its own card and map behind it, drawn by `preparePlate` in `splash.js` from a battle of that war picked at random. The card lists one row a battle with its running time; a list too long for the card scrolls inside it, with faded edges where more rows lie. A war with no battles reads "in preparation" on its button and shows an "in preparation" card with buttons to the wars that have battles. Choosing a battle opens it and starts it playing. A hash that names no battle or war opens the Revolution.

## Sub-features

- `loading.cjs` holds the script, terrain and battle list requests. Each time, `#loading` covers the controls until the list or map appears.

- The subtitle stays above the war list. The map loops an 18-second excerpt with no narration or battle sound. Pause stops the map. Reduced motion starts it paused.
- About opens the Christmas 2026 foreword followed by the illustrated About the Atlas section. All battles returns to the selected war.
- `ss-default` opens the American Revolution from a bare URL.
- `ss-war` switches card, backdrop and URL hash when a timeline button is chosen, without adding history entries.
- `ss-empty` shows the in-preparation card for a war with no battles, with buttons to the other wars.
- `ss-open` opens a battle from its row and starts it playing, after the opening shot, without reloading the page.
- `ss-home` takes All battles back to the war the battle belongs to, and Back returns to the battle.
- `ss-link` opens a war directly from `#revolution`, `#war-of-1812`, `#civil-war`, `#ww1` or `#ww2`.
- `ss-dedication` puts a Dedication button at the top right, in the timeline's dress, that reopens the dedication (see `dedication.md`).
- The speakers on the title and dedication share the player's mute setting for all audio.
- Credits opens a page with the full dedication dated 12/25/2026 and centered in its own section, its Sidi Bou Zid link, the recording credits and each battle's sources. A GitHub icon in its sidebar links to the source. All battles returns to the selected war.

## How to get to it (user POV)

- Open the site with no hash.
- Click the speaker or press M to mute or resume the march.
- Click the round button beside the map caption to pause or play. Open About beside Field Glass and return with All battles.
- Click Credits, choose a section and expand a recording group or a battle.
- In Credits, click How it was made. Drag both sliders on the story page, then use Credits and All battles to return.
- Open a war link: `#revolution`, `#war-of-1812`, `#civil-war`, `#ww1`, `#ww2`.
- Press All battles (`#home`, the house at the left of the bar) in a battle.
- Press the browser's Back button from a battle opened from the list.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.
- Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/title-controls.cjs` for mute, reload, Credits and return. The journey reads the march's volume and paused state from `fg.startMusic()`.
- Run `story.cjs` the same way for the story page. Update its figures only on purpose: they are dated 24 December 2026.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/start-screen.cjs`. Every line is `PASS`, and `<dir>/start-screen-1-bare.png` through `-5-all-battles.png` show each step.
- **Preview loop.** Run `bash $F/fg.sh drive <dir> $F/journeys/preview-loop.cjs`. The first frame repeats after 18 seconds at Iwo Jima and Saratoga. Inspect both loop shots for stray gunfire.
- **Preview and About.** The same journey checks motion at Saratoga, pause, resume, reduced motion on the Second World War map and a round trip through About. Inspect the preview, paused, still, about and return shots.
- **Default war.** Load the bare URL. `#splash` is visible with class `war-revolution`, `.tl-war[data-war="revolution"]` has `aria-pressed="true"`, and the `.row` count equals the Revolution battles in `battles/index.json`.
- **Switch war.** Click `.tl-war[data-war="ww2"]`. The hash is `#ww2`, `#splash` has class `war-ww2`, `.tag` names the Second World War, and `history.length` is unchanged.
- **Empty war.** Every war in `WARS` has battles today, so no timeline button reaches the in-preparation card. When a war with no battles is added, click its `.tl-war`: `.empty` is present with `.go button[data-war]` links and there are no `.row`s.
- **Open battle.** Click `.row[data-id="sidi-bou-zid"]`. `#splash` hides, the hash starts `#sidi-bou-zid`, `body` has `theme-situation`, and `#play`'s `aria-label` is `Pause`.
- **Back from the list.** After opening Sidi Bou Zid from its row, press Back: the hash is `#ww2` and the WW2 card shows.
- **All battles.** From `#sidi-bou-zid`, click `#home`. The page reloads on `#ww2` showing the WW2 card. Press Back and the battle returns.
- **Laptop sizes.** `laptop.cjs` checks every war's start screen at both laptop sizes: no scroll, and a list that scrolls in its card reaches its last row.

## Gotchas

- Backdrops are drawn after the card, and WW2 and Civil War take a moment the first time. Wait for network idle before a screenshot, or the backdrop may be blank.
- Every war's backdrop picks a random battle of that war. Add `?plan=<battle id>` before the hash (for example `?plan=cowpens#revolution`) for a repeatable screenshot.
- All battles is a real page load. Wait for the `load` event, not a hash change.
