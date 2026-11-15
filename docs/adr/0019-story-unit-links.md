# ADR-0019: Unit names in the story are links

**Status:** accepted, 2026-11-14

## Context

Issue #83 asked for a way to jump to a unit by name, and proposed a list of the battle's units in the drawer. ADR-0014
and ADR-0015 cleared the screen so that Dave's father sees the map and a few controls, so the way to a unit must not
add clutter. On 2026-11-14 Dave looked at three prototypes:

- **A roster tab** in the drawer, beside the chapters: a row a unit, as the issue describes.
- **A find box.** A button opens a field, and typing lists the units whose names match.
- **Story links.** A unit's name in the story text is a link to that unit.

## Decision

Dave chose story links (2026-11-14). They put no new control on the screen, and the story already names the units that
matter at each moment. The other two lost on what the data holds:

- **The roster** shows 8 of Antietam's 89 rows at 1536 x 830, and the Somme has 220. It repeats the names the map
  already prints.
- **The find box** finds nothing for "hood", "pickett", "longstreet" or "chamberlain". The data has no parent
  formations, so the names a viewer knows best are not in it.

How the links work:

- **A link is a unit's `short` name** in a chapter's story. The match is case-sensitive and takes a whole word: no
  letter, digit or underscore stands before or after it. Where two names overlap, the longest wins. A possessive keeps
  its "'s" outside the link: "Tyndale" is the link in "Tyndale's". `storyLinks` in `sim.js` builds the matcher once a
  battle.
- **Names of four characters or more only.** The shorter ones that occur in stories are "Law", "Day", "1st", "4th" and
  "7th", and "7th" would match inside "7th U.S. Infantry".
- **A name several units share** stands for one of them at the click: of those on the field, the one nearest the
  current chapter's focus (`at`), or the first if the chapter has none (`linkTarget` in `sim.js`). The data has 51
  such names. All but one belong to units of one side, such as the three "17th FA" batteries; the other is
  Yorktown's "Howitzers", American and French, which no story uses.
- **Where.** The pages of the caption strip, and the story of the open row in the drawer's chapter list.
- **The link is a `<button class="unit-link">`,** so Tab reaches it and Enter or Space works it. It reads as text in
  every skin: the story's face, size, case and colour, a dotted underline, and on hover a solid underline in the skin's
  accent. Keyboard focus draws the page's usual ring. The underline adds no width, so the caption pages as it did.
- **Off the field.** While none of a name's units is on the field, its button is `disabled` and reads as plain text.
  It is a link again when one is. The frame's HUD update sets this, and only when it changes.
- **A click** turns Follow action off, opens the unit's card, and eases the camera until the unit sits at the centre
  of the clear rect. The camera zooms in until the unit's body is about 120 px long, never out, and never past the
  usual limit. It goes to where the unit stands at the click and holds there. It does not track the unit.
- **The flight** is one piece of camera state, an aim or nothing, stepped in the frame loop where Follow is stepped.
  It uses Follow's spring (`easeCam`, ADR-0016) pulled harder, so it settles in a second or two. A drag, the wheel
  or a pinch ends it, and so does Follow coming back on, by its switch, `f` or a chapter row. Under reduced motion the
  camera cuts to the unit, as the opening shot cuts (ADR-0009).
- **The hint line** in the drawer reads "Click a unit, or its name in the story, for its details."
- **No list, no search, no new panel or button.** Phones are out of scope (ADR-0012), so the phone notes in #83 are
  not built.

## Consequences

- 325 of the 527 chapters name at least one unit by its short name. The spread is uneven: all 31 of Gettysburg's
  chapters, 1 of Fort Fisher's 20. A unit the story never names is still reached by a click on the map.
- A few links are wrong, because a short name is also a common word or part of a place name. Lundy's Lane says "the
  King's Bridge", and "King's" is the 8th (King's) Foot. Omaha Beach says "the 149th Engineers" and "the 336th
  Engineers", and "Engineers" is the Special Engineer Task Force. No rule guards against these; the fix is a
  different short name in the battle's data.
- A name under four characters gets no link, so Law's brigade has none at Second Manassas, Antietam or Gettysburg.
- The caption turns its pages as the battle plays, and a link goes with its page. A link is easiest to use paused.
  The drawer's open row holds the whole story.
- A link is as tall as its line of text, 26 to 28 px, under the 44 px the page's other controls keep. `laptop.cjs`
  leaves the links out of that rule and still checks that each is on screen and uncovered. The unit on the map is the
  other way to its card.
- A button never breaks across two lines, so a name of two words stays whole where plain text could wrap between
  them. The caption measures its pages with the buttons in place. Every page of every chapter of all 25 battles is
  the same as before, at 1536 x 830 and 1280 x 700, with the drawer open and closed (2,108 chapter views, 4,296 pages).
- A re-page that finds the same pages keeps their elements, so a focused name keeps the keyboard's focus when the
  strip changes width or a font arrives.
- On the Second World War's tape-yellow open row the accent is the tape's dark ink, as on its caption strip, so a
  hovered name and a focus ring show there.
- `unit-links.cjs` in the verify skill drives the links by pointer and keyboard and checks the paging, the flight and
  each skin's dress.
