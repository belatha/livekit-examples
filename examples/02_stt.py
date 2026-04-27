"""Sarvam STT: transcribe an audio file via the REST API.

Env: SARVAM_API_KEY
Run: python examples/02_stt.py hello.wav --lang hi-IN
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"


def main() -> None:
    parser = argparse.ArgumentParser(description="Sarvam STT from audio file")
    parser.add_argument("audio_file")
    parser.add_argument("--lang", default="unknown")
    parser.add_argument("--model", default="saarika:v2.5")
    args = parser.parse_args()

    api_key = os.environ["SARVAM_API_KEY"]

    with open(args.audio_file, "rb") as f:
        resp = requests.post(
            SARVAM_STT_URL,
            headers={"api-subscription-key": api_key},
            files={"file": (os.path.basename(args.audio_file), f, "application/octet-stream")},
            data={"language_code": args.lang, "model": args.model},
            timeout=120,
        )
    resp.raise_for_status()
    body = resp.json()
    print(f"transcript: {body['transcript']}")
    print(f"language:   {body.get('language_code', 'unknown')}")


if __name__ == "__main__":
    main()
