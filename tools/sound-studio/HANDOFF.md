# Sound studio: handoff (delete before merge)

Dave's deadline: every scripted and background sound final before Saturday 2026-12-12, for his testers.

## Done and checked in headless Chrome (Linux, ffmpeg's own `aac` through `FIELDGLASS_AAC=aac`)

- The four tabs, the bench, the keys.
- Mark final and keep, with `state.json`.
- Change a cue's take (three spellings of a take, and widening a make.py helper for a take from `common/`).
- Cut to the marks, and a new take from a clip (a kept synth render).
- Reject a take named by 12 cues in 12 battles: parked, and each cue sent to the gap list.
- The check and the git status on the Finish tab.

## Run on the Mac mini, 2026-12-11

Search (freesound and Commons), download, a new take and a recut with `aac_at`, and the voice scan all pass. The run
found two bugs, both fixed: the voice scan dropped "(speaking in foreign language)" and "(laughing)", and a span past
a clip's end was written to the manifest as asked. Freesound matches every word, so short queries find more.

## Known

- `npm run check` fails on `main` already: 19 chapters say "its audio is for an older script" after PR #319.
  That needs `tools/narrate.py`, which only Dave runs. It is not a sound problem.
- ElevenLabs sound effects stay out (spec, Dave 2026-12-02). Ask Dave before adding them as a way to make sounds.

## Next, in order

2. Edit a take's words (kit, equipment, stand-in) from the bench: the server has `POST describe`, the page has no form yet.
3. Loudness chip in the lists for takes far from -18 LUFS.
4. A journey for `verify-field-glass` that drives the studio.
5. Retire `tools/sound-review/` into the studio once Dave has used it.
