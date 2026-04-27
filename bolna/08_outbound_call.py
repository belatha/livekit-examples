"""Pure outbound dialer: triggers a Bolna outbound call via POST /call.

Env: BOLNA_API_KEY, BOLNA_FROM_NUMBER, BOLNA_AGENT_ID
Run: python 08_outbound_call.py +14155551234 [<agent_id>] [--from-number +1...] [--name Alice]

NOTE: unlike LiveKit's 08_outbound_call.py (which creates a SIP participant and
relies on a separate worker process to drive the conversation), Bolna's outbound
is a single HTTP request — the agent logic already lives server-side under agent_id.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

ap = argparse.ArgumentParser(description="Place a Bolna outbound call.")
ap.add_argument("phone", help="E.164 recipient, e.g. +14155551234")
ap.add_argument("agent_id", nargs="?", default=None, help="Bolna agent_id (or env BOLNA_AGENT_ID)")
ap.add_argument("--agent-id", dest="agent_id_flag", default=None)
ap.add_argument("--from-number", default=os.getenv("BOLNA_FROM_NUMBER"))
ap.add_argument("--name", default=None, help="Optional first_name for user_data templating")
args = ap.parse_args()

agent_id = args.agent_id or args.agent_id_flag or os.environ["BOLNA_AGENT_ID"]

body = {
    "agent_id": agent_id,
    "recipient_phone_number": args.phone,
    "from_phone_number": args.from_number,
    # WHY: user_data is what {first_name} placeholders in the agent's system prompt resolve to.
    "user_data": {"first_name": args.name} if args.name else {},
}

resp = requests.post(
    "https://api.bolna.ai/call",
    headers={"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"},
    json=body,
)
data = resp.json()
print(f"execution_id={data.get('id')} status={resp.status_code}")
