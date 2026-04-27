"""Speech-to-text via Sarvam direct (Bolna's internal Indic STT provider).

Env: SARVAM_API_KEY
Run: python 02_stt.py audio.wav --lang unknown --model saarika:v2.5

NOTE: LiveKit ships STT plugins; Bolna does NOT expose a standalone STT HTTP
endpoint (transcription only happens inside an active agent call). We therefore
fall back to Sarvam directly, which is the same engine Bolna wires into its
transcriber pipeline for Indic languages.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("audio_file")
parser.add_argument("--lang", default="unknown")
parser.add_argument("--model", default="saarika:v2.5")
args = parser.parse_args()

# WHY: Sarvam STT requires multipart/form-data; `requests` builds it via files=/data=.
with open(args.audio_file, "rb") as f:
    resp = requests.post(
        "https://api.sarvam.ai/speech-to-text",
        headers={"api-subscription-key": os.environ["SARVAM_API_KEY"]},
        files={"file": (os.path.basename(args.audio_file), f, "audio/wav")},
        data={"language_code": args.lang, "model": args.model},
    )

body = resp.json()
print("transcript:", body.get("transcript"))
print("language:", body.get("language_code"))
