"""Minimal Vapi voice agent: Deepgram STT + GPT-4o-mini + ElevenLabs voice.

Env: VAPI_API_KEY
Run: python vapi/03_voice_agent.py --name demo-voice-agent
NOTE: Equivalent of LiveKit's 03 voice agent. Vapi assistants are server-side
configs; you reach them via outbound call, inbound phone binding, or Web SDK.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("--name", default="demo-voice-agent")
args = parser.parse_args()

api_key = os.environ["VAPI_API_KEY"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"

# WHY: idempotency — list assistants and reuse a match by name before creating.
existing = requests.get(f"{base}/assistant?limit=100", headers=headers)
existing.raise_for_status()
match = next((a for a in existing.json() if a.get("name") == args.name), None)

if match:
    assistant_id = match["id"]
    print(f"Reusing existing assistant: {assistant_id}")
else:
    body = {
        "name": args.name,
        "firstMessage": "Hi! I'm your bilingual assistant. How can I help?",
        "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "en"},
        "model": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "messages": [{
                "role": "system",
                "content": "You are a friendly bilingual (English/Hindi) voice assistant. Keep replies under 2 sentences.",
            }],
        },
        "voice": {"provider": "11labs", "voiceId": "Burt"},
    }
    resp = requests.post(f"{base}/assistant", headers=headers, json=body)
    resp.raise_for_status()
    assistant_id = resp.json()["id"]
    print(f"Created assistant: {assistant_id}")

print(
    f"Next: outbound -> python vapi/08_outbound_call.py +1XXXXXXXXXX {assistant_id} | "
    "inbound -> bind to a Vapi phone number | web -> use Vapi Web SDK with public key."
)
