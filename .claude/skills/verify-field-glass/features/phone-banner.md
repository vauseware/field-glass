# Narrow window notice

The atlas waits for a window wider than 640 pixels. A notice offers the link to open on a desktop, laptop or tablet.

## Sub-features

- The modal notice blocks the start screen and battle links, including screenshot links. Escape leaves it open.
- **Share** opens the system share menu where available. Canceling leaves the notice open.
- **Copy link** copies the full URL. A selected field offers manual copying if the browser blocks the clipboard.
- Giving the window enough room dismisses the notice and lets the atlas start.

## How to get to it (user POV)

Open a battle link in a narrow desktop pane. Choose **Copy link** or widen the pane.

## Driving it with fg.sh

Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/phone-banner.cjs`.
Inspect `desktop-panes.png` and `desktop-touch.png`. The desktop journey captures the clipboard request and tests the manual fallback.

## Gotchas

The old dismissal setting has no effect. A coarse primary pointer also requires more than 500 pixels of height.
