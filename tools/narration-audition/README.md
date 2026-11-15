# Narrator audition

Designs the narrator voices for `docs/specs/narration.md` and lets Dave pick them by ear. Each voice
in `narration.json` has a written prompt and a sample script in the prose of its war. ElevenLabs
Voice Design returns three takes per prompt.

This folder is a research tool. `tools/build.sh` does not copy it into `dist/`.

## The key

The tool reads `ELEVENLABS_API_KEY` from the environment, then from `.env.local` at the repo root,
which git ignores. The ElevenLabs CLI (`npx -y @elevenlabs/cli@latest onboard init`) made that file
and reads the same one. Write the key into it without it reaching the history or the screen:

```bash
cd /Users/claw/dev/gh/vauseware/field-glass && read -rs "K?ElevenLabs key: " && printf 'ELEVENLABS_API_KEY=%s\n' "$K" > .env.local && unset K
```

The key needs Voices access (read and write). Never put it in a tracked file or in a chat.

## Run it

Start every command with `cd /Users/claw/dev/gh/vauseware/field-glass &&`.

| Command | What it does |
|---|---|
| `python3 tools/narration-audition/audition.py design --dry-run` | Prints each prompt and the characters a run would send. Sends nothing. |
| `python3 tools/narration-audition/audition.py design` | One round of three takes for every voice. About 1,800 characters. |
| `python3 tools/narration-audition/audition.py design --voice civil-war` | One more round for one voice, after editing its prompt in `narration.json`. |
| `python3 tools/narration-audition/audition.py keep civil-war 1-2` | Saves take 2 of round 1 to the ElevenLabs account and writes its voice id into `narration.json`. |

Takes land in `out/`, which git ignores. Earlier rounds stay, so a new prompt can be heard against
the old one.

## Listen

```bash
cd /Users/claw/dev/gh/vauseware/field-glass && python3 -m http.server 8000
```

Open http://localhost:8000/tools/narration-audition/. From another machine over SSH, forward the
port first (`ssh -L 8000:localhost:8000 <mini>`).

## What a take is and is not

A take is read by the Voice Design model, not by Eleven v4, which reads the real chapters. A kept
voice may sound a little different there. Judge the timbre and accent here, and the delivery on the
first full battle.
