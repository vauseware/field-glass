# AGENTS.md

Guidance for coding agents (Claude Code, Cursor, Codex and others) working in this repository. Dave Vause owns the
project; "Dave" below means him.

Field Glass is a static browser app that replays historical battles from the written record on real terrain.
It replays and never simulates: nothing may change the recorded outcome (ADR-0001). It is vanilla JS and Canvas 2D,
with no framework, bundler or build step for the page. It targets a laptop with integrated graphics. Phones are out
of scope (ADR-0012), so write no phone tests and take no phone screenshots.

The README is the contract for every user-facing behaviour. `docs/developing.md` is the contract for the links and
their flags, the `battle.json` format, adding a battle and deploying. Read the one you need before you change any of
them, and update it in the same PR. The ADRs in `docs/adr/` record why things work as they do.

## Commands

```
npm run check                                  # validates every battle, self-checks sim.js, rewrites runtimes in battles/index.json
python3 battles/<id>/make.py                   # regenerates battles/<id>/battle.json (run from the repo root)
python3 tools/fetch_terrain.py LAT LON HALF_METRES COLS battles/<id>/terrain.json [--copernicus]
npm run audit:narration -- [--fit|--budget|--join|--lint] [ids]
npm run audit:sound -- [ids] [--target n]      # silent and thin sound pools per war, and actions no layer plays yet
npm run cues:narration -- [ids]                # the second each cue is spoken at, into the audio manifest (needs whisper-cli)
npm run audit:sync -- [--free] [ids]           # the cue sheet: each cue's words against its action, and its scripted sound
npm run audit:replay -- [--flags] [ids|war]   # the replay sheet: what the map shows against the words, and how fast units move
python3 -m http.server 8000                    # then /tools/sound-review/: hear, scan and trim every sound (its README)
npm run studio                                 # the sound studio at localhost:8017: finish every scripted and background sound (its README)
bash tools/bench.sh 'guilford@14:02,play,warp' # ms per frame in headless Chrome
```

`npm run check` is the test suite. It takes under a second and has no per-battle filter, so run all of it. Its
assertions live in `tools/check.mjs`; add new sim.js tests there. Commit `battles/index.json` when the check
changes it. There is no CI, so the check must pass locally before a PR.

`npm run deploy` builds `dist/` (`tools/build.sh`) and uploads the Worker `fieldglass` to fieldglass.vause.io.
Deploy only when Dave asks. `tools/narrate.py` spends ElevenLabs credits, so run it only when Dave asks.

## Architecture

- `index.html` is the shell: every panel's markup, and all CSS. The sheets' chrome is under `body.theme-situation`,
  and each sheet's own colours and type are under `body[data-study="<design>"]`.
- `sim.js` holds the timeline logic with no DOM: time parsing, unit interpolation, unit footprints (`shape`, `dots`),
  Follow framing (`actionBox`, `chapterBox`), the replay's pace (`activity`, `advance`, `chapterClock`), caption
  paging, the plans of airborne drops and amphibious landings, and `validate`. `app.js` and every tool in `tools/`
  import it. Put testable logic here, not in `app.js`.
- `app.js` runs the render loop, the camera, the clock, the opening, narration playback, the panels and the
  keyboard shortcuts (`SHORTCUTS`). It calls the sheet's hooks and never asks which sheet it has.
- `themes.js` picks the sheet that draws a battle: its war's (`warOf`, `themeFor`), or one of the war's two paired
  studies for a `?study=a` or `?study=b` link (ADR-0046). The header comment of `themes.js` is the hook contract
  (`prepare`, `build`, `fit`, `zoom`, `plot`, `key`, `clock`, `rate` and the rest). The sheets are the only design
  (ADR-0052). The page uses no library.
- `themes/sheets.js` holds the ten designs, the five chosen sheets (`chosen`, ADR-0047), the unit signs, the Legend's
  rows, the sidebar's panels and the clock. `themes/situation.js` plots each frame: the units, their tracks and names,
  the narrator's ring and the labels. `themes/study-ground.js` bakes the ground layer and draws the dated features,
  the compass and the scale. `themes/paint.js` holds the canvas helpers.
- `splash.js` draws the start screen and exports `WARS`. The check fails a battle whose `war` has no `WARS` entry.
- `battles/<id>/make.py` generates `battle.json`. Edit `make.py` and rerun it; never hand-edit `battle.json`.
  `terrain.json` is the fetched DEM. `audio/` holds the narration `.m4a` files and `manifest.json`. `audio-src/` holds
  ElevenLabs' original MP3s; git ignores it and it must never be deleted.
