# Narrow window notice

The atlas redirects to About when the window is 640 pixels wide or less.

## Sub-features

- The notice replaces navigation above the foreword. The article still links to Credits. The atlas does not load.
- **Share** opens the system share menu where available. Canceling leaves the notice open.
- **Copy link** copies the original atlas URL. A selected field offers manual copying if the browser blocks the clipboard.
- Giving the window enough room reopens the original atlas link. A direct visit to About stays there.

## How to get to it (user POV)

Open a battle link in a narrow desktop pane. Choose **Copy link** or widen the pane.

## Driving it with fg.sh

Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/phone-banner.cjs`.
Inspect `desktop-panes.png` and `desktop-touch.png`. The desktop journey captures the clipboard request and tests the manual fallback.

## Gotchas

The old dismissal setting has no effect. A coarse primary pointer also requires more than 500 pixels of height.
