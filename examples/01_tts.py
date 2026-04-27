"""Sarvam TTS: synthesize text to a WAV file via the REST API.

Env: SARVAM_API_KEY
Run: python examples/01_tts.py --text "Namaste duniya" --lang hi-IN --out hello.wav
"""
import argparse
import base64
import os

import requests
from dotenv import load_dotenv

load_dotenv()

SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"


def main() -> None:
    parser = argparse.ArgumentParser(description="Sarvam TTS to WAV file")
    parser.add_argument("--text", required=True)
    parser.add_argument("--lang", default="en-IN")
    parser.add_argument("--speaker", default="anushka")
    parser.add_argument("--out", default="out.wav")
    args = parser.parse_args()

    api_key = os.environ["SARVAM_API_KEY"]

    resp = requests.post(
        SARVAM_TTS_URL,
        headers={"api-subscription-key": api_key, "Content-Type": "application/json"},
        json={
            "text": args.text,
            "target_language_code": args.lang,
            "speaker": args.speaker,
            "model": "bulbul:v2",
            "output_audio_codec": "wav",
        },
        timeout=60,
    )
    resp.raise_for_status()
    audio_b64 = resp.json()["audios"][0]
    audio_bytes = base64.b64decode(audio_b64)

    with open(args.out, "wb") as f:
        f.write(audio_bytes)
    print(f"wrote {len(audio_bytes)} bytes to {args.out}")


if __name__ == "__main__":
    main()
