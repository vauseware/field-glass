# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

## Claude Code only

- The skills in `.claude/skills/` load as Claude Code skills; invoke them by name instead of reading the files.
- `.claude/workflows/battle-loop.js` runs a fleet of agents over several battle issues at once. Run it only when
  Dave asks for a battle loop; one battle at a time goes through the `battle-pipeline` skill.
- To show Dave a screenshot, send the PNG with SendUserFile. For a PR, push desktop shots with
  `bash ~/bin/pr-shot.sh <pr#> <png>...`, never on the PR branch.
