---
name: war-skin
description: Design and build a Field Glass skin for a war (three rendered options side by side, Dave picks one, then the full skin, start-screen entry and ADR). Use when a war needs its own look, or a skin needs redesigning.
---

# War skin

## How to run it

The work has four phases, in this order: three options, Dave's choice, the build, then verify and ship. One session on any agent can do all four. It stops once it has shown Dave the options, and waits for his choice.

One session may write all three options, one after another. If your agent can start subagents, it may instead give one option each to three plain subagents. The session still does steps 1 to 3, 6 and 7 of "1. Three options" itself. Each subagent does steps 4 and 5 for its one option: brief it with this file's path, "Contract", those two steps and its direction. It writes only `themes/<war>-<option>.js`, and returns its `THEMES` line and its CSS block for the session to add. It starts no agents of its own. Use no agent type, skill or plugin from outside this repo.

## Contract

A skin is one module in `themes/` plus CSS in `index.html`. Its contract is the comment at the top of `themes.js`. Read that, `docs/adr/0002-per-war-skins.md` (the rules: each war wears the dress of its own maps; static drawing is baked into the layer; ambient motion is CSS page layers, never canvas), and the newest skin ADR (`docs/adr/0008-first-world-war-skin.md`).

Dave judges a look only by seeing it rendered. Never ask him to pick from a description.

## 1. Three options

Three options, not one, because the first idea is seldom the best and Dave can only compare what he can see. Build each only far enough to judge its look, and shoot each on the same frames, so the shots compare like for like.

1. Work in a fresh git worktree off `origin/main`. Another agent may own the main checkout.
2. Before you write code, read how a skin works: the newest complete skin's module in `themes/` from top to bottom, its `body.theme-<id>` block in `index.html`, and how `THEMES` and `YEARS` in `themes.js` and `WARS` in `splash.js` choose it.
3. Pick three directions from real map traditions of the war, each a different kind of artifact (a printed sheet, a hand-marked staff map, an artist's view). Each must look unlike every other war's skin: the 1812 pen-and-wash lost for being too close to the Revolution plate, and the WWI situation map for being too close to the WWII table. Settle each direction's paper, palette, unit mark and lettering before you build it.
4. Write each as `themes/<war>-<option>.js`, register it in `THEMES`, and add a `body.theme-<war>-<option>` CSS block. Speed over polish. Copy the structure of the newest complete skin. If you spread another skin (`...revolution`), override its `legend.swatch` entries too: Revolution's woods swatch reads `sheet.stamps` and crashes any skin without them.
5. `surround` paints only the four margins outside the map rect. Filling the whole window covers the map.
6. Shoot them. `<dir>` is a new run folder outside the repo; start its server first with `bash .claude/skills/verify-field-glass/fg.sh up <dir>`. Then `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/war-skin/shoot-skins.cjs <id> <id> <id>`. It previews each on Guilford (hills and woods), Fort Fisher (flat coast, works, ships) and Yorktown at night, at the laptop size, and fails on any page error. A shot stuck on "Loading…" is a page error. Look at every PNG: marks that are faint on Guilford's slopes or vanish on Fort Fisher's flat ground need retuning before Dave sees them.
7. Compare the nine shots battle by battle, the three options side by side on each. For each option, say what it does best and where it fails: on relief, on flat ground, at night, and in how close it comes to another war's skin.

## 2. Dave picks

Show the nine shots, captioned in option order. On Claude Code, send them with SendUserFile. On Codex or any other agent, give each PNG's full path. Describe each option in a few lines, give the tradeoffs from your comparison, and recommend one.

Then stop. The choice is Dave's alone, and he may also name parts of the other two to keep. Do not build ahead of his answer.

## 3. Build the chosen one

Rename it to `themes/<war id>.js` with the id the war uses in `WARS` (`splash.js`). Before you delete the other two and their CSS, take what they did better: a woods mark, a night wash, a face for the clock. Graft each part in only where it suits the chosen artifact, and name each graft in the ADR.

If the build can go two ways (the start screen's layout with one more war, how `WARS` or `YEARS` is wired), settle that before you write the code. Take the way the newest skin took unless it cannot work here, and record the choice in the ADR.

Then finish the skin:

- A complete skin with no spread: its own `clock` and `hours` in the period's style, `fallen` marks unlike its other marks, `legend` text and swatches for everything it draws, `preview(b)` recolouring the sides, `night`, `ambient`.
- Export `ground(b, T)` and the colours the start screen needs; `build` uses `ground`.
- Add the war's years to `YEARS` in `themes.js`.
- In `WARS`, give the war a `draw` backdrop built from `ground`, and a `sample` battle until it has one of its own. Add `#splash.war-<id>` CSS for its card and timeline, and its fonts to the start screen's font link. Five wars fit the timeline's two rows; a sixth needs a layout check.
- `docs/adr/00NN-<war>-skin.md`: the three options, why the winner won and why each loser lost, what was grafted, and what is deferred.
- README: the skin paragraph, the `theme` row, the war ids; a screenshot in `docs/screenshots/<id>-<battle>.jpg`.

## 4. Verify and ship

- `npm run check`; `start-screen.cjs`; `shoot-skins.cjs <id>`; the start screen on `#<id>` at 1536x830.
- Then follow `.claude/skills/verify-field-glass/SKILL.md`, and open the PR as AGENTS.md "Conventions" says, with desktop shots (no phone, ADR-0012) via `bash ~/bin/pr-shot.sh`.
- Answer review comments on the same branch. Dave merges the PR. Do not merge, tag or deploy unless he asks.
