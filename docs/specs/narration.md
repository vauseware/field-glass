# Narration: a period voice per war reads each chapter

**Status:** draft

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
  job turns on: five narrators that do not exist yet, each described in words. Every later request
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

Recorded narration exists only for the World Wars' era. For the three earlier wars there is nothing
to copy, so "correct" means a voice that fits the time and never sounds modern. The script stays as
written: modern, plain English. Only the voice carries the period.

All five narrators are American and male, speaking for the American record these battles are
researched from. Each is a designed voice. None is a clone of a real announcer or historian, which
ElevenLabs' terms and the person's own rights both rule out.

| War | Narrator | First Voice Design prompt |
|---|---|---|
| Revolution | An educated colonial of the 1770s, when American and English speech had not fully parted. | "American man in his fifties, educated, measured and formal, a trace of English vowels, warm low voice, unhurried, as if reading a letter aloud. Studio quality." |
| War of 1812 | A younger man of the early republic, plainer and brisker than the Revolution's narrator. | "American man in his late thirties, clear plain tenor-baritone, brisk and matter of fact, slight old New England colour, steady pace. Studio quality." |
| Civil War | An older veteran telling it years later. The documentary convention for this war. | "American man in his sixties, weathered gravelly baritone, soft border-state drawl, grave and slow, speaking from memory. Studio quality." |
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

## Steps, and where Dave decides

1. **Audition.** On the free plan or the first paid month, the tool designs three candidates per
   war from the prompts above. Each reads the same chapter from one battle of that war. An audition
   page plays them side by side. Dave picks one per war or rewrites the prompt. Cost: under 10,000
   characters.
2. **One battle.** Generate Fort Fisher with the Civil War voice and build playback against it. It
   has the closest chapters, so it tests the hardest case first.
3. **One battle per war.** Generate one more battle for each other war. Dave listens for names and
   numbers read wrong and fixes them (see Reading the text).
4. **Everything.** Generate the rest and turn on the build check.

## Reading the text

A speech model reads "I Corps", "D. H. Hill", "7.7 cm", "2/5th" and "14:00" as it sees them, and
some will be wrong. Two fixes, both in the battle's `make.py`:

- An optional `narration` field on an event. When present it is spoken in place of `text`. Use it
  to spell a hard name the way it sounds, or to give a shorter script for a chapter that is too
  brief for its text (the issue's option 5).
- A shared list of spoken forms in the tool, for terms that recur: Roman-numeral corps, unit
  ordinals, calibres, 24-hour times.

The agent cannot hear. To find misreadings without Dave listening to four hours, the tool
transcribes each new file with a local speech-to-text model and lists the chapters where the
transcript and the script differ by more than a few words. Dave listens to those.

## The tool

`tools/narrate.py`, beside `tools/fetch_terrain.py`.

- Reads `battles/<id>/battle.json`. For each event with text, takes `narration` or `text`, applies
  the spoken forms, and asks the service for speech in that war's voice.
- Asks for the highest quality the plan gives, levels to -16 LUFS, applies the war's ageing filter
  if one is set, and writes mono AAC at 48 kbit/s.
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

Size: 3.9 hours at 48 kbit/s is about 85 MB in the repo, 3.4 MB for an average battle. The page
fetches one chapter at a time, about 160 KB. Each rewrite of a chapter adds a new file to git
history.

## Chapters close together

The issue counted 52 of 457 chapters that end before their text can be read. Its recommendation
stands:

- **Hold the clock.** While playing with Follow on, if the next chapter arrives before the current
  narration ends, the battle clock stops until it ends, then goes on. The map holds its frame.
- The tool's report lists every chapter that will hold, with by how long. The author shortens the
  worst with a `narration` script.
- With Follow off, or narration off, the clock never holds.

## Playback in the page

- **Standing alone.** Battle sound is shelved (draft PR #145), so narration creates the
  `AudioContext` itself on the first Play. If battle sound returns, both share that context, and
  the ducking in `docs/specs/battle-sound.md` applies as written there.
- **The control.** One speaker button in the bar, with the `m` key and the slide-out volume slider
  the sound spec describes, stored in `localStorage` key `fieldglass.sound`. For now it governs
  narration alone. If battle sound returns it governs both. Narration is on by default once the
  viewer presses Play.
- **When a line starts.** When play enters a chapter, its narration starts with its title. After
  the opening shot (ADR-0009), the first chapter's narration starts as the shot ends.
- **Pause and resume.** Pause stops the voice where it is. Resume continues from there.
- **Moving the clock.** Scrubbing or an arrow key stops the voice, and the chapter landed in reads
  nothing, the same `quiet` rule the title follows. Clicking a chapter label starts that chapter's
  narration from its beginning.
- **No file.** A chapter with no audio plays silent and the clock does not hold.
- **Never** in `,warp` screenshot runs. Desktop only (ADR-0012).

## Verification

- `npm run check` fails when a chapter's current spoken text has no file of that hash, when a
  manifest names a missing file, or when a file's length differs from the manifest.
- A journey, `journeys/narration.cjs`, with a hook available only under `navigator.webdriver`:
  narration starts when play enters a chapter; the clock holds at Fort Fisher's 2-second chapter
  until the line ends, then moves; no hold with Follow off; silent after a scrub; a label click
  starts that chapter's line; pause and resume keep the position; nothing after `m`; nothing
  during the opening shot.
- Dave listens to Fort Fisher from start to end before step 3.

## Dave decides

1. The service: ElevenLabs Creator for one month, as recommended, or Fish Audio.
2. The five narrators above, or different ones. In particular: all American and male, and whether
   the Revolution and 1812 need two voices or can share one.
3. Audio files in the repo, as specced, or in an R2 bucket to keep git small.
4. Whether the chapter title is spoken before the text. The spec says no: the title shows on
   screen.

## On ship

An ADR records the service, the voices, hold-the-clock and the control. The file layout and the
`narration` field go in the README. This spec is deleted in the same commit.
