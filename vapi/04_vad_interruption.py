"""Vapi assistant tuned for crisp barge-in / VAD interruption.

Env: VAPI_API_KEY
Run: python vapi/04_vad_interruption.py --name demo-vad-agent
NOTE: Equivalent of LiveKit's 04 VAD/interruption demo. Tuning lives on the
assistant config (startSpeakingPlan/stopSpeakingPlan); call via Web SDK or phone.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("--name", default="demo-vad-agent")
args = parser.parse_args()

api_key = os.environ["VAPI_API_KEY"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"

# WHY: idempotency — reuse by name to avoid spamming duplicate assistants.
existing = requests.get(f"{base}/assistant?limit=100", headers=headers)
existing.raise_for_status()
match = next((a for a in existing.json() if a.get("name") == args.name), None)

if match:
    assistant_id = match["id"]
    print(f"Reusing existing assistant: {assistant_id}")
else:
    body = {
        "name": args.name,
        "firstMessage": "Ask me about India's monsoons and try interrupting me.",
        "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "en"},
        "model": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "messages": [{
                "role": "system",
                "content": "You are a chatty assistant. When asked, recite a long descriptive paragraph about India's monsoons so the user can interrupt you mid-sentence. Yield gracefully when interrupted.",
            }],
        },
        "voice": {"provider": "11labs", "voiceId": "Burt"},
        # WHY: barge-in tuning — short waitSeconds + smart endpointing, fast stop on 2 words.
        "silenceTimeoutSeconds": 30,
        "backgroundDenoisingEnabled": True,
        "startSpeakingPlan": {"waitSeconds": 0.4, "smartEndpointingEnabled": True},
        "stopSpeakingPlan": {"numWords": 2, "voiceSeconds": 0.2, "backoffSeconds": 1},
        "responseDelaySeconds": 0.4,
        "llmRequestDelaySeconds": 0.1,
    }
    resp = requests.post(f"{base}/assistant", headers=headers, json=body)
    resp.raise_for_status()
    assistant_id = resp.json()["id"]
    print(f"Created assistant: {assistant_id}")

print(
    f"Next: test interruption via Web SDK or phone. Outbound: "
    f"python vapi/08_outbound_call.py +1XXXXXXXXXX {assistant_id}"
)
