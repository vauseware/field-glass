---
name: formal-verify-opening-landing
description: Formally check that Field Glass's opening shot lands on the frame the first playing Follow step will use (ADR-0009). It is part of the verify step of any feature or bug fix on the opening, Follow or time-lapse path, beside the verify-field-glass journeys. Use when a change touches startOpening, updateCamera, step (including its narration hold), advance, eventAt, activity, actionBox, followBox, lookAhead, lapse defaults, battle start times/chapters, or when claiming the opening no longer jumps after the title.
---

# Formal verify: opening lands where play Follows

## When to run

Run it when a change touches any row of Coverage below, when a battle's start time or first chapters change, or when you are about to claim the opening no longer jumps. Also run it after editing the check itself.

It is part of verifying such a change, and no journey replaces it. `opening.cjs` in **verify-field-glass** shows the opening shot on the battles it is given. This check compares, on every battle, the box the opening settles on with the box the first playing step frames. When the change also alters what the viewer sees, run the verify-field-glass journeys as well. Never change the check to clear a finding: it stands until the product code is fixed.

## Property

The opening shot's camera target is the box Follow has settled on for the first chapter, and the first playing step keeps that box. The clock stays frozen until the ease finishes. If this breaks, the title sequence eases onto one frame and Follow then moves to another.

Harm in one sentence: the viewer watches a four-second ease onto the first chapter, then the map slews when play takes over.

## Tool and why

A Node property check over every battle in `battles/index.json`, DOM-free. Both sides call the code the page calls, `followBox` and `lookAhead` in `sim.js`, so there is no formula to keep in step. No TLA+, no browser: the failure is a deterministic mismatch of two boxes at `t = startT`. One command, no extra install.

## Coverage

| What | Where |
| --- | --- |
| Opening side: Follow stepped with the clock still until its box settles | `app.js` `startOpening` + `updateCamera` before `setPlaying(true)` |
| Play side: the clock moves one frame (1/60 s and the 0.1 s cap), then Follow steps | `app.js` `step`; `sim.js` `advance`, `activity` |
| Narration hold: with Follow on and a line playing, `step` keeps the clock still when the frame would leave the chapter or the battle. The browser decides whether a line is playing, so the check tries both clocks whenever the hold could fire | `app.js` `step` (`hold`, `speaking`); `sim.js` `eventAt` |
| The framed box and its look-ahead | `sim.js` `followBox`, `lookAhead`, `actionBox` |
| Promise | `docs/adr/0009-opening-shot.md` ("lands on the frame play uses") |

**Out of scope:** panel clear-rect fit and zoom math (`followAim`, `easeCam`), reduced-motion beats, seek/skip/`endOpening`, dawn wash, battles opened mid-way, and when audio starts or ends.

**Sync commit:** `ebaa31e` — last confirmed that this check describes the covered code. Move this forward only after you re-read those sites and confirm `startOpening` and `step` still make the calls the check makes.

## Command

From the repo root:

```bash
node tools/formal/opening-landing.mjs
```

Exit `0` only when, for every battle, the first playing step keeps the opening's box within 1 m. Exit `1` prints each finding in battle terms (quiet vs busy start, how far the clock moved, both boxes).

Findings are real. Do not soften the property, shrink the battle set, or widen `EPS` to make a red check green. Do not change product code unless the user asks; report the counterexample.

## Reading a failure

1. `FAIL` naming a battle means the opening settles on one box at that battle's start and the first playing step frames another.
2. `first play sets lapsing=true` with a large clock move means Time-lapse hurries on the first step and the action leaves the held box at once: the look-ahead or the box's margin no longer covers the first frame.
3. A box of `null` on the opening side means the ease has nowhere to go, then Follow moves to the first chapter.
4. A modelling error looks different: both boxes equal in the log but the live page still moves (the fit into the panel clear-rect is out of scope here), or `startOpening` no longer settles Follow through `updateCamera` (update the check to make the calls it makes, then re-run).

## Broken-variant proof

The check must be able to fail. In a scratch copy of `tools/formal/opening-landing.mjs`, give the opening side the look-ahead `startOpening` used before #129: replace `lookAhead(b, t, speed, lapseOn)` in the settling loop with `speed * 4`. Run the copy and expect `FAIL` at both frame lengths for `trenton-princeton`, `fort-fisher`, `somme` and `cantigny`, the quiet starts whose first hurried frame leaves the smaller box. Fort Fisher also fails `held for the line` at `dt=0.100`.

To prove the hold branch can fail, make a second scratch copy that turns Time-lapse off while the line holds: replace `lookAhead(b, t1, speed, lapseOn), dt)` with `lookAhead(b, t1, speed, !held && lapseOn), dt)`. Expect exactly one `FAIL`: `fort-fisher` at `dt=0.100, held for the line`. That is the only battle whose first 0.1 s hurried frame crosses into its second chapter.

Delete the copies and confirm the real check passes.

## Baseline at sync commit

At `7564b2f` the check failed on quiet starts, where the opening sampled `speed * 4` and the first playing step `lapse * 4`. The bug dates from `c2f5396`, which added the opening shot; #129 fixed it by predicting `lapsing`. At the sync commit Follow looks ahead through `lookAhead`, which walks the quiet and busy stretches as `advance` does, and holds its box (`followBox`); every battle passes.

At `ebaa31e` (narration, #88) `step` gained the hold for a playing line. The check now tries the held clock beside the moved one; every battle passes both, and Fort Fisher is the one battle where the hold can fire on the first frame.
