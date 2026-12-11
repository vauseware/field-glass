# Narration: a period voice per war reads each chapter

**Status:** active

Issue #88. This spec picks the service and the voices, and sets how the audio is made, stored and
played. Numbers were measured on `main` on 2026-11-14 and prices were read from each vendor's
pricing page the same day.

## Why

A viewer has to choose between watching the map and reading the chapter panel. With narration the
story is heard and the eyes stay on the field. Each war gets one narrator whose voice suits its
time, the same way each war has its own skin (ADR-0002).

## Size of the job

| War | Battles | Chapters | Words | Characters |
|---|---|---|---|---|
| American Revolutionary War | 9 | 152 | 7,695 | 46,506 |
| War of 1812 | 3 | 59 | 4,012 | 23,242 |
| Civil War | 5 | 126 | 7,871 | 48,508 |
| World War I | 3 | 77 | 6,405 | 37,042 |
| World War II | 5 | 113 | 9,505 | 55,407 |
| **All** | **25** | **527** | **35,488** | **210,705** |

At 150 words a minute that is about 3.9 hours of speech. The issue's "1 to 2 hours" was written at
457 chapters and is low. The median chapter is 64 words, about 26 seconds. The longest is 153 words.

## The service

Text-to-speech services charge by the character. One pass over every chapter is 211,000 characters.
Plan for two to three passes in total, because chapters get rewritten and some takes will be redone.

| Service and model | Listening rank | Price per million characters | One full pass | Voice from a text description |
|---|---|---|---|---|
| ElevenLabs, Eleven v4 | 1st (Elo 1340) | $80 | $17 | Yes. Three candidates per prompt, the pick is saved as a reusable voice. |
| ElevenLabs, Eleven v4 Turbo | 2nd (1339) | $40 | $8 | Same voices. |
| Google, Gemini 3.8 Flash TTS | 6th (1284) | about $16 | about $3.50 | No saved custom voice found. Style is prompted per request on stock voices. |
| Fish Audio, Drama 3 | 7th (1275) | $50, or $10 until 2026-11-30 | $11, or $2 | Yes, but the docs do not show how a designed candidate becomes a voice for later requests. |
| Fish Audio, S2.1 Pro | not in the top 15 | $15 | $3 | Same. |

Rank and price per million characters are from the Artificial Analysis text-to-speech arena, a
blind listening test. Gemini's row was not checked against Google's own page.

**Recommendation: ElevenLabs, one month of the Creator plan.**

- It is $22, or $11 for the first month, and includes 275,000 characters of Eleven v4. That covers
  one full pass with 64,000 characters left for auditions and retakes. More is $0.08 per 1,000
  characters, so a second full pass is $17.
- Voice Design builds a voice from a written description and saves it. That is the feature this
  job turns on: four narrators that do not exist yet, each described in words. Every later request
  names the saved voice, so chapter 1 and chapter 527 have the same speaker.
- Eleven v4 leads the listening test, and its docs name long-form narration as its use.
- ElevenLabs' help centre says audio made on a paid plan keeps its commercial licence after the
  plan is cancelled. So subscribe, generate, cancel, and keep the files.

Total spend to expect: $11 to $40.

Fish Audio is the cheaper second choice at about a fifth of the price. It loses on two points: it
ranks lower, and its voice design endpoint returns sample audio without a documented way to keep
the voice. If ElevenLabs' auditions disappoint, try Fish next. The tool below keeps the service
behind one function, so a switch changes one file.

Neither service is called from the browser. The key stays on Dave's machine.

## What "period correct" can mean

Recorded narration exists only for the World Wars' era. For the earlier wars there is nothing to
copy, so "correct" means a voice that fits the time and never sounds modern. Both the voice and the
words carry the period: each chapter is spoken from a script written in the prose of its war (see
Period scripts).

All four narrators are American and male, speaking for the American record these battles are
researched from. Each is a designed voice. None is a clone of a real announcer or historian, which
ElevenLabs' terms and the person's own rights both rule out.

