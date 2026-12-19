---
name: replay-audit
description: Audit how a Field Glass battle plays, for one battle, one war or every battle. It checks the pace, the narration and the scripted sounds against what the map shows, second by second. Use when Dave reports drift between the map and the narrator, units that race, a jump in time while units move, or a sound in the wrong place; when he asks for a pacing, narration or sound audit; and before a PR that moves chapter times, cues, unit keys or speeds.
---

# Replay audit

The other audits each check one thing: `npm run audit:sync` checks each cue against its action, and the
`narration-audit` skill checks the audio and the seams. Neither one compares the actions that have no cue with the
narrator's words. This skill does. It reads every chapter as the viewer gets it: the words, the map and the sounds
on one clock.

## What a good replay is

Dave's rule, 2026-12-18. Judge every chapter against it, in this order.

1. **The replay flows naturally, most of all while a line is read.** A chapter does not have to fit its line by
   running the clock faster. Units that race across the frame look wrong.
2. **Big steps in time belong on still ground.** The clock may jump when little or nothing moves on screen. It may not
   jump while units move.
3. **The map shows an action as the narrator tells it.** An action that plays in the chapter before its line, or the
   chapter after, is drift.
4. **A scripted sound has its source on the map.** The take fits what the cue describes, and the map shows that
   source as the take plays.

Chapter times may be extended or trimmed to get there. Nothing in an audit changes a recorded time, position or
outcome (ADR-0001).

## Scope

One battle, one war or every battle. `npm run audit:replay` takes battle ids, a war (`revolution`, `war-of-1812`,
`civil-war`, `ww1`, `ww2`) or nothing for every battle. The other tools take battle ids only, so get a war's ids
with `--ids`:

```bash
npm run audit:replay -- tarawa                 # the whole sheet for one battle
npm run audit:replay -- --flags ww2            # a war: only the chapters with something to read, and the counts
npm run audit:replay -- --flags                # every battle
npm run --silent audit:replay -- --ids ww2     # the war's battle ids on one line, for the other tools
```

Audit one battle at a time. For a war or for every battle, run `--flags` first for the counts, then take the
battles in order. An agent that has helpers gives each helper one battle and this file. No two helpers take the
same battle.

## 1. Run the tools

From the repo root. `IDS` is the battle ids, or empty for every battle.

```bash
npm run check                              # must pass first: a stale manifest or a broken cue makes the sheets wrong
npm run audit:replay -- $IDS               # the replay sheet (below)
npm run audit:sync -- $IDS                 # the cue sheet: each timed cue against its action, and sounds with no take
npm run audit:narration -- $IDS            # fit, dead air between lines and the audio itself (the narration-audit skill)
npm run audit:sound -- $IDS                # silent and thin sound pools, and actions no layer plays
```

Keep each tool's output in a new run folder outside the repo. `audit:sync` and `audit:narration` exit 1 on a
finding. Each of their findings goes in the report as it stands.

## 2. Read the replay sheet

The sheet prints each chapter in the order the replay shows it:

```
  6. Touchdown   09:10:00 → 09:45:00   line 22.0 s, on screen 30.8 s, chapter speed 20×
     second            0      3      6      9     12     15     18     21    24·    27·    30·
     clock ×          78     78     82     80     67     59     59     59     59     59     59
     frame %        0.9    0.9    1.0    1.0    0.9    0.6    0.6    0.6    0.6    0.4    0.4
      0.0 s            says   Ten past nine.
      0.0 s  09:10:00  shows  boat landing "Crowe's boats, Red 3": 8 craft stop at the reef and the men wade; Crowe, to 09:14:00
      7.9 s            sound  "Machine guns and antiboat guns rake": Japanese machine guns raking the beaches, ww2/mg-11.m4a
     20.7 s  09:35:00  shows  boat landing "L Company's boats, the beak": 6 craft stop at the reef and the men wade; Ryan, to 09:45:00
   ? early: Ryan boat landing here at 09:35:00; the line that names it is the next, 7. On the reef
```

- The first column is the real second of the chapter. `says` is a sentence of the line at the second it starts.
  `cue` and `sound` stand at their words. `shows` is an action the map starts, at the second the clock passes it.
