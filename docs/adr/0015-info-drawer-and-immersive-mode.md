# ADR-0015: An info drawer, the bar's own buttons, and immersive mode

**Status:** accepted, 2026-11-14

## Context

ADR-0014 put the battle's chrome round the edges of the map: a title chip with a **Chapters** button that opens a
404 px drawer, a bar at the foot with Play, the scrubber and Settings, and All battles, Legend and Sources at the foot
of the drawer. Dave's father watches on a laptop. He should see as much of the map as he can, and the few controls he
needs should stay in reach. Three issues asked for that:

- **#126.** An info icon in place of Chapters, a wider drawer, and All battles and Legend on the page at all times.
- **#125.** A full screen button.
- **#124.** An immersive mode that hides every panel and leaves only the map, without stopping or moving play.

## Decision

- **The chip** is the title and an icon-only info button, `#info-btn`, an "i" in a circle, named "Details and
  chapters". It opens the drawer as Chapters did, and the drawer still shuts when play starts (ADR-0014's link rules
  stand).
- **The drawer** is 460 px wide, up from 404, and the caption strip beside it starts at 476 px. It is shut most of the
  time, so it can take more room when it is open. Sources stays alone at its foot.
- **The bar** reads All battles, Legend, a hairline rule, Play, the scrubber, Settings, Full screen and Immersive. All
  battles is a house icon, named "All battles"; Legend keeps its word. Both show for the whole battle. Each skin
  dresses every button on the bar as it dresses Play and Settings. Icons are CSS masks filled with the button's own
  colour, so a skin's ink reaches them.
- **Full screen,** `#fullscreen-btn`, is an icon of four corner brackets that turn inward while the page is full
  screen. The browser holds the state: the button's name ("Full screen" or "Exit full screen") and `aria-pressed` are
  set from `document.fullscreenElement` on `fullscreenchange`. Where the browser does not allow full screen, it is
  hidden.
- **Immersive mode** is `body.immersive`, from `#immersive-btn` (an icon and the word "Immersive", named "Immersive
  mode") or the `i` key. It hides every `.panel` and the chapter title with `visibility`, in CSS only. It never touches
  `#top.open`, `hidden` on `#settings`, the selected unit or a scroll position, so leaving shows the drawer, its list
  where it was scrolled, Settings and the unit card exactly as they were. Play, the clock, the speed and the seek
  position run on. Nothing is stored.
- **The key is `i`, not `F`** as #124 asked: `f` is already Follow the action (ADR-0014). Like the other keys it is
  ignored in an input or select, and while a dialog is open.
- **The way out** is one button, `#immersive-exit`, "Leave immersive", at the bottom right; it is not a panel. It fades
  to 0.2 after 3 s without a pointer move, a press or a key, and comes back on any of them. Under reduced motion it
  changes at once. A hover or a keyboard focus ring keeps it opaque. `i` and Esc also leave, and Esc closes immersive
  mode before Settings, the drawer or the card. Focus moves to the way out on entering and back to Immersive on
  leaving, and a polite live region says "Immersive mode. Press I or Esc to leave." and "Immersive mode off."
- **Framing in immersive mode.** `measureSafe` skips panels that do not show (`checkVisibility`) and puts the bar's
  top at the window's foot, and each toggle clears the measured rects. Follow the action frames over the whole window.
- **The DOM still holds the state.** `body.immersive`, `#top.open` and `document.fullscreenElement` are each the only
  copy; the buttons read them. The way out's fade is `.idle` on the button, set by a timer.
- **Settings stays open through immersion.** A click outside Settings closes it, except a click on Immersive, so
  entering by the button and leaving restores it.

What this changes in ADR-0014:

- The chip's **Chapters** button becomes the info icon.
- The drawer is 460 px, not 404, and its foot holds Sources only.
- All battles and Legend move from the drawer's foot to the bar's left.
- The bar adds Full screen and Immersive after Settings.
- Esc closes immersive mode first, then Settings, the drawer and the card.

## Consequences

- The bar's five new pieces take room from the scrubber: at 1536 x 830 it is 910 px wide, down from 1298, and at
  1280 x 700 654 px, down from 1042 (`chrome.cjs`). The Somme's dawn chapters sit closer still on it; the list stays
  the sure way to pick one.
- At 1536 x 830 with the drawer closed the chrome covers 20.4% of the window on Antietam at 8 AM, under the 22% limit.
- The wider drawer narrows the caption strip beside it. At 1280 x 700 Antietam's "A wet night" began with a page of
  only "Drizzling rain."; its first two sentences are now one.
- After a click on Immersive the pointer rests where Leave immersive appears, so it stays opaque until the pointer
  moves off it. A keyboard user who enters with `i` keeps a focus ring on it, and it stays opaque.
- The browser takes Esc to leave full screen, so in full screen and immersive mode together the first Esc leaves full
  screen and the next leaves immersive mode.
- There is no sound yet. "Audio unchanged" is tested as play and the clock running on through each toggle.
- Phones are not fitted (ADR-0012); #124's touch notes are not built.
