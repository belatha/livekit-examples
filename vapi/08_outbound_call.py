"""Pure Vapi outbound dialer: places a phone call via an existing Vapi assistant.

Env: VAPI_API_KEY, VAPI_PHONE_NUMBER_ID, VAPI_ASSISTANT_ID (optional fallback)
Run: python vapi/08_outbound_call.py +14155551234 <assistant_id>
NOTE: Unlike LiveKit's 08_outbound_call.py (SIP CreateSIPParticipant + a separate
agent worker dispatched into the room), Vapi outbound is a single HTTP POST —
the assistant logic already lives server-side on the Vapi assistant resource.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser(description="Place a Vapi outbound phone call.")
parser.add_argument("phone", help="E.164 phone number, e.g. +14155551234")
parser.add_argument(
    "assistant_id",
    nargs="?",
    default=os.environ.get("VAPI_ASSISTANT_ID"),
    help="Vapi assistant id (falls back to VAPI_ASSISTANT_ID env)",
)
args = parser.parse_args()

# WHY: positional optional + env fallback gives a clean CLI without re-typing UUIDs.
if not args.assistant_id:
    raise SystemExit("Provide assistant_id positionally or set VAPI_ASSISTANT_ID.")

api_key = os.environ["VAPI_API_KEY"]
phone_number_id = os.environ["VAPI_PHONE_NUMBER_ID"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"

body = {
    "phoneNumberId": phone_number_id,
    "customer": {"number": args.phone},
    "assistantId": args.assistant_id,
}

print(f"Calling {args.phone} with assistant {args.assistant_id}...")
resp = requests.post(f"{base}/call/phone", headers=headers, json=body)
resp.raise_for_status()
call = resp.json()
print(f"Call id: {call.get('id')}")
print(f"Status:  {call.get('status')}")
