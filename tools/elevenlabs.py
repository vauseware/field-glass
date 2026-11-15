"""The ElevenLabs API, as the narration tools use it. The key comes from the environment, then from the ignored
.env.local at the repo root, which the ElevenLabs CLI's onboard step writes."""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io/v1"
ENV_FILE = Path(__file__).resolve().parent.parent / ".env.local"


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


def post(path, body, query="", raw=False):
    return call(urllib.request.Request(
        f"{API}{path}{query}",
        data=json.dumps(body).encode(),
        headers={"xi-api-key": api_key(), "Content-Type": "application/json"},
    ), path, raw)


def credits_left():
    """The plan's credits left this month, and how many more the account may buy past them. The key needs the User
    read permission."""
    sub = call(urllib.request.Request(f"{API}/user/subscription", headers={"xi-api-key": api_key()}), "/user/subscription")
    return sub["character_limit"] - sub["character_count"], sub.get("max_character_limit_extension") or 0


def call(req, path, raw=False):
    try:
        with urllib.request.urlopen(req, timeout=300) as res:
            return res.read() if raw else json.load(res)
    except urllib.error.HTTPError as err:
        sys.exit(f"ElevenLabs answered {err.code} for {path}: {err.read().decode(errors='replace')[:600]}")
    except urllib.error.URLError as err:
        sys.exit(f"Could not reach ElevenLabs: {err.reason}")