| War | Narrator | First Voice Design prompt |
|---|---|---|
| Revolution and War of 1812 | One voice for both, for now. An educated American of the late 1700s, when American and English speech had not fully parted. | "American man in his fifties, educated, measured and formal, a trace of English vowels, warm low voice, unhurried, as if reading a letter aloud. Studio quality." |
| Civil War | An older Southern veteran telling it years later. | "American man in his sixties from the Virginia and North Carolina Piedmont, weathered gravelly baritone, soft unhurried Southern drawl, courteous and grave, speaking from memory. Studio quality." |
| World War I | A 1910s platform speaker or early radio reader: formal, every consonant sounded. | "American man in his forties, 1910s formal elocution, crisp consonants, even deliberate pace, restrained. Studio quality." |
| World War II | A 1940s newsreel announcer. | "American man in his forties, 1940s newsreel announcer, mid-Atlantic accent, bright forward baritone, clipped confident delivery, slightly fast. Studio quality." |

These prompts are starting points. Dave judges them by ear and rewrites them.

**Record clean, age it afterwards.** Every prompt asks for studio quality. The sound of an old
recording (a narrowed band, a little saturation, room) is added later as an ffmpeg filter chain per
war, kept in the tool's config. A filter can be changed in seconds and costs nothing. A voice
generated with the crackle baked in has to be paid for again to change. The first pass ships with
no ageing. Dave adds it per war if he wants it.

This narrator is the one synthesized voice in the page. The battle sound spec's rule for the World
Wars, real recordings only, covers battlefield sound and is not changed by this.

## Period scripts

The info drawer's chapter list keeps `text` as the reference record: modern, plain, exact, with
full orders of battle, yardages, casualty returns and source or map caveats for readers who pause
to study the field. Each event's `narration` field is the spoken documentary script the narrator
reads aloud—and what the live caption strip displays as subtitles while the viewer watches the map.

| Era | Written like | Marks of the style |
|---|---|---|
| Revolution and 1812 | An officer's letter or dispatch of the time. | Past tense. Balanced sentences with semicolons, "upon", "whilst", "came on". Formal and courteous, never arch or museum-stiff. |
| Civil War | A weathered veteran remembering the fight years later. | Past tense, unhurried, grave and plain. Understated short sentences after measured setups; lived-in period diction ("posted", "carried", "struck down", "fell out by the way", "lay upon their arms"). |
| World War I | A staff communiqué or a 1918 correspondent's dispatch. | Past tense. Restrained, exact and spare. "The infantry had exhausted its rockets." |
| World War II | Newsreel and radio copy. | Present tense. Short clipped sentences, the place or hour first. "Nine o'clock on Omaha." |

Rules for every script:

- **Grounded in the battle's record.** Every name, number, time and place in `narration` must come
  from the battle's own data (`text`, `units`, `sides`, `outcome` or the battle's research note and
  sources). Nothing is invented: no new rank, quotation, motive or detail the record lacks. Unlike
  `text`, `narration` does **not** need to recite every brigade, yardage, casualty table or source
  caveat. It selects what the listener needs while watching the map move. (`brief: true` is kept
  for backward compatibility; every chapter is now checked one-way.)
- **Third person.** The narrator was not there. No "I", "we", "our" or "us" outside quoted speech,
  in any war.
- **No side taken in words.** "The British", "the Germans", as `text` has them. No "the enemy"
  outside quoted speech, no period slang or slurs, no cheering.
- **Modern spelling, period grammar.** A listener today follows it on one hearing.
- **Written for the ear.** Numbers, times, units and abbreviations are spelled as spoken: "half past
  three", "the Sixteenth", "the eighty-eight", never raw codes like `D-1`, `DAK`, `H.L.I.` or
  `CCR`. Never use metric units (`metres`, `kilometres`) in the Revolution, War of 1812 or Civil
  War.
