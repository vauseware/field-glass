#!/usr/bin/env python3
"""Design narrator voices with ElevenLabs Voice Design and keep the ones Dave picks.

  python3 tools/narration-audition/audition.py design [--voice ID] [--dry-run]
  python3 tools/narration-audition/audition.py keep VOICE ROUND-N

`design` asks for three candidates per voice in narration.json, each reading that voice's sample
script, and saves them under out/ for index.html to play. `keep` saves one candidate to the
ElevenLabs account and writes its voice id into narration.json.
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE.parent.parent / "narration.json"
ENV_FILE = HERE.parent.parent / ".env.local"
OUT = HERE / "out"
CANDIDATES = OUT / "candidates.json"
API = "https://api.elevenlabs.io/v1"
SAMPLE_CHARS = (100, 1000)


def api_key():
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key and ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "ELEVENLABS_API_KEY":
                key = value.strip().strip("'\"")
    if not key:
        sys.exit("No ElevenLabs key in the environment or in .env.local. See tools/narration-audition/README.md.")
    return key


def post(path, body, query=""):
    key = api_key()
    req = urllib.request.Request(
        f"{API}{path}{query}",
        data=json.dumps(body).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as res:
            return json.load(res)
    except urllib.error.HTTPError as err:
        sys.exit(f"ElevenLabs answered {err.code} for {path}: {err.read().decode(errors='replace')[:600]}")
    except urllib.error.URLError as err:
        sys.exit(f"Could not reach ElevenLabs: {err.reason}")


def load(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def design(config, only, dry_run):
    voices = config["voices"]
    if only and only not in voices:
        sys.exit(f"No voice '{only}' in narration.json. Voices: {', '.join(voices)}")
    chosen = {only: voices[only]} if only else voices
    for vid, voice in chosen.items():
        n = len(voice["sample"]["script"])
        if not SAMPLE_CHARS[0] <= n <= SAMPLE_CHARS[1]:
            sys.exit(f"{vid}: the sample script is {n} characters. Voice Design takes {SAMPLE_CHARS[0]} to {SAMPLE_CHARS[1]}.")
    total = sum(len(v["sample"]["script"]) for v in chosen.values())
    if dry_run:
        for vid, voice in chosen.items():
            print(f"{vid}: {len(voice['sample']['script'])} characters\n  {voice['prompt']}")
        print(f"Would send {total} characters in {len(chosen)} requests. Nothing sent.")
        return

    OUT.mkdir(exist_ok=True)
    rounds = load(CANDIDATES, [])
    for vid, voice in chosen.items():
        number = 1 + sum(1 for r in rounds if r["voice"] == vid)
        print(f"{vid}: designing round {number}")
        res = post(
            "/text-to-voice/design",
            {"voice_description": voice["prompt"], "text": voice["sample"]["script"], "model_id": config["designModel"]},
            "?output_format=mp3_44100_192",
        )
        takes = []
        for i, preview in enumerate(res["previews"], 1):
            name = f"{vid}-r{number}-{i}.mp3"
            (OUT / name).write_bytes(base64.b64decode(preview["audio_base_64"]))
            takes.append({"n": i, "file": name, "generatedVoiceId": preview["generated_voice_id"], "seconds": preview.get("duration_secs")})
        rounds.append({
            "voice": vid,
            "round": number,
            "made": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "wars": voice["wars"],
            "prompt": voice["prompt"],
            "sample": voice["sample"],
            "takes": takes,
        })
        save(CANDIDATES, rounds)
    print(f"Sent {total} characters. Play them: see tools/narration-audition/README.md.")


def keep(config, vid, pick):
    if vid not in config["voices"]:
        sys.exit(f"No voice '{vid}' in narration.json.")
    try:
        number, n = (int(x) for x in pick.split("-"))
    except ValueError:
        sys.exit("Name the pick as ROUND-N, for example 1-2 for the second take of round 1.")
    rnd = next((r for r in load(CANDIDATES, []) if r["voice"] == vid and r["round"] == number), None)
    take = next((t for t in rnd["takes"] if t["n"] == n), None) if rnd else None
    if not take:
        sys.exit(f"No take {pick} for '{vid}' in {CANDIDATES.name}. Run design first.")
    others = [t["generatedVoiceId"] for t in rnd["takes"] if t["n"] != n]
    res = post("/text-to-voice", {
        "voice_name": f"Field Glass {vid}",
        "voice_description": rnd["prompt"],
        "generated_voice_id": take["generatedVoiceId"],
        "played_not_selected_voice_ids": others,
    })
    config["voices"][vid]["voiceId"] = res["voice_id"]
    config["voices"][vid]["prompt"] = rnd["prompt"]
    save(CONFIG, config)
    print(f"{vid}: kept take {pick} as voice {res['voice_id']}. narration.json updated.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("design")
    d.add_argument("--voice")
    d.add_argument("--dry-run", action="store_true")
    k = sub.add_parser("keep")
    k.add_argument("voice")
    k.add_argument("pick")
    args = parser.parse_args()
    config = load(CONFIG)
    if args.cmd == "design":
        design(config, args.voice, args.dry_run)
    else:
        keep(config, args.voice, args.pick)


if __name__ == "__main__":
    main()
