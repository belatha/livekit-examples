"""Text-to-speech via Bolna or Sarvam direct.

Env: BOLNA_API_KEY, SARVAM_API_KEY, BOLNA_TTS_ENABLED (optional, "1" to use Bolna).
Run: python 01_tts.py --text "Hello world" --lang en-IN --speaker anushka --out out.wav

NOTE: LiveKit exposes TTS plugins directly; Bolna's standalone /user/tts_sample is
gated to enterprise accounts. We default to Sarvam (the same engine Bolna uses
internally for Indic) and offer the Bolna path opt-in via BOLNA_TTS_ENABLED=1.
"""
import argparse
import base64
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("--text", required=True)
parser.add_argument("--lang", default="en-IN")
parser.add_argument("--speaker", default="anushka")
parser.add_argument("--out", default="out.wav")
args = parser.parse_args()

# WHY: branch on env so the same script demos both providers without code edits.
if os.getenv("BOLNA_TTS_ENABLED") == "1":
    resp = requests.post(
        "https://api.bolna.ai/user/tts_sample",
        headers={"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"},
        json={
            "text": args.text,
            "provider": "sarvam",
            "provider_config": {
                "voice": args.speaker,
                "model": "bulbul:v2",
                "target_language_code": args.lang,
            },
        },
    )
    # WHY: Bolna returns raw audio bytes, not JSON.
    audio_bytes = resp.content
else:
    resp = requests.post(
        "https://api.sarvam.ai/text-to-speech",
        headers={"api-subscription-key": os.environ["SARVAM_API_KEY"]},
        json={
            "text": args.text,
            "target_language_code": args.lang,
            "speaker": args.speaker,
            "model": "bulbul:v2",
            "output_audio_codec": "wav",
        },
    )
    # WHY: Sarvam returns JSON with base64-encoded WAV in `audios[0]`.
    audio_bytes = base64.b64decode(resp.json()["audios"][0])

with open(args.out, "wb") as f:
    f.write(audio_bytes)
print(f"wrote {args.out} ({len(audio_bytes)} bytes)")
