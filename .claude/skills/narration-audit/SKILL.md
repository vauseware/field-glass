---
name: narration-audit
description: Measure Field Glass's narration audio and the seams between lines, and check from the script alone that each line fits its chapter, so hours of narration need not be heard end to end and no line is paid for twice. Run the budget table before writing a battle's scripts, the fit check before tools/narrate.py, the whole audit after every batch and before a narration PR, and when a change touches narration.json encoding or audit limits, tools/narrate.py, a battle's narration scripts, chapter times or speeds, or sim.js advance.
---

# Narration audit

`tools/narration-check.mjs` (run by `npm run check`) checks the scripts and that each line's file is current. It never opens the audio. This skill measures the audio itself.

## Command

From the repo root, macOS with `ffmpeg` and `ffprobe` on PATH:

```bash
npm run audit:narration                        # every battle with audio or a narration script
npm run audit:narration -- fort-fisher         # named battles
npm run audit:narration -- --budget saratoga   # before writing scripts: each chapter's time on screen and the characters that fit
npm run audit:narration -- --fit saratoga      # before paying: only whether each line fits its chapter
npm run audit:narration -- --join saratoga     # each line that does not fit, joined with the chapter before or after
npm run audit:narration -- --lint saratoga     # spoken-script hygiene: map/source leaks, formula tags, pre-metric units, voice rules
```

`--budget`, `--fit`, `--join` and `--lint` need no audio for the battle. They predict a line from its script and the pace of the voice's measured lines, taken `predictMargin` long. A voice with fewer than 5 current lines, as when every narrated battle of its war has a new script, uses the pace pinned in `narration.json` (`voices.<id>.pace`). After a batch of audio, `--pace` prints each voice's measured pace; pin it if it moved. Write each script inside the `fits` column, and pass `--lint` with zero findings on every new or rewritten battle. `tools/narrate.py` runs `--fit` itself and sends nothing while a line fails, unless `--force`.

Exit `0` when nothing passes a limit. Exit `1` prints each check's count with its five worst findings, and writes every finding to `.cache/narration-audit-findings.txt`. A first run measures each file (about 9 s for the first 34 minutes of narration, so about a minute for four hours). Later runs reuse `.cache/narration-audit.json` and measure only files that are new or changed.

## What it checks

Per line, against `narration.json` `encoding` and `audit`:

| Check | Fails when |
| --- | --- |
| format | not mono AAC at `sampleRate`, or bitrate more than 15% off `bitrate` |
| loudness | integrated more than `lufsBelow` LU under `lufs` (the peak cap in `encode()` turned it down), or over by `lufsAbove` |
| true peak | over `truePeak` by more than `truePeakOver` |
| lead silence | speech starts more than `leadMax` s in. A short lead is not checked: the voice starts tight, and Dave heard no cut until the first 5 ms peaked near -6 dBFS |
| tail silence | speech ends within `tail[0]` s of the end (a cut word), or more than `tail[1]` s before it |
| starts on sound | the first 5 ms peak above `onsetDb`: a clipped first word |
| ends on sound | the last 5 ms peak above `endDb`: a cut last word or a click |
| DC offset, clipping | mean above `dcDb`; any sample at full scale |
| manifest | `manifest.json` `seconds` more than 0.05 s off the file |
| speaking rate | words per second more than `rateSpread` off the median of that voice's lines (5 lines or more): a rushed, dragged or truncated take |

Per seam, as the page plays it with no holds (default and chapter speeds, Follow and Time-lapse on, `sim.js` `advance`, and for dead air the clock's hurry after each line, ADR-0035):

| Check | Fails when |
| --- | --- |
| fit | the line and the `beat` after it need more than the chapter's time on screen divided by `minPace` (a chapter and the `joined` chapters after it are taken as one run, each line starting when its chapter does or the line before ends): the clock would have to run under that share of the chapter's pace to let the line end. A line with no current file is predicted from its script. A closing chapter is printed as a note, not a finding: the battle is over. So is the opening run, with how long the clock waits at its start: the page reads the opening lines before the map moves |
| dead air | the gap from one line's speech to the next, the rest of the chapter after the hurry plus tail and lead silence, passes `maxAir` s. The hurry brings the next line within 20 s of the line before at up to 4× the chapter's pace, so `maxAir` is 22: those 20 s, each file's edge silence and the hurry's ease-in |
| seam level jump | short-term loudness at the end of one line and 3 s into the next differ by more than `seamJumpLu` LU. About 2 LU is ordinary sentence cadence: a line ends a median 1.2 LU under its integrated level and starts 0.8 LU over it |
| no audio | a narrated battle has a chapter with no file |

## Reading the findings

- Fix a take by regenerating it, not by editing the file: `tools/narrate.py` names files by what made them. A cut start or end, a click, a rate outlier or a quiet peak-capped line usually means a new generation of that line.
- Fix a line that does not fit in the chapter or the script, cheapest first: lower the chapter's `speed` or move its `t` (no characters), mark the next chapter `joined` in the battle's `make.py` (no characters; `--join` lists the joins that fit and how many seconds each title then waits), or cut the script to the length the finding names and mark the chapter `brief` (docs/specs/narration.md, The line and its chapter).
- Dead air left over `maxAir` is a chapter too long for the hurry's 4×. Fix it, cheapest first: raise the chapter's `speed` or move the next chapter's `t` (no characters), or add a chapter with its own line in the gap. A quiet stretch Dave accepts stays as it is.
- The limits are Dave's calls. Change them in `narration.json` `audit`, never in the script, and never loosen one to turn a run green without saying so.

## Not covered

- Whether a script works as a story. The three story checks in docs/specs/narration.md (Period scripts) are judged by reading the scripts in order, before `tools/narrate.py`.
- Tone or timbre drift between generations of the same voice.
- Stale context: `narrate.py` sends the neighbouring scripts as `previous_text`/`next_text`, but the file hash leaves them out. A rewritten chapter leaves its neighbours' takes current.
- A cut that lands in a pause. Trimming the same line at 0.6 s instead of 0.35 s starts it quiet, and nothing flags.
- Words said wrong. `narration-check.mjs` compares the scripts with the text; nothing compares the audio with the script.
- When the page actually starts or stops a line, and the hold logic. `journeys/narration.cjs` drives that live.

## Proof it can fail

Each check was seen to fail on a broken copy of Bunker Hill's first line, swapped in and then restored:

- +6 dB failed loudness, true peak, clipping and DC offset.
- −4 dB failed loudness, and −8 dB the seam level jump.
- 2 s of padding failed tail silence long and manifest.
- Cutting the first 0.35 s failed starts on sound (-3 dBFS in the first 5 ms) and manifest.
- Adding DC failed DC offset.
- Resampling to 48 kHz failed format.
- `atempo=1.3` failed speaking rate and manifest.

The fit check failed on 15 lines of the four narrated battles from their files before the joins, slower speeds and the opening wait, and passes on them now, and on 9 chapters of Saratoga from its text alone. `ELEVENLABS_API_KEY=invalid python3 tools/narrate.py saratoga` then stops with "nothing sent" before any request.

After a change to `tools/narration-audit.mjs`, repeat one of these, then restore the file with `git checkout -- battles/<id>/audio/<file>`.
