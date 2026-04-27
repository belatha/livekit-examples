"""Goal-oriented Vapi call: confirms tomorrow's 4pm appointment, end-to-end.

Env: VAPI_API_KEY, VAPI_PHONE_NUMBER_ID, VAPI_TOOL_WEBHOOK_URL (where report_outcome lands)
Run: python vapi/09_call_with_task.py +14155551234 --name "Asha"
NOTE: LiveKit's 09 is a long-running worker that joins a room. Vapi puts the
agent logic server-side; the report_outcome result is POSTed to your webhook
(see vapi/10_tool_call_agent.py for the matching FastAPI handler shape).
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("phone", help="E.164 phone number")
parser.add_argument("--name", default="there", help="Caller's name for {{caller_name}}")
args = parser.parse_args()

api_key = os.environ["VAPI_API_KEY"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"
tool_webhook = os.environ.get("VAPI_TOOL_WEBHOOK_URL", "https://example.com/vapi/tools")

SYSTEM = (
    "You are calling on behalf of Dr. Patel's clinic to confirm tomorrow's 4pm "
    "appointment. Greet by name (use {{caller_name}}). Ask if 4pm tomorrow works. "
    "If yes, say 'Confirmed'. If no, offer 11am or 2pm. Once decided, call "
    "report_outcome with status one of confirmed|rescheduled|declined and a "
    "one-line note. Then say goodbye and end the call."
)

ASSISTANT_NAME = "appointment-confirm"

# WHY: idempotency — list assistants and reuse a match by name before creating.
existing = requests.get(f"{base}/assistant?limit=100", headers=headers)
existing.raise_for_status()
match = next((a for a in existing.json() if a.get("name") == ASSISTANT_NAME), None)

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
                        "name": "report_outcome",
                        "description": "Report call outcome.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "status": {"type": "string", "enum": ["confirmed", "rescheduled", "declined"]},
                                "note": {"type": "string"},
                            },
                            "required": ["status", "note"],
                        },
                    },
                    "server": {"url": tool_webhook},
                    "async": False,
                },
            ],
        },
    }
    resp = requests.post(f"{base}/assistant", headers=headers, json=body)
    resp.raise_for_status()
    assistant_id = resp.json()["id"]
    print(f"Created assistant: {assistant_id}")

# WHY: variableValues fills the {{caller_name}} mustache slot in the system prompt.
call_body = {
    "phoneNumberId": os.environ["VAPI_PHONE_NUMBER_ID"],
    "customer": {"number": args.phone, "name": args.name},
    "assistantId": assistant_id,
    "assistantOverrides": {"variableValues": {"caller_name": args.name}},
}
resp = requests.post(f"{base}/call/phone", headers=headers, json=call_body)
resp.raise_for_status()
print(f"Call id: {resp.json().get('id')}")
