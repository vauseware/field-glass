# ADR-0038: The clock follows the voice, and sounds are scripted with it

**Status:** accepted, 2026-12-10. Dave reviewed the pilot on Lexington and Concord and accepted it; the other battles follow it one war at a time.

## Context

Every battle is narrated (#285). A line starts with its chapter, and the clock then runs at the chapter's speed, so
the narrator and the map each keep their own time. Dave watched Lexington and Concord and found the action well behind
the narration. At the North Bridge the narrator says "The regulars fired" while the militia are still marching to the
bridge.

The page was measured on 2026-12-10, in headless Chrome, a frame at a time. As the narrator says "fired", 21.5 seconds
into the line, the clock reads 09:23:37 and Laurie's companies fire at 09:29: 22.5 seconds late, even with the hurry
after the line (ADR-0035). "Fire, for God's sake" is 18.7 seconds early for the militia's fire, and "broke back toward
the town" 13.1 seconds early for the retreat. Over the battle's 36 such phrases, the action came up to 22.5 seconds
after its words and up to 20.5 seconds before them. Two were within one second, and 23 were more than five
seconds out.

No chapter `t` or `speed` fixes this. A line tells several actions, and the speech between two of them has nothing to do
with the battle time between them: eight minutes of marching pass in 14 seconds of speech, then three minutes of
firing take ten.

The battle sound had the same fault in another form. The overhead mix (docs/specs/battle-sound.md) plays chance events
while the map shows firing. It cannot place the one shot on Lexington Green under the words "a shot went off". Dave
asked for sounds scripted with the narration, as the base layer of each battle, in place of the chance mix.

## Decision

- **A chapter has cues.** `events[].cues` is a list, in the order the words are spoken. Each cue has `at`, words that
  stand once in the chapter's line. The cue's moment is the first of those words. A cue may have `t`, the battle time of
  the action the words name, with the `unit` that acts and the `state` it is then in. It may have `sound`, what is
  heard, and `take`, the library take that plays for it. `validate` checks the words, the order, that `t` is inside
  the chapter and never before the cue ahead of it, and that the unit is on the map and in that state at `t`.
- **The moment comes from the audio.** `tools/narration-cues.mjs` aligns each line's script with the words whisper.cpp
  hears in the encoded file, and writes the second each cue is spoken at into the audio manifest (`cues`, beside
  `marks`). The sentence starts it finds are checked against `marks`, which come from the pauses alone: on Lexington
  and Concord the two agree within 0.53 seconds.
- **While a line is read, the clock follows the voice.** With Follow on and the chapter's own speed, the clock runs at
  the rate that brings it to the next cue's `t` as that cue's words are spoken (`followRate` in `sim.js`). When it is
  there first, it waits for the words. After the last cue it keeps the chapter's speed, and after the line it hurries
  as before. The voice is the master: the rate has no cap in the page. Recorded times do not move (ADR-0001); only
  the pace of the clock between them changes.
- **Only for a line that is read.** A speed the viewer picked, Follow off, a scrub, an arrow key, a chapter with no
  file or the Narration slider at zero: the clock keeps its own pace, as ADR-0035 has it.
- **The same rule in the model.** `walk` in `sim.js` follows the voice as the page does, so the start screen's
  runtimes and the audits count it. `cueSheet` gives, for each cue, the real seconds between its words and its action.
- **Two limits, in `narration.json` `audit`.** `maxSync` is 1 second between the words and the action. `maxFollow` is
  6: the clock may run at up to six times the chapter's speed to keep up. `npm run check` fails a cue past either, a
  cue with no moment in the manifest, and a take the library does not have. `npm run audit:sync` prints the cue sheet.
  Both numbers are first values for Dave to set.
- **A cue with a take is a scripted sound.** It plays once, as its words are spoken, from the cue's unit (or the middle
  of the view), through the ear every sound is heard through. It is a new layer, `script`, with its own fader at
  −6 dB. It does not duck under the narrator, whose words call it. It skips the director's gap and budget, as
  a mine does. With no line read, a cue that has `t` plays as the clock passes `t`, so the battle keeps its sounds
  with the Narration slider at zero.
- **Scripted sounds are the base layer.** In a battle whose cues name takes, the chance events of guns, ships and
  small arms do not play. The held layers (ADR-0027), aircraft and mines still follow the map.
- **A sound with no take is on the search list.** The cue names what is heard and plays nothing. A near miss is never
  a stand-in: the audit prints the list.
- **Every cue is sourced like a fact.** The weapon, the nation, and whether men were on foot or mounted come from the
  battle's `sources`. At the North Bridge, Laurie's three companies were light infantry on foot, so "broke back
  toward the town" asks for running men, not horses.

## What this overturns in the overhead mix

For a scripted cue only. The chance layers keep every rule.

- "Single rifle shots recorded close are out." A cue may play one: the shot on Lexington Green is the story.
- "At most 3 sounds play at once", and each layer's gap of 4 s to 7 s. Two volleys nine seconds apart at the North
  Bridge are what happened.
- The whole battle ducks about 12 dB under the narrator. The scripted layer does not.
- "Only when the action matches": a layer sounds while the map shows its action, at chance moments. A cue sounds at
  the narrator's word, and the clock brings the map's action to the same moment.
- The "Out" list (horses but for a charge, feet, marching, vehicles and engines, voices, drums, fifes, bugles). A cue
  may name one of these. It plays nothing until Dave auditions a take, so this ADR brings none of them back in.

The listener stays above the field, and the accuracy rules stay: real recordings, by nation and weapon family, with
labelled stand-ins.

## Consequences

- On Lexington and Concord, 36 cues have a time. On the real page each action now starts within 0.1 seconds of its
  words. Eighteen cues play a take, and three sounds are on the search list: three cheers, fifes and drums, and about a
  hundred men running on a road.
- The battle plays 25 seconds shorter (772 s from 797 s), since the clock mostly runs ahead to keep up.
- The clock's rate now changes inside a line. On the pilot it runs at up to 5.6 times the chapter's speed for a few
  seconds and waits at other times. Follow's look-ahead keeps the chapter's speed, so the opening shot still lands on
  the first Follow frame (ADR-0009). The camera may lag a fast stretch for that reason. Dave judges it by eye.
- The audit found three faults in the battle's data, each fixed in `make.py`: Laurie's men went back to the bridge
  before they broke for the town; at Meriam's Corner the militia fired a minute before the regulars' volley, where
  the record has the volley first; and Percy's guns did not fire at Prospect Hill.
- One fault is left. "The turn for Charlestown" opens at 17:45 with "the column crossed into Cambridge", which the
  map shows at 17:20, in the chapter before. No cue can fix it: the fix is an earlier chapter `t` or a new script.
- A new take of a line needs its cue moments again. `tools/narrate.py` runs `npm run cues:narration` after it writes
  a manifest. That step needs `whisper-cli` and a model on the machine (`WHISPER_MODEL`), which the page and the
  check do not.
- The volleys in the flintlock library include Civil War rifle-muskets as stand-ins. Every take a cue names is a
  placeholder until Dave auditions it, and the `script` fader is not yet set by ear.
- The other 46 battles have no cues. Their clock and sound are unchanged.
