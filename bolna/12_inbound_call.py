"""Idempotently create a Bolna inbound receptionist agent + (optionally) bind a number.

Env: BOLNA_API_KEY, BOLNA_BOOKING_URL, BOLNA_PHONE_NUMBER_ID (optional)
Run: python 12_inbound_call.py [--name demo-inbound-receptionist] [--phone-number-id pn_...]

NOTE: LiveKit's 12_inbound_call.py is a long-running worker that joins SIP-routed
rooms via a dispatch rule. Bolna's inbound is purely declarative: we POST an agent
config and (optionally) POST /inbound/setup to bind a Bolna-owned number, or paste
the agent's "Inbound API URL" into a Twilio/Plivo voice webhook for BYOC.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

BASE = "https://api.bolna.ai"
HEADERS = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="demo-inbound-receptionist")
ap.add_argument("--phone-number-id", default=os.getenv("BOLNA_PHONE_NUMBER_ID"))
args = ap.parse_args()

SYSTEM_PROMPT = (
    "You are the front-desk receptionist at Sarvam Clinic. Greet the caller warmly, "
    "identify yourself as the clinic's assistant. You can: book/reschedule "
    "appointments, share clinic hours (Mon-Sat 9am-6pm) and location (MG Road, "
    "Bangalore), or transfer to a human nurse. Reply <=2 sentences."
)

# WHY: search-by-name first so re-runs don't pile up duplicate agents.
existing = requests.get(f"{BASE}/v2/agent/all", headers=HEADERS).json()
match = next((a for a in existing if a.get("agent_name") == args.name), None)
if match:
    agent_id = match["agent_id"]
    print(f"found existing agent_id={agent_id}")
else:
    body = {
        "agent_config": {
            "agent_name": args.name,
            "agent_type": "other",
            "agent_welcome_message": "Hi, Sarvam Clinic front desk speaking, how can I help?",
            "tasks": [{
                "task_type": "conversation",
                "toolchain": {
                    "execution": "parallel",
                    "pipelines": [["transcriber", "llm", "synthesizer"]],
                },
                "tools_config": {
                    "input": {"format": "wav", "provider": "twilio"},
                    "output": {"format": "wav", "provider": "twilio"},
                    "transcriber": {"provider": "sarvam", "model": "saarika:v2.5", "language": "en"},
                    "synthesizer": {
                        "provider": "sarvam",
                        "provider_config": {
                            "voice": "anushka", "model": "bulbul:v2",
                            "target_language_code": "en-IN",
                        },
                    },
                    "llm_agent": {"provider": "openai", "model": "gpt-4o-mini", "temperature": 0.2},
                    "api_tools": {
                        "tools": [
                            # WHY: transfer_call is a Bolna built-in — no tools_params URL needed.
                            {"name": "transfer_call",
                             "description": "Transfer the caller to a human nurse."},
                            {"name": "book_appointment",
                             "description": "Book an appointment slot for the caller.",
                             "parameters": {
                                 "type": "object",
                                 "properties": {
                                     "date": {"type": "string"},
                                     "time": {"type": "string"},
                                     "reason": {"type": "string"},
                                 },
                                 "required": ["date", "time", "reason"],
                             }},
                        ],
                        "tools_params": {
                            "book_appointment": {
                                "url": os.environ["BOLNA_BOOKING_URL"],
                                "method": "POST",
                                "param": {
                                    "date": "%(date)s",
                                    "time": "%(time)s",
                                    "reason": "%(reason)s",
                                },
                            },
                        },
                    },
                },
                "task_config": {"hangup_after_silence": 30},
            }],
        },
        "agent_prompts": {"task_1": {"system_prompt": SYSTEM_PROMPT}},
    }
    created = requests.post(f"{BASE}/v2/agent", headers=HEADERS, json=body).json()
    agent_id = created["agent_id"]
    print(f"created agent_id={agent_id}")

if args.phone_number_id:
    # WHY: only Bolna-owned numbers can be bound via /inbound/setup; BYOC uses webhook paste.
    bound = requests.post(
        f"{BASE}/inbound/setup", headers=HEADERS,
        json={"agent_id": agent_id, "phone_number_id": args.phone_number_id},
    )
    print(f"bound phone_number_id={args.phone_number_id} status={bound.status_code}")
else:
    print("no BOLNA_PHONE_NUMBER_ID set. To bind a number:")
    print("  1) POST /phone-numbers/buy to get a Bolna-owned number, then re-run with --phone-number-id, OR")
    print(f"  2) BYOC: paste the agent's 'Inbound API URL' (dashboard, agent {agent_id}) into Twilio/Plivo voice webhook.")
