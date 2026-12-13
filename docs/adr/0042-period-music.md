# ADR-0042: Period music, a march and an aftermath per war

**Status:** proposed, 2026-12-13. Settles "Open: music" in `docs/specs/battle-sound.md`.

## Context

The Settings panel has had a Music slider since ADR-0014, and it only stored its value. The sound spec left music
open, with four options. It ruled out AI-generated music. It said music would play in the opening shot and in quiet
stretches and fade out when fighting starts, so that it would not clash with the `drum` loop. Since then drums have
left the overhead mix, and the narrator reads every battle.

Dave asked on 2026-12-13 for music matched to three moods: the march in, the battle and the aftermath. He asked for
one or two pieces per war, recorded period music only, with the performance itself (not only the tune) in the public
domain or under CC0 or CC BY. He named the Old Guard Fife and Drum Corps as one option. He asked for music to stay
under the narration and the battle sound.

## Decision

- **The recordings are US military bands' own work, from Wikimedia Commons.** A recording that a soldier, sailor or
  Marine made as part of their duties is a work of the US government, and so it is public domain in the US. The Old
  Guard's album *Celebrating 50 Years* is also released as CC0. Every tune is far older than 1931. Every arrangement is
  the band's own, or the composer's. `music/manifest.json` holds each piece's source page, its download, its licence,
  the reason it is free, the span cut from it and the gain. `THIRD_PARTY.md` lists them.

  | War | March in | Aftermath |
  |---|---|---|
  | Revolution | Old Guard, camp duty with Yankee Doodle | Old Guard, Lowlands Away (fife) |
  | War of 1812 | Old Guard, The President's March (1789) | Old Guard, The Star-Spangled Banner (1814) |
  | Civil War | USMA Band, When Johnny Comes Marching Home (1863) | US Army Band, Taps (1862) |
  | World War I | Marine Band, The U.S. Field Artillery (Sousa, 1917) | Marine bugler, Last Post |
  | World War II | Coast Guard Band, Colonel Bogey (1914) | Marine Band, Eternal Father, Strong to Save |

- **Three moods, two pieces.** The march plays through the opening shot and through quiet stretches. While anything
  fights (a unit firing, skirmishing or charging, or an air strike or bombardment), the march goes on at a fifth of its
  level, about 14 dB down, so that it sits under the guns and volleys. The aftermath begins when the last fighting is
  over and the story is in its last chapter, whichever comes later. It plays once, and then the music is done. Where
  the fighting runs to the battle's end, the aftermath plays over the last frame, after the clock stops.
- **Always under the narrator.** While a line is read, the music ducks by about 12 dB, as the battle sound does. Each
  piece is levelled to -20 LUFS with one fixed gain and a true peak under -1.5 dBTP (`tools/make_music.py`). The
  narration is at -18 LUFS. With the slider at its default of 40, the march is about 8 dB under the narration's level
  before the duck, and about 20 dB under it while a line is read.
- **Silent when nothing plays.** The cover is silent. A pause fades the music out, and it waits where it stopped. The
  `,warp` screenshots play none.
- **Plain `<audio>` elements, not the battle sound's `AudioContext`.** Music needs no ear, pan or filter. An element
  streams a long file instead of decoding all of it, and music then does not depend on battle sound being built. The
  levels ease each frame in `music.js`. The pieces load on the first frame that wants music, which is after the first
  click.
- **Held off until Dave has heard it**, as battle sound is: `?music` (or `?sound`, or `?mixer`) plays it. Without one of
  these, the slider only stores its value, as before.
- **The files live in `music/`, not `sounds/`.** `sounds/` is the sound library, sorted by era and cue, and its
  manifests, checks and studio deal in takes. Music is not a take and has no cue, era or layer.

## Considered and left out

- Glenn Miller's "American Patrol" (Commons marks it public domain from Miller's death). It is a commercial recording
  from 1942. A US recording of that year is protected until 2043, and Jerry Gray's arrangement may be too.
- The Marine Band's live "American Patrol" of 2018. It recreates a wartime broadcast, so the arrangement may be Gray's.
- The Marine Band's "Chester". It is William Schuman's overture of 1956, not Billings's hymn, and Commons marks it free
  only because the copyright was not renewed. That is not certain enough.
- Period 78s with singers ("Keep the Home Fires Burning", "It's a Long Way to Tipperary", "Over There"). A voice under the
  narrator's voice is hard to hear past. The West Point Hellcats' instrumental "Over There" is only 34 s.
- The Odeon orchestra's "Sambre et Meuse" of about 1910. It is a good period disc for a French side, and it stays the
  first choice if Dave wants a recording made in the war years.
- CC BY underscore by living composers. It is not period music.

## Consequences

- A new war needs a march in `music/manifest.json`, or `npm run check` fails. The aftermath is optional.
- The music is not about one side. The War of 1812's aftermath is the American anthem, which may not suit the British
  victories (Queenston Heights, Bladensburg, Lundy's Lane). Last Post is the neutral alternative.
- The mood follows the whole battle, not the view. A fight off screen still puts the march under it.
- `journeys/music.cjs` checks each war's pieces, moods and duck in the real page. The sound of each piece is for Dave
  to hear.