- **No footnotes read aloud.** Never speak map, replay, park, tablet, handbook or Wikipedia caveats
  in `narration` ("off this map", "the replay draws", "by guesswork", "the park says", "every
  tablet"). Those belong in `text` or `sources`, never in the narrator's mouth.
- **Tell a story heard once—and teach why it happened.** The viewer already sees dots moving on the
  map; `narration` supplies what the map alone cannot show: terrain, dilemma, mistake, surprise,
  exhaustion and consequence.
  1. **Open on a dilemma or gamble, not a roster.** Put what is at risk inside the situation itself.
     Never announce the stakes with bolted-on meta-phrases ("The question was whether...", "The
     question: can...", "It remained to be seen whether...").
  2. **Follow one or two real anchors.** Track the commander or unit whose decisions actually drive
     the scenes—not a name dropped once in chapter 1, once in the middle and once at the end. Keep
     spoken names to two or three key actors per chapter; `text` and the map hold the full roster.
  3. **Explain the turns.** One sentence on *why* a line held or broke (a sunken lane worn into a
     trench, three lines packed too tight to wheel, a twelve-foot bridge under an eighty-foot bluff,
     a mistaken order) teaches more than six brigade names.
  4. **Leave casualty tables to the outcome card.** Speak a loss figure only when it *is* the beat
     of the scene ("more than half were down", "sixty percent of their men").
  5. **End on an answer, image or consequence.** Close cleanly on what the battle settled or left
     behind, never on a casualty table or a map-inference caveat.
- **No longer than its chapter.** `npm run audit:narration -- --budget <id>` gives each chapter's
  time on screen and the characters that fit it. Stay inside the `fits` column. Leaner spoken
  scripts fit without slowing the clock or chaining `joined` chapters.

One chapter in each style:

> **Bunker Hill, the second assault (Revolution / 1812).** General Howe formed his line anew and
> came on a second time; not now by the beach, but against Knowlton's fence, whilst Pigot marched
> directly upon the redoubt. For the space of half an hour the lines delivered their volleys against
> the works, and lost men by it; the Americans returning their fire from behind rails and earth. The
> gentlemen of Howe's staff were shot down about him. Upon Bunker Hill, meanwhile, Putnam laboured
> to bring down the regiments that had halted there.

> **Antietam, A. P. Hill comes up (Civil War — weathered veteran).** Having carried the bridge,
> Burnside's corps took nearly two hours to cross, re-form, and draw fresh ammunition. Those two
> hours saved Lee's army. Since half past seven that morning, A. P. Hill's division had been on the
> road from Harpers Ferry—seventeen miles in seven hours, with hundreds falling out by the way. At
> half past two, his leading brigades came up the Harpers Ferry Road.

> **Cantigny, the morning attacks (World War I).** The infantry had exhausted its rockets before
> dawn, and an attack was expected. Two small counter-attacks, the first at six o'clock and the
> second at seven, were broken up by artillery and rifle fire. The hospitals report six hundred men
> wounded in the whole division up to six o'clock. The German guns maintained their fire throughout
> the day.

> **Omaha Beach, F-1 falls (World War II).** Nine o'clock on Omaha. L Company of the Sixteenth, down
> to a hundred and twenty-five men, takes strongpoint sixty at the Fox One draw and thirty-one
> prisoners. The Third Battalion clears the draw north-east of Colleville. Strongpoint sixty-one on
> Fox Green, its eighty-eight knocked out by a swimming tank about ten past seven, is reported lost
> at five past nine. By half past nine the Sixteenth's First Battalion is at the crest.

How scripts are checked before any audio is generated:

1. `npm run check` runs `tools/narration-check.mjs` one-way against each battle's record (`text`,
   `units`, `sides`, `outcome`, `title`, `name`, `place`): every number and capitalised name in
   `narration` must be grounded there. Omitting rosters, yardages and footnotes from `narration` is
   allowed; inventing a name or number fails.
2. `npm run audit:narration -- --lint <id>` checks spoken-script hygiene: map/replay/source leaks,
   formulaic `"question"` / `"remained to be seen"` tags, metric units in pre-metric wars, raw TTS
   abbreviations, and first-person or side-taking outside quotes. Every new or rewritten battle must
   pass `--lint` with zero findings.
3. `npm run audit:narration -- --fit <id>` checks that every line fits its chapter's time on screen.
4. Read the battle's `narration` straight through, aloud, without looking at `text`: does it teach
   why the battle turned, sound natural in its voice, and make you want the next battle?

New battles get `narration` in the Build step of the battle pipeline.

Spelled-out numbers make the scripts longer in characters than `text`. Allow 230,000 to 250,000
characters for a full pass. That is more than one month of the plan Dave has (Steps, below).

## Steps, and where Dave decides

1. **Samples.** Dave edits the four sample scripts.
2. **Audition.** The tool designs three candidates per voice from the prompts above. Each reads
   its era's sample script. An audition page plays them side by side. Dave picks one per voice or
   rewrites the prompt. Cost: under 10,000 characters, which the free plan covers.
3. **One battle.** Write Fort Fisher's scripts, generate it with the Civil War voice, and build
   playback against it. It has the closest chapters, so it tests the hardest case first.
4. **One battle per era.** Scripts and audio for one battle of each other era. Dave listens.
5. **Everything.** Scripts and audio for the rest, and the build check turned on.

The paid month starts at step 3, so the plan's characters are not spent on auditions.

Steps 1 to 4 are done: Bunker Hill, Fort Fisher, Cantigny and Omaha Beach have audio. Step 5 runs
one battle at a time, in this order, so no character is spent on a line that will be rewritten:

1. Write the scripts to the battle's `--budget` table.
2. `npm run check`, then `npm run audit:narration -- --fit <id>`, until both pass. Fix a line that
   does not fit as The line and its chapter says.
3. Dave reads the scripts, and judges them against the three story checks (Period scripts). A
   change here costs nothing.
4. `tools/narrate.py <id>`. It runs the fit check first and sends nothing while a line fails it.
5. `npm run audit:narration -- <id>`. Regenerate only a take the audit or Dave's ear rejects.

Only the script's words are paid for. A file is named by the model, the voice and the script, so
a later change to a chapter's `t` or `speed`, to the limits, to the encoding or to the playback
rules costs no characters. A changed script costs that one line.

Characters, counted 2026-11-15: the four narrated battles took 31,971. The other 21 have 175,339
characters of `text`, so about 205,000 if their scripts run 13% to 22% longer, as the first four
did. Scripts cut to fit come in under that.

The plan, read from the API on 2026-11-15, is not the 275,000 above. It is Creator with 131,000
credits a month, 19,863 used and 111,137 left until 2026-12-14. Eleven v4 costs one credit per
character (the models endpoint). Credits past the month cost $1.82 per 10,000 (Dave, 2026-11-15).
So step 5 either spans two months, or finishes in this one for about $17 past the plan. A second
full pass would be about $37 on top. Dave chooses.

`tools/narrate.py` reads the credits left before it sends a battle (the key needs the User read
permission) and sends nothing when the battle's characters pass them, so a month never runs out
partway through a battle. `--over` sends it anyway and pays past the plan, but only when the
account allows that many credits past the plan (`max_character_limit_extension`). On 2026-11-15
it allows none: Dave has not turned overage on. `--dry-run` prints what a batch would cost past
the plan.

## Reading the text

A speech model reads "I Corps", "D. H. Hill", "7.7 cm", "2/5th" and "14:00" as it sees them, and
some will be wrong. The period scripts spell most of these out. For what is left:

- The script spells a hard name the way it sounds.
- A shared list of spoken forms in the tool covers terms that recur: Roman-numeral corps, unit
  ordinals, calibres.

The agent cannot hear. To find misreadings without Dave listening to four hours, the tool
transcribes each new file with a local speech-to-text model and lists the chapters where the
transcript and the script differ by more than a few words. Dave listens to those.

## The tool

`tools/narrate.py`, beside `tools/fetch_terrain.py`.

- Reads `battles/<id>/battle.json`. For each event with text, takes `narration` or `text`, applies
  the spoken forms, and asks the service for speech in that war's voice.
- Asks for MP3 at 44.1 kHz and 192 kbit/s and keeps that original, never deleted, in
  `battles/<id>/audio-src/` of the main checkout, which git ignores. A re-encode or a new filter
  then costs no characters, and originals made in a worktree outlive it.
- Applies the war's ageing filter if one is set, then one fixed gain to -18 LUFS, lowered if peaks
  would pass -1.5 dBTP: no compression or limiting. Writes mono AAC from Apple's encoder at
  44.1 kHz and 96 kbit/s. Settings are `encoding` in `narration.json`.
- Names each file by a hash of the model, the voice, the voice settings, the filter and the spoken
  text: `battles/<id>/audio/<hash>.m4a`. A changed chapter gets a new file and an unchanged one is
  skipped, so a rerun costs only what changed. Files no chapter points to are deleted.
- Writes `battles/<id>/audio/manifest.json`: for each event index, the file and its length in
  seconds. The page needs the length to hold the clock. Then `npm run marks:narration -- <id>`
  (`tools/narration-marks.mjs`) adds `marks`, the second each sentence of the script starts, so
  the caption strip turns its pages with the voice. It finds the pauses with ffmpeg's
  `silencedetect` and pairs the script's sentence breaks, commas, semicolons, colons and dashes
  with them in order, so a sentence starts after the pause at its full stop and not one at a
  clause mark. A sentence break no pause takes falls back to its share of the characters, and the
  tool names the line. It reads only the encoded files: no network and no credits, so it can run
  on its own over existing audio.
- Sends the previous and next chapter's text with each request where the service takes them, so
  tone carries across chapters.
- Reads the key from the environment. `narration.json` at the repo root holds each war's voice id,
  model, settings, prompt and filter. Voice ids are not secrets.
- Prints a report: characters sent and cost.
- Runs `npm run audit:narration -- --fit <id>` before it sends a battle's lines, and sends nothing
  while a line does not fit its chapter. `--force` overrides. `--dry-run` shows the same findings
  and sends nothing.

Size: 3.9 hours at 96 kbit/s is about 170 MB in the repo, 7 MB for an average battle. The page
fetches one chapter at a time, about 320 KB. Each rewrite of a chapter adds a new file to git
history.

## The line and its chapter

What smooth means: the voice is never cut in a word, two lines never overlap, and the map never
stops in mid-battle to wait for the voice.

Measured 2026-11-15 with `npm run audit:narration`, on the 74 lines of the four narrated battles
and on the current text of the other 21:

- 22 of the 74 lines outlast their chapter: 4 opening chapters, 4 closing, 14 in mid-battle. The
  page stops the clock for each. The stops come to 390 seconds in 4,324 seconds of play. The
  longest in mid-battle is 32 seconds, at Omaha Beach's "H-Hour".
- A script predicts its line. Each voice speaks 14.8 to 17.1 characters a second, and no line of
  the 74 is more than 11% from its voice's median. So a script can be fitted to its chapter before
  it is paid for.
- Against the limit below, 62 of 527 chapters do not fit: 15 in the narrated battles and 47 in
  the rest. 11 of the 62 are a battle's first chapter. Saratoga has 9, Fort Fisher 6.
- A faster speed makes it worse. At twice each chapter's pace, 37 of the 70 narrated chapters
  before the closing one end before their line and its beat, by a median 13 seconds.

### The terms

- **Time on screen.** The real seconds a chapter lasts as the page plays it: its own `speed`,
  Follow and Time-lapse on.
- **Beat.** One second of quiet after a line before the next may start (`audit.beat`).
- **Story pace.** Follow is on and the speed is at or under the chapter's own. Any other state is
  the **viewer's pace**: Follow off, or a speed above the chapter's own.

### Before the audio: every line fits

A line and its beat fit the chapter's time on screen. `npm run audit:narration -- --fit` checks
it, from the file when the line has one and from the script when it does not. A predicted line is
taken 10% long (`audit.predictMargin`), the widest error measured. The pace comes from the voice's
current files. A voice with fewer than five, as when every narrated battle of its war has a new
script, uses the pace last measured for it, pinned in `narration.json` (`voices.<id>.pace`, printed
by `--pace`).

- **Write to `fits`.** The `--budget` table gives two columns. `fits` is the script that ends
  inside the chapter. `at 75%` is the limit: the clock would run at three quarters of the
  chapter's pace to let the line end (`audit.minPace`). The room between the two is for a line
  that comes out longer than predicted. It is not room to write into.
- **The opening may wait.** With Follow on, the clock waits at the first chapter's start for as
  long as that chapter's line, and the lines of the chapters joined to it, run past their time on
  screen, plus the beat. The lines play one after another while the map stands on its opening
  frame; then the clock starts and the run ends as its last line does. So the map never stops once
  it moves. An opening cannot get time from the clock: a battle starts quiet, and Time-lapse races
  through quiet stretches whatever the chapter's `speed`. The audit prints the wait as a note.
  A battle may start before its first chapter. That chapter's line is still read as the opening
  shot ends, and the time before the chapter counts as its time on screen (`chapterSeconds`). The
  caption and title show the first chapter from the start too, so the opening shot lands on the
  frame Follow keeps once the strip is up.
- **The closing chapter may run over.** The battle is over and the clock stands at its end. The
  audit prints it as a note.

A line that does not fit is fixed case by case, cheapest first:

1. **Give the chapter time.** Lower its `speed` or move its `t`. This costs no characters, before
   or after the audio exists. It suits a chapter where the fight is thick and a slower map is no
   loss.
2. **Join the next chapter to it.** Mark the next chapter `"joined": true` (in the battle's
   `make.py`). Its line then waits for this line to end and starts at once after it, so this
   line runs on into the next chapter, as an L-cut does in film. The map, the clock and the camera
   move on to the next chapter on time; its title and caption wait with its line, so the words on
   screen are always the words being read. The run of joined chapters fits as one: the clock
   holds only at the run's end. Both chapters keep their own files, so a join costs no characters,
   before or after the audio exists.
   `npm run audit:narration -- --join <id>` tries each line that does not fit joined to the
   chapter before and to the chapter after. For each it prints the characters the join saves
   against cutting them apart, and how many seconds the line before reads into the joined chapter,
   which is how long its title waits. A line only ever runs late, never early, so a join helps
   when the next chapter has time to spare.
3. **Cut the script** and mark the chapter `brief`. The audit names the length to cut to. On a
   narrated battle this costs that line again.

The four narrated battles had 15 such lines. On 2026-11-15 eight joins fixed eight of them at
no cost, each chapter's line reading 3 to 19 seconds into the next: Bunker Hill's "The
breastwork" and "The first assault", Fort Fisher's "The landing", "Hagood's men" and "The river
gate", Cantigny's "The first counter-attack" and "The morning attacks", and Omaha Beach's
"Pointe du Hoc". Dave approved all eight (Decided, 9). Of the seven left, three got time from a
slower `speed`, at no cost: Omaha's "H-Hour" from 30x to 10x, Fort Fisher's "The naval column"
from 30x to 20x and Bunker Hill's "Boston parades" from 30x to 5x. The four openings wait: Fort
Fisher 75 seconds, with "Christmas 1864" joined to its first chapter, Omaha Beach 47 and Cantigny
36. Every line of the four battles now fits. Dave judges the three slower chapters and the
three waits.

### In play, at story pace: the clock eases

While a line plays, the clock runs no faster than lets the chapter end with the line and its beat.
It slows across the chapter. It does not run on and then stop. Because every line fits to 75%,
the map never runs under three quarters of the chapter's pace. That a viewer does not notice
three quarters is a guess: Dave judges it on the four narrated battles, and the limit is his.

At a chapter's end the clock still holds for whatever is left of the line. After the fit check
that is the closing chapter only.

### While the line is read, at story pace: the clock follows the voice

A line tells its chapter at its own pace, not the map's. Measured on Lexington and Concord on 2026-12-10, the action
of a phrase came up to 22.5 seconds after the words and up to 20.5 seconds before them. So a chapter may carry `cues`
(ADR-0038). Each cue ties words of the line to the battle time of the action they name. While the line is read, the
clock runs so that it reaches each such time as the words are spoken, and waits for the words when it is there first.
`npm run cues:narration` finds the second each cue is spoken at and writes it into the audio manifest, and
`npm run audit:sync` prints the cue sheet. `npm run check` fails a cue whose action is more than `audit.maxSync`
seconds from its words, or that needs the clock at more than `audit.maxFollow` times the chapter's speed. A cue may
also name a sound and the library take that plays for it (docs/specs/battle-sound.md).

Dave accepted the pilot on Lexington and Concord. The other battles get their cues one war at a time; every battle of the American Revolution, the War of 1812, the Civil War and the First World War has them.

### After the line, at story pace: the clock hurries

Most chapters last much longer than their lines. Measured on 2026-12-09 over the 955 lines of 47
battles, speech was 304 of 1,117 minutes of play, and the median gap between lines was 39 seconds
(#297). So when a line and its beat are over, the clock hurries to the next chapter. It runs just fast
enough that the next chapter, and its line, starts 20 seconds after the line ended, and never faster
than four times the chapter's pace. It eases in over one second, and the closing chapter hurries to
the battle's end. During the hurry the speed under the
clock reads `»` and the rate, as it does under Time-lapse. A chapter too long for four times keeps a
longer gap, and the audit lists it (ADR-0035).

### At the viewer's pace: a line needs room

The clock belongs to the viewer. It never eases and never holds.

- A line starts as play enters its chapter only if the chapter's time on screen, at the speed
  then set, is as long as the line and its beat. A line without room is not read, and its chapter
  plays silent.
- When the viewer picks a faster speed in mid-line and the line no longer has room, the voice
  fades out over 0.4 seconds. It is not cut, and it does not run into the next chapter.
- With Follow on, the next chapter resets the speed (as now), so the voice returns with it.
- A slower speed changes nothing: the line has more room.

Follow off does not use the chapters' own speeds, so a chapter built to play slowly passes fast
and its line has no room. That is the price of taking the clock. The panel still shows the text.

## Playback in the page

- **Standing alone.** Battle sound is shelved (draft PR #145), so narration plays through one
  `<audio>` element, with no `AudioContext`. If battle sound returns, narration moves into its
  Web Audio graph for the ducking in `docs/specs/battle-sound.md`.
- **The control.** The Narration slider already in Settings (`fieldglass.volume`, field
  `narration`, 80 by default). At zero nothing is read and the clock never holds. There is no
  speaker button or `m` key yet; they come with battle sound if it returns.
- **When a line starts.** When play enters a chapter, its narration starts with its title. After
  the opening shot (ADR-0009), the first chapter's narration starts as the shot ends, and with
  Follow on the clock waits there for the opening lines (The opening may wait). At the viewer's
  pace a line starts only with room (The line and its chapter).
- **The clock and the voice.** At story pace the clock eases for the line, and hurries once the
  line is over. At the viewer's pace it does neither, and a line that loses its room fades out.
- **A joined chapter.** Entering it while the line before still plays queues its line instead of
  cutting the line before. The caption, the title and the chapter list stay on the chapter being
  read until the queued line starts. A scrub, an arrow key or a label click clears the queue. If
  a line cannot play, the lines waiting for it are dropped, so the clock never waits on nothing.
- **The caption and the voice.** While a line plays, each caption page turns at the mark of its
  first sentence, and a page that opens after a semicolon at its share of that sentence. When the
  line ends and no joined line waits for it, the strip fades out over 1 s, at once with reduced
  motion, and comes back when the next line starts or play enters the next chapter. It keeps its
  `show` state while out, so the clear rect, the chapter title and Follow's framing do not move.
  Without audio, or with the slider at zero, the strip stays until the next chapter (#292, #293).
- **Pause and resume.** Pause stops the voice where it is. Resume continues from there.
- **Moving the clock.** Scrubbing or an arrow key stops the voice, and the chapter landed in reads
  nothing, the same `quiet` rule the title follows. Clicking a chapter label starts that chapter's
  narration from its beginning.
- **No file.** A chapter with no audio plays silent and the clock neither eases nor holds.
- **Never** in `,warp` screenshot runs. Desktop only (ADR-0012).

## Verification

- `npm run check` fails when a chapter's current spoken text has no file of that hash, or when a
  manifest names a missing file or lists a different number of chapters, or when a line's
  `marks` are missing, are not one for each sentence, do not rise, or run past the line's end.
- A journey, `journeys/narration.cjs`, with a hook available only under `navigator.webdriver`:
  on Fort Fisher the first chapter is read as the opening shot ends, and the caption turns with
  the voice; in a chapter whose line runs over, the clock runs slower from the line's start and
  reaches the chapter's end as the line and its beat end, without stopping; pause and resume keep
  the position; with Follow off the clock runs at the set speed, a line with room is read to its
  end and a line without room is not started; a faster speed picked in mid-line fades the voice
  out within half a second and the next chapter is read; a label click starts that chapter's line, and
  the next chapter is read when play reaches it; entering a joined chapter leaves the line before
  reading, the clock running and the caption on the line read, and the joined line starts when it
  ends; the opening waits on its first frame while "Fort Fisher" and the joined "Christmas 1864"
  are read, and on Omaha Beach the map then runs into the next chapter without a stop; silent
  after a scrub and with the slider at zero;
  the last chapter holds play at the battle's end until its line ends; nothing under `,warp`; the
  first line of Bunker Hill, Cantigny and Omaha Beach; an unnarrated battle silent.
- `npm run audit:narration` measures the audio and the seams between lines against
  `narration.json` `audit` (the `narration-audit` skill). Run it after each `narrate.py` batch.
  Its fit check also reads a script that has no audio yet, and `narrate.py` runs it before it
  sends anything.
- Dave listens to Fort Fisher from start to end before step 3.

## Built, and still to build

Built: the scripts and audio of four battles, playback that holds the clock at a chapter's end,
joined chapters, the opening wait, the Civil War voice's de-esser, the fixes above (every line of the four battles fits), the
audit, its fit check, budget table and join scan,
the fit and credits checks in front of `narrate.py`, and `brief` in `tools/narration-check.mjs`.

The `brief` check was tried on all 74 current scripts as if each were brief. It flagged 5 words,
each a real addition: "Germans" where the text says "the enemy" or "Boche", and "Omaha" where the
text does not name it.

To build, in this order:

1. In the page: the clock easing at story pace, for a line that fits at 75% but not at full pace
   (today the clock holds at the chapter's end for the rest), the room rule and the fade at the
   viewer's pace, and the journey for them. Dave then judges the 75% limit on the four battles.
2. Every battle opens still (Decided, 10). With Follow on, the clock waits on the opening frame
   for the whole of the opening run's lines, not only the part that runs past their chapters. On
   Fort Fisher, Cantigny and Omaha Beach this stills the 0.5 to 6.9 seconds the map moves today.
   On Bunker Hill, whose opening line fits, the whole line becomes still, and the map then plays
   "The march from Cambridge" with no voice over it. A battle with no narration yet gets its still
   opening with its scripts in step 5.
3. Step 5, battle by battle.

Item 3 does not wait for items 1 and 2. A script written to `fits` is right under any playback rule.

## Decided

Dave answered on 2026-11-14:

1. ElevenLabs.
2. The Revolution and the War of 1812 share one voice for now. The Civil War narrator leans
   Southern, Virginia and North Carolina. The other voice prompts stand as first drafts.
3. Audio files live in the repo.
4. The chapter title is not spoken.
5. The scripts are rewritten in the prose of each war (Period scripts).
6. The four sample scripts are approved as the style guide.

Dave said on 2026-11-15:

7. Narration and the battlefield are what the page is for. The voice must be smooth and must not
   get in the way of the map. Battle sound, when it returns, sits behind both, as heard from far
   off.
8. A script may be edited, case by case, where a line does not fit its chapter.
9. Joined chapters play well. All eight joins on the four narrated battles stand, titles waiting
   up to 19 seconds while the map moves on included.

Dave said on 2026-11-16:

10. The opening waits play well, Fort Fisher's 75 seconds included. A battle that opens on a still
    map while the narrator sets the scene works better than troops moving before the viewer has
    their bearings. Consider it for every battle (To build, item 2).
11. The Civil War voice's "s" is harsh enough to distract. It is fixed with a de-esser in the
    voice's `filter`, not a new voice: a 4th-order crossover at 6 kHz, the high band compressed on
    its own RMS level (threshold -42 dBFS, ratio 6, attack 1 ms, release 50 ms), then summed back.
    The kept ElevenLabs files are re-encoded through it at no cost. On Fort Fisher it takes 11 to
    13 dB off the "s" from 9 to 16 kHz, where this voice ran about 15 dB hotter than the
    Revolution voice, and 0.6 to 1.4 dB off other consonants from 3 to 7 kHz. Below 3 kHz nothing
    changes.

Dave said on 2026-12-04:

12. The de-esser in item 11 did not fix the "s". The old voice's "s" whistles in a narrow band at
    about 3.35 kHz (3.08 to 3.64 kHz at -3 dB), about 33 dB above its vowels there, and the 6 kHz
    stage took only 0.6 dB off it. The Civil War voice is now Voice Design round 2, take 3
    (voice id `uMlz4guteyEGHqo7WDtD`, same prompt). Its whistle peaks at 3.4 kHz. Its `filter`
    adds a narrow dynamic cut before the 6 kHz stage: a band-pass at 3.4 kHz, Q 4, compressed on
    its own RMS level (threshold -29 dBFS, ratio 20, attack 1 ms, release 50 ms) and mixed back
    against an inverted copy of itself. With the compressor at rest the sum is the input exactly.
    Over Fort Fisher's 20 lines in the new voice it takes 8.0 dB off 3.1 to 3.6 kHz on the "s"
    and 1.9 dB on vowels. The 6 kHz stage stays as item 11 set it. Fort Fisher is re-recorded in
    the new voice.

Dave said on 2026-12-06:

13. Decouple `narration` from reciting `text` one-for-one. `text` keeps the full reference record,
    rosters, casualty returns and source or map caveats; `narration` tells the battle as a spoken
    documentary story that teaches why each turn happened, without reading footnotes aloud or
    bolting on formulaic `"The question was whether..."` tags. The Civil War voice leans further
    into the weathered Piedmont veteran speaking from memory. `tools/narration-check.mjs` checks
    one-way grounding against the battle's record, `npm run audit:narration -- --lint <id>` catches
    ear leaks and formula tags, and Antietam is the first exemplar before rewriting the remaining
    scripts and generating audio.

Dave said on 2026-12-07:

14. The live caption strip (`#caption`) displays `ev.narration || ev.text` so captions match what
    the narrator speaks word for word and page turns stay in sync with the voice. The info drawer's
    chapter list (`#chapter-list`) keeps `ev.text` as the full reference record.

Dave said on 2026-12-09:

15. After a line, the clock hurries so the next line starts within 20 seconds, at up to four times
    the chapter's pace (#297, ADR-0035). The audit's dead air limit (`audit.maxAir`) is 22 seconds:
    those 20, each file's edge silence and the hurry's ease-in.

## On ship

An ADR records the service, the voices, the fit rule, the two paces and the control. The file layout and the
`narration` field go in the README. This spec is deleted in the same commit.
