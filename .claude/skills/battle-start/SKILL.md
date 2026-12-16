---
name: battle-start
description: Start one Field Glass battle from the Battle queue, on Claude Code, Codex or any other agent. Pick the next queued issue and the right starter for battle-pipeline, one issue per session. It never runs .claude/workflows/battle-loop.js. Use for "start a battle", "next battle" or picking from the Battle queue. On any agent except Claude Code, use it for "battle loop" too.
---

# Battle start

Launcher only. The contract is `.claude/skills/battle-pipeline/SKILL.md`. Verify with `.claude/skills/verify-field-glass/SKILL.md`.

One issue per session. **Never** run `.claude/workflows/battle-loop.js` from this skill. The workflow runs several issues at once. Only Claude Code can run it, and only when Dave asks for a battle loop by that name (battle-pipeline, "Several issues at once"). On Codex or any other agent, a request for a battle loop is starter E, once per session; tell Dave the workflow needs Claude Code. Every other request to start a battle is one of the starters below.

## Pick an issue

From the repo root:

```bash
# Ready for an agent (preferred)
gh issue list --label ready-for-agent --label research --limit 20

# One war only (pipeline: one battle per war per loop)
gh issue list --label research --label ww2 --limit 20
# wars: revolutionary-war | war-of-1812 | civil-war | ww1 | ww2

# Already researched, waiting to build
gh issue list --label researched --limit 20

# Order of work
gh issue view 53   # pinned Battle queue
```

Prefer `ready-for-agent` + `research`. If several match, take the next unchecked item on #53 for a war that has no open issue labelled `building`.

## Starters

Each starter is the whole prompt for one new session. Dave pastes one, or an agent asked to start a battle takes one and follows it. Replace `N`, and `<url>` or `<war>` where a starter has one. The starters name files by path, so they work the same on Claude Code, on Codex and on an agent that loads no skills.

### A. One issue, research then build (default)

```
Read .claude/skills/battle-pipeline/SKILL.md and work issue #N.
Do Research. Do Build only if the verdict is fits.
Verify with .claude/skills/verify-field-glass/fg.sh only. Open the PR ready, as the last Build step says.
Do not run .claude/workflows/battle-loop.js. Do not start another issue in this session.
```

### B. Research only (stop at the verdict)

```
Read .claude/skills/battle-pipeline/SKILL.md. Do Research for issue #N.
Post the note and the verdict. Stop. Do not build.
```

### C. Build only (the note is already on the issue)

```
Read .claude/skills/battle-pipeline/SKILL.md. Do Build for issue #N (label researched).
Pull the note with note.py. Verify with .claude/skills/verify-field-glass/fg.sh only.
Open the PR ready. It says Closes #N.
```

### D. Review, then fix, an open PR

Use a session that did not build the battle, on a different model from the builder where you can choose one.

```
Read .claude/skills/battle-pipeline/SKILL.md. Do Review for PR <url>, issue #N. Post the review comment.
Then do Fix for the wrong and unsupported findings only. Same branch. Retake the shots the fix touches.
```

### E. Next from the queue (still one battle)

```
Read .claude/skills/battle-start/SKILL.md and the Battle queue, issue #53.
Take the next unchecked issue that has the labels research and ready-for-agent, for war <war>. Skip a war that has an open issue labelled building.
Tell me its number and war before you start. Then work it as starter A says. Stop after that one battle.
```

To work down the queue, repeat E, one session per battle. Do not put two battles in one session.

## After the starter

1. Confirm the issue number and war label before spending a long research turn.
2. Keep the fences from battle-pipeline (no engine edits; `question` if blocked).
3. Show Dave the `fg.sh` PNGs when Build finishes: send them with SendUserFile on Claude Code, or give their full paths on Codex and other agents.
