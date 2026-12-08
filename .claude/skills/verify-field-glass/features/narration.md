# Narration

A narrated battle reads each chapter's story aloud, in one period voice per war. The line starts as play enters the chapter; after the opening shot, the first chapter's line starts as the shot lands. The chapter title is not spoken. While a line plays with Follow action on, the clock holds at the chapter's end until the line ends, and the caption strip turns its pages with the voice. Pause stops the voice where it is and Play resumes it. A battle is narrated when it has `battles/<id>/audio/manifest.json` (`ls battles/*/audio/manifest.json` lists them). Every other battle plays silent. The spec is `docs/specs/narration.md`.

## Sub-features

- `nr-load` fetches `battles/<id>/audio/manifest.json` on load; each chapter's `file` (m4a) and `seconds` follow `battle.json`'s chapter order. No manifest, no voice. `npm run check` checks the counts match.
- `nr-first` reads the first chapter as the opening shot lands or is skipped. Nothing is read during the opening.
- `nr-hold` holds the clock at a chapter's end while its line plays, when Follow is on. The map keeps its frame. Then the clock goes on and the next chapter is read.
- `nr-last` holds play open at the battle's end until the last chapter's line ends, then stops.
- `nr-pages` turns the caption's pages by each page's share of the line's characters while the current chapter is read (`voicePage` in `app.js`).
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

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/narration.cjs` (2 to 6 minutes, by how many battles have audio; it waits out real lines). The main run is on Antietam, the narrated battle every war's rewrite keeps: its first line as the opening lands, the caption turned by the voice, pause and resume, a label click, the clock held at the end of "Hooker attacks" at 600× and "The Cornfield" read after it, Follow off, the scrub and the slider at zero silent, the last chapter held at the end and then stopped, and `,warp` silent. Then it finds every battle with a manifest and checks its first line. Where a narrated battle's opening waits, it checks the map stands still and then runs on without a stop; where one has a joined chapter, it checks the line waits while the clock runs on. With no such battle it prints `SKIP`, not `FAIL`. Last, the first battle with no manifest plays silent. Every other line is `PASS`. `<dir>/narration-1-held.png` shows the clock held with the caption on its first page.
- **State.** `fg.state()` gives `voice` (the index of the chapter being read, or `null`) and `speaking` (the audio is playing).

## Gotchas

- The journey launches Chrome with `--autoplay-policy=no-user-gesture-required`. Without it `play()` is refused, `voice` goes `null` and the page plays silent. A `voice null` FAIL is likely audio, not logic.
- Every wait is wall-clock against real line lengths (Antietam's first line is 29 s, "Hooker attacks" 23 s, "The last brigade over" 10 s). Do not shorten them. If Antietam's audio is made again, check these chapter names and lengths still hold.
- The journey sets `#speed` to 600× by value with a `change` event, so a chapter is over before its line and the clock must hold. Follow sets the chapter's own speed again as play enters the next chapter.
- The journey sets `#scrub` and `#vol-narration` by value with an `input` event, and opens the drawer by adding `open` to `#top`, so those three steps are not the pointer's path.
- Open each run from `about:blank`: a new hash for the same battle does not reload the page.
- The arrow keys stop the line as the scrubber does, but the journey checks only the scrubber.
