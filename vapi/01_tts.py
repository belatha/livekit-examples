"""One-shot TTS equivalent of LiveKit's 01_tts.

Env: ELEVENLABS_API_KEY
Run: python vapi/01_tts.py --text "Hello world" --out out.mp3
NOTE: Vapi has no standalone TTS endpoint; this delegates to ElevenLabs
directly (the same provider Vapi uses internally for this voice).
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

# WHY: Rachel is a stable default voice id documented by ElevenLabs.
DEFAULT_VOICE = "21m00Tcm4TlvDq8ikWAM"

parser = argparse.ArgumentParser()
parser.add_argument("--text", required=True)
parser.add_argument("--voice", default=DEFAULT_VOICE)
parser.add_argument("--out", default="out.mp3")
args = parser.parse_args()

api_key = os.environ["ELEVENLABS_API_KEY"]
url = f"https://api.elevenlabs.io/v1/text-to-speech/{args.voice}"

# WHY: multilingual_v2 matches Vapi's default ElevenLabs model for parity.
resp = requests.post(
    url,
    headers={"xi-api-key": api_key, "Content-Type": "application/json"},
    json={"text": args.text, "model_id": "eleven_multilingual_v2"},
)
resp.raise_for_status()

with open(args.out, "wb") as f:
    f.write(resp.content)

print(f"Wrote {len(resp.content)} bytes to {args.out}")