- `clock ×` is the battle seconds that pass in one real second. `frame %` is how far the fastest unit in Follow's
  frame moves in one second, as a percentage of the frame. A `·` after a second marks a column after the line ends.
- `frame %` counts units only. The craft and men of a landing, the aircraft of a drop and the fall of shot are not
  in it. Read their `shows` rows.

Read every chapter, not only the flagged ones. For each chapter answer these:

| Question | A fault looks like |
| --- | --- |
| Does a unit race? | `frame %` high while the line is read. The viewer cannot follow a unit that crosses the frame in a few seconds |
| Is the pace even? | units fast in one part of the chapter and slow in the rest; a `clock ×` that steps up while `frame %` is above zero |
| Where does the big step in time fall? | a high `clock ×` in columns where units move. It belongs in columns where `frame %` is near zero, or between chapters |
| Does the map show what each sentence tells, as it tells it? | a `shows` row whose words are in another chapter; a sentence with no `shows` row near it; an action `(after the line)` that the line told at its start |
| Does the map show something large that no line tells? | a landing, a drop, a rout or a charge with no words in this chapter or the ones beside it |
| Does each sound have its source? | a `sound` row with no `shows` row of that kind near it; a take whose name does not fit the cue's sound (`mg` for a naval gun); the same take twice close together; `NO TAKE` |
| Is a loud action silent? | an airstrike, a ship that opens fire or a charge with no `sound` row near it. A battle with scripted sounds plays no chance gunfire (ADR-0038), so only a cue can sound it |

The lines that start with `?` are the tool's own reading. Each is something to read, not a failure.

| Flag | It means | It is usually a fault when |
| --- | --- | --- |
| `racing` | a unit crosses more of the frame in one second than `audit.maxCross` | always worth a look; worst while the line is read |
| `uneven` | the fastest second is `audit.unevenPace` times the chapter's usual | the fast part and the slow part are the same march |
| `early` | a unit comes on, lands, charges, breaks or surrenders here, and only the next chapter's line names it | the action is a landing, a drop, a charge, a retreat or a rout. A unit that only arrives ahead of its chapter is often right: it must be there to act |
| `late` | the same, and only the line before names it | the line told the action and the map shows it a chapter later |
| `no take` | a scripted sound has no take | always: it is on the search list |

`early` and `late` find a unit by its map label and its commanders' surnames, so a unit the line names another way
is flagged in error, and one the line names for another reason is missed. The limits are in `narration.json`
`audit`. They are Dave's calls. Never change one to shorten a list without saying so.

## 3. Look and listen

For each fault you mean to report, look at the real page with the `verify-field-glass` skill. Take a still at the
battle time of the `shows` row and look at it. Leave out `,play`, which runs the replay on. A battle of more than
one day takes the date:

```bash
bash .claude/skills/verify-field-glass/fg.sh shot <dir> '#tarawa@1943-11-20T09:38,warp' reef-early
```

`journeys/sync.cjs` checks the timed cues and the scripted sounds on the page for one battle. `journeys/narration.cjs`
checks when the page starts and stops each line.

No tool hears a take. Dave judges every sound by ear. Give him a link that plays the chapter with sound, with
`?sound` before the `#`, and say which second to listen at.

## 4. Report

Write the report to `docs/plans/audits/<date>-<scope>.md`, which git ignores. Put the conclusion first: how many
chapters have a fault, of how many, and the worst three. Then one table for each battle:

| Chapter | Kind | What the sheet shows | Proposed fix | Cost |
| --- | --- | --- | --- | --- |
| 6. Touchdown | drift | three boat landings stop at the reef from 09:10; chapter 7 tells it at 09:45 | start "On the reef" at 09:30 | no audio; chapter 7's line speaks no time |

- Kind is one of `racing`, `time step`, `drift`, `sound`, `fit`, `audio`.
- Quote the sheet's line as the evidence. Give the real second and the battle time.
- Cost says whether the fix needs new audio, moves a recorded time (then it is not a fix), or changes the engine.
- List what you read and did not report, with the reason, so a flag is not read twice.
- Say what you could not check. Sounds are always on that list.

An audit changes no file in the repo. Fix only when Dave asks.

## 5. Fix

