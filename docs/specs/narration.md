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

The panel keeps `text` as it is: modern, plain, exact. Each event gains a `narration` field, the
same chapter rewritten to be spoken in the prose of its war. The narrator reads `narration`.

| Era | Written like | Marks of the style |
|---|---|---|
| Revolution and 1812 | An officer's letter or dispatch of the time. | Past tense. Long balanced sentences joined by semicolons. "Upon", "whilst", "the space of half an hour", "came on". Formal and courteous. |
| Civil War | An official report, or a veteran's memoir. | Past tense. "The command moved forward at daylight." "Posted", "commenced", "the fire lifted". Grave and plain. |
| World War I | A staff communiqué or a 1918 correspondent's dispatch. | Past tense. Restrained and exact. "The infantry had exhausted its rockets." |
| World War II | Newsreel and radio copy. | Present tense. Short clipped sentences, the place or hour first. "Nine o'clock on Omaha." |

Rules for every script:

- **Same facts.** Every name, number, time, place and unit in `text` is in `narration`, and nothing
  is added: no rank, adjective of praise, quotation or detail the research note lacks.
- **Third person.** The narrator was not there. No "I" or "we", in any war.
- **No side taken in words.** "The British", "the Germans", as `text` has them. No "the enemy", no
  period slang or slurs for either side, no cheering.
- **Modern spelling, period grammar.** A listener today follows it on one hearing.
- **Written for the ear.** Numbers, times and units are spelled as spoken: "half past three",
  "the Sixteenth", "the eighty-eight". This also fixes most of what a speech model misreads.
- **About the length of `text`,** within a fifth, so the pacing the battle was built for holds. A
  chapter too brief for its text gets a shorter script.

One chapter in each style, from the current text:

> **Bunker Hill, the second assault.** General Howe formed his line anew and came on a second
> time; not now by the beach, but against Knowlton's fence, whilst Pigot marched directly upon the
> redoubt. For the space of half an hour the lines delivered their volleys against the works, and
> lost men by it; the Americans returning their fire from behind rails and earth. The gentlemen of
> Howe's staff were shot down about him. Upon Bunker Hill, meanwhile, Putnam laboured to bring
> down the regiments that had halted there.

> **Fort Fisher, the signal.** At three o'clock precisely, by Towle's account, Terry signaled the
> Navy to shift its fire from the land face. The whistle of the Malvern sounded at twenty-five
> minutes past three, and Terry's own dispatch fixes the lodgment at half past. The accounts thus
> give three o'clock, twenty-five past, and half past for the commencement. As the fire lifted,
> Lamb posted two hundred and fifty men at the western salient, five hundred along the Northeast
> Bastion, and Hagood's three hundred and fifty in a commissary bombproof.

> **Cantigny, the morning attacks.** The infantry had exhausted its rockets before dawn, and an
> attack was expected. Two small counter-attacks, the first at six o'clock and the second at
> seven, were broken up by artillery and rifle fire. The hospitals report six hundred men wounded
> in the whole division up to six o'clock. The German guns maintained their fire throughout the
> day.

> **Omaha Beach, F-1 falls.** Nine o'clock on Omaha. L Company of the Sixteenth, down to a hundred
> and twenty-five men, subdues strongpoint sixty at F-1 and takes thirty-one prisoners. The Third
> Battalion subdues the draw north-east of Colleville. Strongpoint sixty-one on Fox Green, its
> eighty-eight knocked out by a swimming tank about ten past seven, is reported lost at five past
> nine. By half past nine the Sixteenth's First Battalion is at the crest.

How the 527 scripts get written:

1. Dave edits the four samples above until each sounds right. They become the style guide, kept in
   `narration.json` beside the voice prompts.
2. An agent writes `narration` for one battle per era in its `make.py`, from `text`, the style
   guide and the battle's research note. Dave reads those four battles.
3. The agent writes the rest, one battle per PR.
4. `npm run check` compares each `narration` to its `text`: every number, clock time and
   capitalised name in one must appear in the other, in digits or in words. It lists every
   mismatch. This catches a dropped or invented fact. It cannot judge style.

New battles get `narration` in the Build step of the battle pipeline.

Spelled-out numbers make the scripts longer in characters than `text`. Allow 230,000 to 250,000
characters for a full pass, still inside the Creator plan's 275,000.

## Steps, and where Dave decides

1. **Samples.** Dave edits the four sample scripts.
2. **Audition.** The tool designs three candidates per voice from the prompts above. Each reads
   its era's sample script. An audition page plays them side by side. Dave picks one per voice or
   rewrites the prompt. Cost: under 10,000 characters, which the free plan covers.
3. **One battle.** Write Fort Fisher's scripts, generate it with the Civil War voice, and build
   playback against it. It has the closest chapters, so it tests the hardest case first.
4. **One battle per era.** Scripts and audio for one battle of each other era. Dave listens.
5. **Everything.** Scripts and audio for the rest, and the build check turned on.

