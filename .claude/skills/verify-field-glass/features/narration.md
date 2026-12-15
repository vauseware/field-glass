# Narration

A narrated battle reads each chapter's story aloud, in one period voice per war. The line starts as play enters the chapter; after the opening shot, the first chapter's line starts as the shot lands. The chapter title is not spoken. While a line plays with Follow action on, the clock holds at the chapter's end until the line ends, and the caption strip turns its pages with the voice. Pause stops the voice where it is and Play resumes it. A battle is narrated when it has `battles/<id>/audio/manifest.json` (`ls battles/*/audio/manifest.json` lists them). Every other battle plays silent. The spec is `docs/specs/narration.md`.

## Sub-features

- Each map has its own narration ring. It pulses or turns with the voice, holds still on pause or under reduced motion, and clears on selection.
- `nr-load` fetches `battles/<id>/audio/manifest.json` on load; each chapter's `file` (m4a), `seconds` and `marks` (the second each sentence starts, from `npm run marks:narration`) follow `battle.json`'s chapter order. No manifest, no voice. `npm run check` checks the counts match and that every line has a rising mark for each sentence.
- `nr-first` reads the first chapter as the opening shot lands or is skipped. Nothing is read during the opening.
- `nr-hold` holds the clock at a chapter's end while its line plays, when Follow is on. The map keeps its frame. Then the clock goes on and the next chapter is read.
- `nr-last` holds play open at the battle's end until the last chapter's line ends, then stops.
- `nr-pages` turns each caption page as the voice reaches the mark of its first sentence while the current chapter is read (`pageTimes` in `sim.js`, `voicePage` in `app.js`).
- `nr-fade` fades the strip out over 1 s when a line ends with no joined line waiting (`#caption.done`, at once under reduced motion), and brings it back with the next line or chapter. The strip keeps `show`, so the clear rect and the chapter title do not move.
- `nr-pause` pauses the line with the clock; Play resumes the same line.
- `nr-label` reads a chapter from its start when its row in `#chapter-list` is clicked while playing; the click turns Follow on.
- `nr-follow-off` lets the clock run past a line with Follow off; the next chapter cuts the line off.
- `nr-quiet` reads nothing after a scrubber drag or an arrow key: the line stops, and the chapter landed in stays silent until play enters the next one.
- `nr-level` is `#vol-narration` in Settings, 0 to 100, starting at 80, kept in `fieldglass.volume`. At 0 nothing is read and the clock never holds. Raising it again does not resume a line; the next chapter or a row click does.
- `nr-warp` reads nothing under `,warp`.

## How to get to it (user POV)

- Open `#antietam` and press Play. Listen through the opening shot into the first chapter.
- Pause and Play, press `f`, click a chapter row in the drawer, drag the scrubber, or move Narration in Settings.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Spoken unit.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/situation.cjs`. Compare `named.png`, `still.png` and `selected.png` at the 08:00 chapter of Sidi Bou Zid.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/narration.cjs` (2 to 6 minutes, by how many battles have audio; it waits out real lines). The main run is on Antietam, the narrated battle every war's rewrite keeps: its first line as the opening lands, the caption turned by the voice, pause and resume, a label click (the row is found by its place in the list, since one title can end another, as "Concord" ends "On to Concord"), the clock held at the end of "Hooker attacks" at 600× and "The Cornfield" read after it, Follow off, the scrub and the slider at zero silent, the last chapter held at the end and then stopped, and `,warp` silent. Then it finds every battle with a manifest and checks its first line. Where a narrated battle's opening waits, it checks the map stands still and then runs on without a stop; where one has a joined chapter, it checks the line waits while the clock runs on. With no such battle it prints `SKIP`, not `FAIL`. Last, the first battle with no manifest plays silent. Every other line is `PASS`. `<dir>/narration-1-held.png` shows the clock held with the caption on its first page.
- **Caption timing and the fade.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/caption-timing.cjs` (about 1.5 minutes). On Cowpens it records each frame's caption page against the line's own clock and checks each turn lands within 0.1 s of its sentence's mark; then that the strip fades over 1 s when the line ends, with its box, the clear rect and the chapter title unchanged; that it comes back with the next line, a label click, the slider at zero and a scrub; and that it goes at once under reduced motion. `<dir>/caption-timing-0-paused.png` shows the strip mid-line and `caption-timing-1-faded.png` the same view after the fade.
- **The map keeps to the narrator (ADR-0038).** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/sync.cjs [id] [chapters]` (about 9 minutes for all of Lexington and Concord; `8` alone is under a minute). It reads each chapter from its label with `?sound`, samples the clock and the voice every frame, and checks each cue: the action starts within `audit.maxSync` of the words, the cue's unit is in the cue's state then (worked out from the served battle with `sim.js`, not from what the page drew), each take plays within 0.25 s of its words (`fg.sound().log`, layer `script`), and no chance event of guns, ships or small arms plays. With the tag `before`, against an older build, it prints the same gaps as INFO lines and fails nothing.
- **State.** `fg.state()` gives `voice` (the index of the chapter being read, or `null`), `speaking` (the audio is playing) and `at` (the line's current second).

## Gotchas

- The journey launches Chrome with `--autoplay-policy=no-user-gesture-required`. Without it `play()` is refused, `voice` goes `null` and the page plays silent. A `voice null` FAIL is likely audio, not logic.
- Every wait is wall-clock against real line lengths (Antietam's first line is 29 s, "Hooker attacks" 23 s, "The last brigade over" 10 s). Do not shorten them. If Antietam's audio is made again, check these chapter names and lengths still hold.
- The journey sets `#speed` to 600× by value with a `change` event, so a chapter is over before its line and the clock must hold. Follow sets the chapter's own speed again as play enters the next chapter.
- The journey sets `#scrub` and `#vol-narration` by value with an `input` event, and opens the drawer by adding `open` to `#top`, so those three steps are not the pointer's path.
- Open each run from `about:blank`: a new hash for the same battle does not reload the page.
- The arrow keys stop the line as the scrubber does, but the journey checks only the scrubber.
- This mini asks for reduced motion, so headless Chrome reports `prefers-reduced-motion: reduce`. `caption-timing.cjs` emulates `no-preference` to see the fade, then `reduce` for its last check.
