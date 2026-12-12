# Sound studio

One page to finish Field Glass's sound: every scripted sound in every battle, the scripted sounds with nothing to
play, and every other take in the library. You hear a sound, cut it, change it for another, find or make a new one,
and mark it final, all from the page. `docs/specs/battle-sound.md` sets the rules it works to, and ADR-0038 says what
a scripted sound is.

This folder is a research tool. `tools/build.sh` does not copy it into `dist/`, so it never deploys.

## Run it

```bash
npm run studio          # from the repo root; then open http://localhost:8017/
```

The studio has its own small server (`server.mjs`, Node, no packages), because the page changes files. It listens on
this machine only. Cuts need `ffmpeg` with `aac_at` (macOS) and `ffprobe`. A search of freesound needs the key in
`~/.config/freesound/api_key`. The voice scan needs `whisper-cli` and a model, as `npm run cues:narration` does.

## The four tabs

- **Scripted**: the battles on the left, each with how many of its scripted sounds are final. The middle lists the
  battle's scripted sounds by chapter: the narrator's words, what is heard, and the take. The right is the bench.
- **Gaps**: the same list over every battle, kept to the sounds with nothing to play: no take, a take that is not
  in the library, or a rejected take.
- **Background**: every take in the library, by kind. "Not scripted" is the default list: the takes no cue names.
  "Downloaded, never cut" lists the clips in `tools/sound-audition/refs*/` that no take was cut from.
  "By type, most cues first" (or open `/#types`) lists the takes the scripted cues name, grouped by era and kind,
  the type with the most cues first and, within a type, the take with the most cues first. Each row says how many
  cues and battles use the take. Keep (K) or reject (X) judges the take for every cue that names it, and the headings
  count the takes decided and the cues they cover. Shifts and final marks stay per cue.
- **Finish**: where every battle stands, the held layers that are silent or thin, `npm run check`, and what has
  changed on disk.

## The bench

- **Under the narrator** (Enter) plays the line from a few seconds before the cue's words, with the sound coming in
  on them at the scripted layer's level. This is how a viewer meets it.
- **Timing** moves a scripted sound against the narrator: `,` and `.` nudge it 0.1 s earlier or later (0.5 s with
  Shift). It plays again under the line after each nudge and saves itself as the cue's `shift` (ADR-0039).
- The waveform is the review page's: marks to drag, Take and Source views, zoom to single samples. **Spectrum** (H)
  draws frequency against time; a voice shows as stacked wavy bands. The stats give the selection's loudness in LUFS.
- **Fades**: the round handles at the in and out marks, or the Fade in and Fade out boxes, set how long the sound
  takes to come up and to die away. P plays the selection with them. They are baked into the take by the next cut and
  kept in its manifest entry as `fade`. A take with none has 50 ms at each end.
- **Loop overlap**: the square handle near the end, or its box, sets the seconds a repeat of the take overlaps the one
  before. **Play looped** (R) plays the take round about four times, each repeat fading into the next, as the game
  does. The overlap is kept in the take's manifest entry as `loop` as soon as it is set.
- **Lasts** sets a scripted sound's `hold`: the seconds it goes on, with its take going round (ADR-0040). Empty plays
  the take once. Under the narrator plays it for that long.
- **Cut to the marks** cuts the take again from its source clip with `apply_trims.py`: mono, -18 LUFS, with its fades.
  **Level again** cuts the same span again. A take is shared, so every cue and layer that plays it gets the new cut.
- **Scan for voices** (V) has whisper listen for words. What it hears is drawn on the wave and kept as a chip.
- **Reject** (X) parks the take with a reason. The file and its credit stay, so **Restore** brings it back. The cues
  that named it go to the gap list, unless you untick that.
- **Mark final** (F) marks the scripted sound final and moves to the next. A sound stops being final when its take is
  changed or cut again. **Keep** (K) does the same for a background take.
- **Undo** (Z, or Ctrl or ⌘ Z; the button is at the top right) takes back the last change, one step a press: a click
  or drag on the waveform, a moved mark, final, keep, reject, restore, a changed take or description, a move against
  the words, how long it lasts, a loop overlap, and a cut. Undoing a cut cuts the old span again, so the file is encoded afresh. A downloaded clip, a new
  take and a note are not undone. The list of steps is the page's own, and a reload empties it.

## Change a sound for another

Under the bench, four ways to find a sound:

- **Library**: the era's takes and the shared ones. `[` and `]` step through them and play each; U uses the one on
  the bench.
- **Downloaded clips**: the audition passes' clips that no take was cut from, newest first. A clip filed while the page is open,
  by another session or by `studio.py pull` or `bring`, shows up within 5 s, with no reload, and the Undo list stays.
  A notice names it; click the notice to open the clip on the bench.
- **Search online**: freesound, Wikimedia Commons and archive.org, by `fetch_refs8.py`'s own searches and licence
  rule (CC0, public domain, CC BY, CC BY-SA). Download puts the clip in `tools/sound-audition/refs9/` with its credit.
- **Add a file**: a sound file you downloaded yourself, from a site the searches do not reach. Give the page it came
  from, its title, its author and its licence as that page states it. Only CC0, public domain, CC BY and CC BY-SA are
  offered, so a site's own licence (Pixabay's, "royalty-free") or a non-commercial one cannot go in. The file lands in
  `refs9/` like a download, and a take is cut from it the same way.
- **Synthesize**: recipes made in the page from noise and oscillators. Render until one sounds right, then keep it.
  The spec keeps synths out of the World Wars, so there a synth is a labelled stand-in.

A clip opens on the bench. Mark at most 10 s of it (30 s for `air` and `transport`), name its kind, and cut it into
the library. The take gets the clip's source, author and licence, so the battle's Sources dialog credits it.

## What it writes

| File | When |
|---|---|
| `battles/<id>/make.py`, `battle.json` | a cue gets another take, no take, a shift, or new words for what is heard |
| `sounds/<era>/manifest.json`, `sounds/<era>/*.m4a` | a take is cut, added, rejected or restored |
| `tools/sound-audition/refs9/` | a clip is downloaded, or a synth render is kept |
| `tools/sound-review/sources.json` | a new take is cut: the clip it came from |
| `tools/sound-studio/state.json` | a sound is marked final or kept, a note, what whisper heard |

`studio.py` changes a cue by finding its `cue("<words>", ...)` call in `make.py`, rewriting one argument and running
`make.py`. It keeps the change only if `battle.json` then differs in that cue alone; else it puts both files back and
says so. Nothing is committed for you: look at `git diff`, run the check, and commit.

Before testers hear it: every battle done on the Finish tab, `npm run check` passing, the new clips' row added to
`THIRD_PARTY.md` (the Finish tab writes it), and the commit.
