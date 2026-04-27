"""One-shot STT equivalent of LiveKit's 02_stt.

Env: DEEPGRAM_API_KEY
Run: python vapi/02_stt.py path/to/audio.wav --lang en
NOTE: Vapi has no standalone STT endpoint; this delegates to Deepgram
directly (the same provider Vapi uses internally for transcription).
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("audio_file")
parser.add_argument("--lang", default="en")
args = parser.parse_args()

api_key = os.environ["DEEPGRAM_API_KEY"]

with open(args.audio_file, "rb") as f:
    audio_bytes = f.read()

# WHY: nova-3 is the current Deepgram default that Vapi wires by default.
url = f"https://api.deepgram.com/v1/listen?model=nova-3&language={args.lang}"
resp = requests.post(
    url,
    headers={
        "Authorization": f"Token {api_key}",
        "Content-Type": "audio/wav",
    },
    data=audio_bytes,
)
resp.raise_for_status()

data = resp.json()
transcript = data["results"]["channels"][0]["alternatives"][0]["transcript"]
print(transcript)
