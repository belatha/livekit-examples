"""Vapi outbound CSAT survey: 3-question feedback call for Sarvam Clinic.

Env: VAPI_API_KEY, VAPI_PHONE_NUMBER_ID, VAPI_SURVEY_WEBHOOK_URL
Run: python vapi/13_outbound_survey.py +14155551234
NOTE: LiveKit's 13 writes surveys.json from inside the agent worker. Vapi POSTs
record_survey(satisfaction, improvement, would_recommend) to the configured
webhook URL — wire it at a tiny Flask/FastAPI handler that appends to
surveys.json. This file just provisions the assistant and dials.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("phone", help="E.164 phone number")
args = parser.parse_args()

api_key = os.environ["VAPI_API_KEY"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"
survey_webhook = os.environ.get("VAPI_SURVEY_WEBHOOK_URL", "https://example.com/vapi/survey")

SYSTEM = (
    "You are running a 30-second satisfaction survey for Sarvam Clinic. Ask "
    "exactly: (1) On a scale of 1 to 5 how satisfied were you, (2) what is the "
    "single biggest thing we could improve, (3) would you recommend us yes or "
    "no. After all three, call record_survey with the structured fields, thank "
    "the caller, and end the call. Replies under one sentence."
)

ASSISTANT_NAME = "outbound-survey"

# WHY: idempotency — reuse by name across re-runs.
existing = requests.get(f"{base}/assistant?limit=100", headers=headers).json()
match = next((a for a in existing if a.get("name") == ASSISTANT_NAME), None)

if match:
    assistant_id = match["id"]
    print(f"Reusing assistant: {assistant_id}")
else:
    body = {
        "name": ASSISTANT_NAME,
        "endCallFunctionEnabled": True,
        "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "en"},
        "voice": {"provider": "11labs", "voiceId": "Burt"},
        "model": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "messages": [{"role": "system", "content": SYSTEM}],
            "tools": [
                {"type": "endCall"},
                {
                    "type": "function",
                    "function": {
                        "name": "record_survey",
                        "description": "Persist the structured survey result.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "satisfaction": {"type": "integer", "minimum": 1, "maximum": 5},
                                "improvement": {"type": "string"},
                                "would_recommend": {"type": "boolean"},
                            },
                            "required": ["satisfaction", "improvement", "would_recommend"],
                        },
                    },
                    "server": {"url": survey_webhook},
                    "async": False,
                },
            ],
        },
    }
    r = requests.post(f"{base}/assistant", headers=headers, json=body)
    r.raise_for_status()
    assistant_id = r.json()["id"]
    print(f"Created assistant: {assistant_id}")

call_body = {
    "phoneNumberId": os.environ["VAPI_PHONE_NUMBER_ID"],
    "customer": {"number": args.phone},
    "assistantId": assistant_id,
}
resp = requests.post(f"{base}/call/phone", headers=headers, json=call_body)
resp.raise_for_status()
print(f"Call id: {resp.json().get('id')}")
