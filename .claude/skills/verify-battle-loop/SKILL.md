---
name: verify-battle-loop
description: Dry-run Field Glass's battle-loop workflow (.claude/workflows/battle-loop.js) with fake agents, and see each role's model, agent type, worktree and brief, at no token cost. Use before claiming a change to the workflow or to the battle-pipeline skill's role briefs works.
---

# Verify the battle loop

The workflow's real surface is the Workflow tool, and a real run spends hundreds of thousands of tokens per battle.
Run it only when Dave asks for a battle loop. This skill proves the routing without that cost.

## Drive

```
node tools/battle-loop-check.mjs --trace
```

It loads the real script body as the Workflow tool does: an async function with `args`, `agent`, `pipeline`,
`parallel`, `phase`, `log` and `budget` in scope. Fake agents answer four issues:

| Issue | Research | Build | Review | Expected |
|---|---|---|---|---|
| #1 | fits | PR | a **wrong** finding | Research, Build, Review, Fix |
| #2 | does not fit | | | Research only, and a log line for Dave |
| #3 | fits | PR | only nits | no Fix |
| #4 | fits | no PR | | no Review |

It asserts that Research, Build and Fix run on `opus` and Review on `fable`; that every agent is `general-purpose`;
that each brief names the Contract and its own section and forbids nested agents and workflows; that no prompt or
line of the script names a skill, plugin or agent from outside this repo; and that a run without issues stops at once. `npm run check` runs the same
assertions without the trace.

## Evidence

Paste the `--trace` output in the PR. It shows one line per agent call: phase, model, agent type, isolation, label,
then the first line of the brief.

## Limits

The fake runtime runs stages in order and has no cache, so it does not prove the Workflow tool accepts the options,
or that `resumeFromRunId` skips finished agents. Codex found that roles start in a different order on a resume, since cached agents return at once, and that this can break the cached prefix. The first real loop after a change proves those. Read its
`journal.jsonl` to see each agent's model and return value.
