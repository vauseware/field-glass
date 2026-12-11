# Sound review

A page for hearing every sound Field Glass plays, one at a time, and marking where each should start and end. It
lists every take in `sounds/` by the way the game plays it, and every narration line by battle. Each opens in a
waveform you can zoom down to single samples, with an in and an out mark to drag. A third tab lists what the battles
show that has no sound, or too few takes.

To change sounds and not only mark them, use the sound studio in `tools/sound-studio/` (`npm run studio`). It has this
page's waveform and adds the scripted sounds, the gaps, search, synths and the cuts themselves.

This folder is a research tool. `tools/build.sh` does not copy it into `dist/`, so it never deploys.

## Run it

Serve the repo root, not this folder: the page reads `sound.js`, `sounds/`, `battles/` and the audition clips.

```bash
python3 -m http.server 8000      # from the repo root
```

Open http://localhost:8000/tools/sound-review/. Add `#narration` or `#gaps` to open on that tab.

## What the page shows

- **Library**: every take, grouped by the layer that plays it (aircraft, artillery and tank guns, naval guns, shell
  bursts, big explosions, small arms), then the cues no layer plays yet (transports, cavalry, field beds, whistles,
  scattered shots). Each take says which battles play it, using the same `playable()` the game loads takes with.
  Chips mark a parked take, a stand-in, a take no battle calls for, and what a scan of the file finds: quiet over
  -40 dBFS at either end, and samples at full scale.
- **Narration**: each battle's lines in chapter order, with the chapter's script.
- **Silent and thin**: the rows of `npm run audit:sound`, from the same `audit()` in `sound.js`, and the takes and
  synth recipes in the library that nothing plays.

The **Take** view is the shipped file, as the game plays it. The **Source** view is the whole clip in
`tools/sound-audition/refs*/` the take was cut from, before levelling, with the shipped span dashed. Marks can move
anywhere in the source, so a take can grow as well as shrink. Play selection previews the cut with the 50 ms fades the
export adds; Far adds a 1.4 kHz low-pass. The keys are listed under the waveform.

Marks, verdicts (OK, Trim, Edit, Replace, Park) and notes stay in the browser's local storage. **Save marks**
downloads them as `sound-marks-<date>.json`; **Load marks** reads one back.

## Apply the marks

```bash
python3 -I tools/sound-review/apply_trims.py ~/Downloads/sound-marks-<date>.json --dry-run
python3 -I tools/sound-review/apply_trims.py ~/Downloads/sound-marks-<date>.json
```

The script cuts each marked take again from its source clip with `export_pools.prepare()`: mono, -18 LUFS, 50 ms
fades, AAC with `aac_at`, so it needs macOS's ffmpeg. It rewrites the take's `seconds`, `trim` and `gainDb` in its
manifest, and moves an aircraft pass take's `peak` with the new start. A Park verdict parks the take, with its note
as the reason. `--unpark` brings back a parked take given OK or Trim. It lists narration marks, and the Edit and
Replace verdicts with their notes, for a person to act on. Run `npm run check` after it.

Each applied review's marks file is kept in `marks/`, as the record of what was heard and decided.

`sources.json` maps each take to the clip it was cut from. Several clips can share one source URL, so
`apply_trims.py --map` picks the clip whose span has the same loudness envelope as the take. Rerun it after
`export_pools.py` adds takes.