- `narration.json` sets the narration voices per war, the encoding targets and the audit limits.
  `tools/narration-check.mjs` runs inside `npm run check`; `docs/specs/narration.md` is the active spec.

A new battle is data only. Do not add an engine feature for one battle; a new engine feature gets an ADR (ship
units: ADR-0024, airborne drops: ADR-0011). Every fact in a battle needs an entry in its `sources`. Third-party data,
sound or images go in `THIRD_PARTY.md` with their licence in the same PR.

## Skills

The repo's procedures are skill files in `.claude/skills/<name>/SKILL.md`. Claude Code loads them from there. Codex
loads them through the links in `.agents/skills/`. If your agent does not load skills, read the file and follow it.

The skills stand on their own. They use no skill, plugin or agent from outside this repo, so an agent with no plugin
installed can follow each one to its end. `npm run check` fails a skill that names an outside skill, or one that
Claude Code and Codex cannot both load (`tools/skills-check.mjs`). A new skill has `name` and `description` in its
frontmatter, each a plain string on one line, and its link for Codex:
`ln -s ../../.claude/skills/<name> .agents/skills/<name>`.

The ones you will need most:

| Skill | Use it for |
|---|---|
| `verify-field-glass` | driving the real page in headless Chrome and capturing proof |
| `battle-pipeline` | researching, building, reviewing and fixing a battle from its issue |
| `verify-battle-loop` | dry-running `.claude/workflows/battle-loop.js` with fake agents after a change to it |
| `battle-start` | picking the next battle from the queue |
| `narration-audit` | checking narration scripts and audio before and after they are made |
| `replay-audit` | auditing a battle, a war or every battle for pace, drift between the map and the narrator, and scripted sounds |

## Verifying in the browser

Use `.claude/skills/verify-field-glass/fg.sh`. Do not use `npm run serve`, which takes the fixed port 8000, and do
not open `file://` URLs. `fg.sh up <dir>` serves the working tree on a free port, `fg.sh drive <dir> <journey>` runs
a puppeteer journey from `journeys/`, `fg.sh shot <dir> '#cowpens@07:30,play,warp' <name>` takes a still, and
`fg.sh down <dir>` stops the server. Use a new run folder outside the repo for each run. Look at the screenshots: a
PASS on a blank canvas proves nothing. Screenshot links take the flags in `docs/developing.md` (`@time`, `,play`, `,warp`,
`,select=<unit>`, `,legend`, `,outcome`, `,opening`, `?study=a|b`). The flags go in the order it gives.

## Battle work

Each battle is one GitHub issue, queued in the pinned issue #53 "Battle queue". The `battle-pipeline` skill sets the
labels, the research note, the build steps and the review. Research notes go under `docs/plans/research/`, which git
ignores.

## Writing

Research notes, verdicts, reviews, PR bodies, the README, the ADRs and code comments share one plain style:

- Short sentences, one idea each, in the active voice. Put the conclusion first.
- Use the same word for the same thing each time, and the README's names for the parts of the page.
- Give each claim its evidence: a source tag in a research note, the caption or line in a review, the command and
  its result in a PR.
- Say what you did not do and what you could not check.
- Reread before you post. Cut what carries no fact: openers, praise, a summary of what you just said, and a hedge on
  a claim you have evidence for.

## Conventions

- Never commit to `main`. Branch `<type>/<short-desc>` from `main` and open a PR. Do not merge or deploy unless
  Dave asks. Use Conventional Commits (`feat(sheets): ...`).
- Never tag main. A workflow tags every merge, and the tag's message is the public release note (ADR-0064).
- Before the PR, `npm run check` passes, and a change the viewer can see is proven on the real page with
  `verify-field-glass`. The PR body says why, what changed, how it was verified and what is not done. It says
  `Closes #<issue>` when it finishes one. When the title would not read well as a public release note, add a
  line `Release note: <one sentence for viewers>`.
- After the PR is open, answer each review comment on the same branch, with a fix or a reason. Dave merges it.
- A UI change gets desktop screenshots in its PR.
- Specs in `docs/specs/` carry `**Status:**`. On ship, move what is still true into the README or an ADR and delete
  the spec in the same commit. Plans and handoffs stay in `docs/plans/`, which git ignores. ADRs are never edited
  after acceptance; write a new one instead.
- README screenshots live in `docs/screenshots/`; replace them when the UI they show changes.
- The README, the ADRs and the code comments are written in short, plain sentences. Match that style ("Writing").
