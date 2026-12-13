# ADR-0042: Music: period marches on the start screen, a documentary score in the battles

**Status:** proposed, 2026-12-13. Settles "Open: music" in `docs/specs/battle-sound.md`.

## Context

The Settings panel has had a Music slider since ADR-0014, and it only stored its value. The sound spec left music
open, with four options. It ruled out AI-generated music. It said music would play in the opening shot and in quiet
stretches and fade out when fighting starts, so that it would not clash with the `drum` loop. Since then drums have
left the overhead mix, and the narrator reads every battle.

Dave asked on 2026-12-13 for music matched to three moods: the march in, the battle and the aftermath. He asked for
recorded music only, with the performance itself (not only the tune) in the public domain or under CC0 or CC BY, and
for music to stay under the narration and the battle sound. A first version played a period march and a period
aftermath per war in the battles. Dave heard it and asked for the period marches on the start screen instead, and for
something more generic in the battles: public domain orchestral music, in the manner of a Ken Burns documentary.

## Decision

- **The start screen plays the march of the war on show.** Choosing another war on the timeline crossfades to its
  march. Opening a battle fades it out. The marches are US military bands' own recordings, from Wikimedia Commons. A
  recording that a soldier, sailor or Marine made as part of their duties is a work of the US government, and so it is
  public domain in the US. The Old Guard's album *Celebrating 50 Years* is also released as CC0. Every tune is far
  older than 1931, and every arrangement is the band's own or the composer's.

  | War | Start-screen march |
  |---|---|
  | Revolution | Old Guard Fife and Drum Corps, camp duty with Yankee Doodle |
  | War of 1812 | Old Guard Fife and Drum Corps, The President's March (1789) |
  | Civil War | USMA Band, When Johnny Comes Marching Home (1863) |
  | World War I | Marine Band, The U.S. Field Artillery (Sousa, 1917) |
  | World War II | Coast Guard Band, Colonel Bogey (1914) |

- **The battles play an orchestral score shared by every war.** The recordings are Musopen's of 2012, which Musopen
  released into the public domain. Each composition is long out of copyright. There are three moods, with a pool of
  two pieces each:

  | Mood | Pieces |
  |---|---|
  | Approach | Dvořák, "American" Quartet, Lento (whole). Brahms, Symphony No. 3, Poco allegretto (whole) |
  | Battle | Brahms, Symphony No. 1, opening (266 s). Beethoven, Coriolan Overture (376 s) |
  | Aftermath | Grieg, The Death of Åse (whole). Beethoven, "Eroica", Marcia funebre, first part (268 s) |

  Each battle takes one piece from each pool, chosen from its id, so a battle always has the same music and the
  battles do not all sound alike. A second piece in a pool needs no code.
- **When each plays.** The approach plays through the opening shot and the quiet stretches. While anything fights (a
  unit firing, skirmishing or charging, or an air strike or bombardment), the battle piece plays all but silent.
  It holds 12 real seconds after the fighting stops, so a lull between volleys does not swap the pieces. A piece that
  fades out waits where it stopped and goes on from there when it comes back. The aftermath begins when the last
  fighting is over and the story is in its last chapter, whichever comes later. It plays once, and then the music is
  done. Where the fighting runs to the battle's end, the aftermath plays over the last frame, after the clock stops.
- **Very low, so it never clashes with the battle sound.** Dave heard a first mix and asked for the score to be very
  low, brought up only in the calm stretches, and even then kept low. Each piece is levelled to -20 LUFS with one fixed
  gain and a true peak under -1.5 dBTP (`tools/make_music.py`). An orchestral piece with wide dynamics stops at the
  peak ceiling and so is a little quieter than the target. Each mood then has a share of the slider's level: 0.3 for
  the approach, 0.4 for the aftermath, 0.05 under the fighting, and 0.6 for the start screen, which has nothing to
  clash with. With the slider at its default of 40, the approach plays at about -38 LUFS, some 20 dB under the
  narration's -18. Under the fighting it is near -54 LUFS, felt more than heard.
- **Always under the narrator.** While a line is read, the music ducks a further 12 dB, as the battle sound does.
- **One mute.** The speaker on the bar, `m` and the Battle sound switch turn battle sound and music off and on
  together (`fieldglass.sound`).
- **Silent when nothing plays.** The battle's cover is silent. A pause fades the music out. The `,warp` screenshots
  play none.
- **Plain `<audio>` elements, not the battle sound's `AudioContext`.** Music needs no ear, pan or filter. An element
  streams a long file instead of decoding all of it, and music then does not depend on battle sound being built. The
  levels ease each frame in `music.js`. A piece loads on the first frame that wants it, and browsers play nothing
  before the first click.
- **On by default.** Dave heard the score and the start-screen marches, and on 2026-12-13 asked for battle sound and
  music both to be on by default. Until then each had been held off behind `?sound` and `?music`. Those flags now do
  nothing; `?mixer` still shows the battle sound's faders.
- **The files live in `music/`, not `sounds/`.** `sounds/` is the sound library, sorted by era and cue, and its
  manifests, checks and studio deal in takes. Music is not a take and has no cue, era or layer.

## Considered and left out

- Period music in the battles: a march and an aftermath per war (Lowlands Away, the Star-Spangled Banner, Taps, Last
  Post, the Navy Hymn). It was built first. Dave preferred the period marches on the start screen and a more generic
  score in the battles, and the aftermath pieces were dropped.
- Musopen's older uploads, such as its Dvořák "New World" Largo. Their performers are not named, and the recordings
  rest only on the uploader's word that they are public domain. Every battle piece is from Musopen's own 2012
  recordings.
- European Archive recordings on Commons. They are public domain in Europe after 50 years, but a US recording of the
  1950s is protected in the US for 110 years.
- Glenn Miller's "American Patrol" (Commons marks it public domain from Miller's death). It is a commercial recording
  from 1942. A US recording of that year is protected until 2043, and Jerry Gray's arrangement may be too.
- The Marine Band's "Chester". It is William Schuman's overture of 1956, not Billings's hymn, and Commons marks it free
  only because the copyright was not renewed. That is not certain enough.
- "Ashokan Farewell", the tune most people hear as the Ken Burns sound. Jay Ungar wrote it in 1982, so it is under
  copyright.
- CC BY underscore by living composers. Public domain recordings of the classical repertoire were enough.

## Consequences

- A new war needs a start-screen march in `music/manifest.json`, and each battle mood needs at least one piece, or
  `npm run check` fails.
- The score is not about one side or one war, so it suits a British or a German victory as well as an American one.
- The mood follows the whole battle, not the view. A fight off screen still brings in the battle piece.
- `journeys/music.cjs` checks the start screen and each mood and duck in the real page, on one battle per war. The
  sound of each piece is for Dave to hear.