The paid month starts at step 3, so the 275,000 characters are not spent on auditions.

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
  seconds. The page needs the length to hold the clock.
- Sends the previous and next chapter's text with each request where the service takes them, so
  tone carries across chapters.
- Reads the key from the environment. `narration.json` at the repo root holds each war's voice id,
  model, settings, prompt and filter. Voice ids are not secrets.
- Prints a report: characters sent, cost, and every chapter whose narration is longer than the
  chapter lasts on screen.

Size: 3.9 hours at 96 kbit/s is about 170 MB in the repo, 7 MB for an average battle. The page
fetches one chapter at a time, about 320 KB. Each rewrite of a chapter adds a new file to git
history.

## Chapters close together

Measured on 2026-11-14 by walking every chapter with `advance()` and `eventAt()` from `sim.js`,
Follow and Time-lapse on, against the current `text` at 150 words a minute: 122 of 527 chapters end
before their narration. The issue's 52 left out time-lapse. The worst battles are Saratoga (13 of
27), Somme (13 of 29), New Orleans and Belleau Wood (10 each), Sidi Bou Zid (8 of 18), and Fort
Fisher and Omaha Beach (7 each). At 170 words a minute, 97 overrun. Real audio lengths will move
these counts.

Slowing the chapter's `speed` (the issue's option 2) could fix 114 of the 122:

- 76 need one step down the speed list, 21 need two, and 17 need three or more and would crawl.
- Fixing all 114 adds about 53 minutes of playing time across the 25 battles, and viewers with the
  sound off get the slower pace too.
- 8 cannot be fixed by speed. Time-lapse sets their pace, or they sit at the battle's last instant.
  Five are closing chapters, such as Fort Fisher's, which needs 38 seconds and has 0.1.

So speed alone is not enough, and holding the clock is needed in any case. The issue's
recommendation stands:

- **Hold the clock.** While playing with Follow on, if the next chapter arrives before the current
  narration ends, the battle clock stops until it ends, then goes on. The map holds its frame.
- The tool's report lists every chapter that will hold, with by how long. The author shortens the
  worst by tightening its `narration`.
- With Follow off, or narration off, the clock never holds.

Open, for Dave: whether to also slow the 76 chapters that need only one step, so play stalls less
often. Decide after hearing Fort Fisher with holds alone.

## Playback in the page

- **Standing alone.** Battle sound is shelved (draft PR #145), so narration plays through one
  `<audio>` element, with no `AudioContext`. If battle sound returns, narration moves into its
  Web Audio graph for the ducking in `docs/specs/battle-sound.md`.
- **The control.** The Narration slider already in Settings (`fieldglass.volume`, field
  `narration`, 80 by default). At zero nothing is read and the clock never holds. There is no
  speaker button or `m` key yet; they come with battle sound if it returns.
- **When a line starts.** When play enters a chapter, its narration starts with its title. After
  the opening shot (ADR-0009), the first chapter's narration starts as the shot ends.
- **Pause and resume.** Pause stops the voice where it is. Resume continues from there.
- **Moving the clock.** Scrubbing or an arrow key stops the voice, and the chapter landed in reads
  nothing, the same `quiet` rule the title follows. Clicking a chapter label starts that chapter's
  narration from its beginning.
- **No file.** A chapter with no audio plays silent and the clock does not hold.
- **Never** in `,warp` screenshot runs. Desktop only (ADR-0012).

## Verification

- `npm run check` fails when a chapter's current spoken text has no file of that hash, or when a
  manifest names a missing file or lists a different number of chapters.
- A journey, `journeys/narration.cjs`, with a hook available only under `navigator.webdriver`:
  on Fort Fisher the first chapter is read as the opening shot ends; the clock holds at that
  chapter's end until its 37-second line ends, and the caption turns with the voice; pause and
  resume keep the position; no hold with Follow off; a label click starts that chapter's line, and
  the next chapter is read when play reaches it; silent after a scrub and with the slider at zero;
  the last chapter holds play at the battle's end until its line ends; nothing under `,warp`; the
  first line of Bunker Hill, Cantigny and Omaha Beach; an unnarrated battle silent.
- `npm run audit:narration` measures the audio and the seams between lines against
  `narration.json` `audit` (the `narration-audit` skill). Run it after each `narrate.py` batch.
- Dave listens to Fort Fisher from start to end before step 3.

## Decided

Dave answered on 2026-11-14:

1. ElevenLabs.
2. The Revolution and the War of 1812 share one voice for now. The Civil War narrator leans
   Southern, Virginia and North Carolina. The other voice prompts stand as first drafts.
3. Audio files live in the repo.
4. The chapter title is not spoken.
5. The scripts are rewritten in the prose of each war (Period scripts).
6. The four sample scripts are approved as the style guide.

## On ship

An ADR records the service, the voices, hold-the-clock and the control. The file layout and the
`narration` field go in the README. This spec is deleted in the same commit.
