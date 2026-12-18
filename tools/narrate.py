#!/usr/bin/env python3
"""Generate each chapter's narration for one or more battles (docs/specs/narration.md).

  python3 tools/narrate.py fort-fisher [more ids] [--dry-run] [--force] [--over]

Each chapter's script is its `narration`, or its `text` when it has none. The voice is the one in narration.json for
the battle's war. ElevenLabs' own MP3 of each script is kept, never deleted, in battles/<id>/audio-src/ of the main
checkout, which git ignores, so a change of filter or encoding costs no characters and a worktree's originals outlive it. Every file is named by a hash of what made it, so a rerun sends only the
scripts whose text, voice or model changed, and files no chapter uses any more are removed.
battles/<id>/audio/manifest.json gives the page each chapter's file and length, and the time each sentence starts
(`marks`, from tools/narration-marks.mjs, which reads only the encoded files and can run on its own).

Before a battle's scripts are sent, tools/narration-audit.mjs checks that each line fits its chapter, from the script
alone. Nothing is sent while one does not, so no line is paid for and then rewritten; --force sends them anyway.
Nor is a battle sent when its characters pass the plan's credits left this month (Eleven v4 costs one credit per
character), so the allowance never runs out partway through a battle; --over sends it and pays past the plan.

Encoding (narration.json `encoding`): the voice's filter, then one fixed gain to the loudness target, measured in a
first pass, so nothing is compressed or limited; a chapter whose peaks would pass the ceiling sits lower instead.
Then mono AAC from Apple's encoder (aac_at, so macOS only) at the source's sample rate: ffmpeg's own AAC encoder
overshoots full scale on this voice's plosives.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from elevenlabs import credits_left, post  # noqa: E402

MAIN = Path(subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT,
                           capture_output=True, text=True, check=True).stdout.strip()).parent  # the main checkout, from a worktree too
OVER_PER_10K = 1.82  # US dollars for credits past the month's, Dave's figure of 2026-11-15


def spoken_hash(*parts):
    return hashlib.sha256("\n".join(str(p) for p in parts).encode()).hexdigest()[:16]


def voice_for(config, war):
    for vid, voice in config["voices"].items():
        if war in voice["wars"]:
            if not voice.get("voiceId"):
                sys.exit(f"The {vid} voice has no voiceId yet. Keep one with tools/narration-audition/audition.py.")
            return voice
    sys.exit(f"No voice in narration.json reads the {war}.")


def seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True)
    return round(float(out.stdout), 2)


def speak(model, voice, script, before, after, dest):
    dest.write_bytes(post(f"/text-to-speech/{voice['voiceId']}", {
        "text": script,
        "model_id": model,
        "previous_text": before,
        "next_text": after,
    }, "?output_format=mp3_44100_192", raw=True))


def encode(src, chain, enc, dest):
    pre = [chain] if chain else []
    probe = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", ",".join(pre + ["ebur128=peak=true:framelog=quiet"]), "-f", "null", "-"],
                           capture_output=True, text=True, check=True).stderr
    level = {k: float(line.split()[1]) for line in probe.splitlines() for k in ("I:", "Peak:") if line.strip().startswith(k)}
    gain = min(enc["lufs"] - level["I:"], enc["truePeak"] - level["Peak:"])  # quieter than the target rather than limited
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-af", ",".join(pre + [f"volume={gain:.2f}dB"]), "-ar", str(enc["sampleRate"]),
                    "-c:a", "aac_at", "-b:a", enc["bitrate"], "-movflags", "+faststart", str(dest)], check=True)


def narrate(config, war, battle_id, dry_run, force, over):
    folder = ROOT / "battles" / battle_id
    battle = json.loads((folder / "battle.json").read_text())
    voice = voice_for(config, war)
    model = config["speechModel"]
    enc = config["encoding"]
    audio, cache = folder / "audio", MAIN / "battles" / battle_id / "audio-src"
    scripts = [ev.get("narration") or ev["text"] for ev in battle["events"]]
    sources = [cache / f"{spoken_hash(model, voice['voiceId'], s)}.mp3" for s in scripts]
    # Apply repairs by MP3 stem so a different script or voice never inherits a cut.
    repairs = enc.get("sourceFilters", {})
    filters = [",".join(filter(None, [voice.get("filter"), repairs.get(src.stem)])) for src in sources]
    files = [f"{spoken_hash(model, voice['voiceId'], chain, enc['version'], s)}.m4a" for chain, s in zip(filters, scripts)]
    todo = [i for i, f in enumerate(files) if not (audio / f).exists()]
    asks = [i for i in todo if not sources[i].exists()]
    chars = sum(len(scripts[i]) for i in asks)
    print(f"{battle_id}: {len(todo)} of {len(files)} chapters to make, {len(asks)} to generate, {chars} characters", flush=True)
    fits = not asks or subprocess.run(["npm", "run", "--silent", "audit:narration", "--", "--fit", battle_id], cwd=ROOT).returncode == 0
    if dry_run:
        return chars
    if not fits and not force:
        sys.exit(f"{battle_id}: nothing sent. Fix the lines that do not fit their chapters, or pass --force.")
    left, extra = credits_left() if asks else (chars, 0)
    past = chars - max(left, 0)
    if past > 0 and not over:
        sys.exit(f"{battle_id}: nothing sent. It needs {chars} characters and the plan has {left} credits left this month. "
                 f"--over sends it anyway, about ${past / 10000 * OVER_PER_10K:.2f} past the plan.")
    if past > extra:
        sys.exit(f"{battle_id}: nothing sent. It needs {past} credits past the plan and ElevenLabs allows {extra}. "
                 "Turn on usage-based billing in the ElevenLabs dashboard first.")
    audio.mkdir(exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    for i in todo:
        print(f"  {i + 1:2}. {battle['events'][i]['title']}{'' if i in asks else ' (from audio-src)'}")
        if i in asks:
            speak(model, voice, scripts[i], scripts[i - 1] if i else None, scripts[i + 1] if i + 1 < len(scripts) else None, sources[i])
        encode(sources[i], filters[i], enc, audio / files[i])
    manifest = {"model": model, "voice": voice["voiceId"],
                "chapters": [{"file": f, "seconds": seconds(audio / f)} for f in files]}
    (audio / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    subprocess.run(["npm", "run", "--silent", "marks:narration", "--", battle_id], cwd=ROOT, check=True)  # the caption strip's page turns
    if any(e.get("cues") for e in battle["events"]):  # the second each cue is spoken at (ADR-0038); it needs whisper-cli, so a failure is reported, not fatal
        if subprocess.run(["npm", "run", "--silent", "cues:narration", "--", battle_id], cwd=ROOT).returncode:
            print(f"  ! {battle_id}: the cue moments were not written; run npm run cues:narration -- {battle_id}")
    for stale in set(p.name for p in audio.glob("*.m4a")) - set(files):
        (audio / stale).unlink()
        print(f"  removed {stale}")
    return chars


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("battles", nargs="+")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="send scripts whose lines do not fit their chapters")
    parser.add_argument("--over", action="store_true", help="send a battle the month's credits do not cover, and pay past the plan")
    args = parser.parse_args()
    config = json.loads((ROOT / "narration.json").read_text())
    wars = {b["id"]: b["war"] for b in json.loads((ROOT / "battles" / "index.json").read_text())}
    unknown = [b for b in args.battles if b not in wars]
    if unknown:
        sys.exit(f"Not in battles/index.json: {', '.join(unknown)}")
    total = sum(narrate(config, wars[b], b, args.dry_run, args.force, args.over) for b in args.battles)
    left, _ = credits_left()
    past = f", about ${(total - left) / 10000 * OVER_PER_10K:.2f} past the plan" if args.dry_run and total > left else ""
    print(f"{'Would send' if args.dry_run else 'Sent'} {total} characters. The plan has {left} credits left this month{past}.")


if __name__ == "__main__":
    main()
