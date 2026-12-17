# Chapters

The battle's title sits at the head of the margin at the left. Its button (`#info-btn`, which reads "Chapters" and is named "Details and chapters") opens a drawer over the margin, at the margin's width. The drawer's menu reads Chapters, Details and Sources. Chapters lists the chapters, the current one open to its whole story. **Settings** on the bar opens a panel with the Follow the action, Chapter titles and Captions switches and the Sound, Music and Narration sliders. The current chapter's name shows in the caption in the margin (`chrome.md`).

## Sub-features

- `ch-drawer` opens from `#info-btn`; its [×] (`#top-close`, "Close the details"), Esc and Play (when play starts) close it. Opening moves focus to the [×], and closing puts it back on the button. A bare or `@time` link opens with it open, `,play` with it shut, `,outcome` opens it and Outcome.
- `ch-menu` is `.chapter-menu`: Chapters, Details and Sources (`#src-btn`), the chosen one with `aria-pressed="true"`. Details shows `#battle-notes`, with the result and the losses. Sources shows `#sources` (`battle-playback.md`).
- `ch-list` is one row a chapter, 44 px high, the time of day as the sheet writes it and the name, under day headings for a battle of more than one day. A click seeks to the chapter's start and turns Follow on; the drawer stays open. The current row (`.on`) opens to its story and scrolls into the list's view; the heading (`#ch-count`) reads "Chapter 9 of 24". A row click while playing reads that chapter's line on a narrated battle.
- `ch-settings` opens over the Settings button; the button, `s`, Esc or a click outside closes it. Esc closes one layer a press: an open dialog, then Settings, then the drawer, then the unit card.
- `ch-titles` is the Chapter titles switch and key `c`. Off, it hides the chapter's name in the caption (`#cap-title`) and keeps its number and story. `ch-captions` is the Captions switch. Off, it hides the story (`#cap-text`) and keeps the chapter's name. Both start on and are kept in `localStorage` (`fieldglass.titles`, `fieldglass.captions`, `on` or `off`); blocked storage leaves them on.

## How to get to it (user POV)

- Click Chapters at the head of the margin, then a row. Press Esc or the [×].
- Click Settings (the gear) on the bar, then a switch. Press `c`.
- Play a battle, or open a battle link.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/chapters.cjs`. Every line is `PASS`, and `<dir>/chapters-*.png` show a row click, the drawer and Settings closed, Chapter titles off and Captions off.
- **Drawer open.** Run `fg.sh shot <dir> '#antietam@1862-09-17T08:09,warp' antietam-drawer 1536 830`: the drawer with the 17 Sep heading and "Greene to the Dunker Church" open.

## Gotchas

- Each journey's browser starts with empty storage, but `c` or a click on Chapter titles or Captions stores the choice for every later battle on that origin, and so does any volume slider (`fieldglass.volume`, one JSON object). Clear `localStorage` between checks that need the default.
- After a click focus stays on that control. The app ignores keys aimed at an input, and Space aimed at a button. Blur first. Esc works from a control.
- An `@time` link opens with the drawer open over the margin. The map right of it stays clear, since the drawer is no wider than the margin.