Rerun the sheet after each change. Dave watched the first fixes of this kind on 2026-12-18, at Bastogne's "Three
teams" and Tarawa's "On the reef", and said they look right. Use them as the pattern. Each one moves only what the
battle's `sources` lists as placed by inference. Never move a recorded time.

**Units that race**

1. **Trim a march the line does not tell.** Do not draw a drive in from the map's edge. A unit appears where the
   record first places it, or it covers a last short stretch at a walk.
2. **Start a march on its words.** Give the words a timed cue (`t`), and start every unit that the sentence sends at
   that time. A timed cue in the first chapter needs the battle to start when that chapter does; `audit:sync` says so
   when it does not.
3. **March at one even pace.** A march at road speed is a burst and then a halt. Make it last the stretch its line
   covers. Take the pace from a march in the chapter that has a recorded end, and give the other units the same, so
   no unit races another.
4. **Look at every unit in the frame.** One fast column of the other side brings the flag back.

**Drift**

5. **Move the action's inferred minutes into the chapter that tells it.** For a landing, move its `from` and `until`.
   `npm run check` then says the earliest its men can be ashore. A long wade sets how late the craft may ground, so
   a landing may have to ground a second or two before its line begins.
6. **Move the chapter's start** (`t`) only when its line speaks no clock time and its start is not recorded.

**Sounds**

7. **Move a sound's cue to the words that tell its source,** or change its take. Dave hears each change.

**Last**

8. **Cut or rewrite the line.** This needs new audio. `tools/narrate.py` spends credits, so Dave decides.

Two things that look like fixes and are not:

- A lower chapter `speed`. The clock still ends the chapter within twelve seconds of its line (ADR-0050), so the
  units move as fast as before.
- A chapter with too much movement for its line. The pace rule (`PACING` and `chapterClock` in `sim.js`) fits each
  chapter to its line and at most twelve seconds more. When trimming and an even pace are not enough, report the
  chapter as a finding against the pace rule. Do not change the rule in an audit: that is a new ADR and Dave's
  decision.

A timed cue makes the clock step at its words. That is right when the units cross little of the frame on both sides
of the step. Check the `frame %` row there.

After a fix: run `python3 battles/<id>/make.py`, then `npm run check`, then the tools in step 1 again, then
`journeys/sync.cjs` for the battle. Give Dave a link to watch the chapter. The PR lists each moved time and the
source line that lets it move.

## Not covered

- Whether a take sounds right. Dave hears it.
- Whether a script works as a story (`docs/specs/narration.md`, Period scripts).
- The speed of landing craft, wading men, aircraft and parachutes. The sheet times when they start and does not
  measure how fast they move on screen.
- Zoom. The sheet measures Follow's frame for the chapter. A viewer who zooms in sees units move faster.
- The opening shot and the Outcome.

## Proof it can fail

Two faults Dave saw on the page on 2026-12-18. The sheet showed both at commit `e8e1973`, before they were fixed:

- Tarawa, 6. Touchdown: `? early: Ryan boat landing here at 09:35:00`, and three `boat landing` rows that said the
  craft stop at the reef and the men wade, at 09:10, 09:30 and 09:35. Chapter 7, "On the reef", told it from 09:45.
- Bastogne, 1. Three teams: `frame %` was 11.0 for the first twelve seconds and 1.3 at the end, with `? racing`,
  `? uneven` and the teams' `moves` rows ten seconds before the line says "sends Roberts's tanks out".

After a change to `tools/replay-audit.mjs`, or to `actions` or `replaySheet` in `sim.js`, break a battle and find
the fault in the sheet. Both of these were run on 2026-12-18:

- In Bastogne's `make.py` change `out("ohara_t", ...)` to `drive("ohara_t", OUT, ..., h=100)`, then run `make.py`
  and the sheet. Chapter 1 gets `? racing: O'Hara crosses 13% of the frame a second` and `? uneven`.
- In Tarawa's `make.py` set "2/2's boats, Red 2" back to 09:30 and 09:40. Its `boat landing` row moves from chapter 7
  to chapter 6. No flag marks it, because the line does not name that unit: this is why every chapter is read.

Then undo the edit and run `make.py` again.
