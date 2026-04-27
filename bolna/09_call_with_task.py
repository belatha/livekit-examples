"""Goal-oriented appointment-confirmation outbound call (idempotent agent setup + dial).

Env: BOLNA_API_KEY, BOLNA_FROM_NUMBER, BOLNA_WEBHOOK_URL (optional, post-call delivery)
Run: python 09_call_with_task.py +14155551234 --name Alice

NOTE: unlike LiveKit's 09 worker (which receives a tool callback in-process), Bolna's
structured outcome arrives AFTER the call as `extracted_data` on the post-call webhook
(set agent_config.webhook_url at create time). The conversation hangs up via the
built-in `end_call` tool; the second extraction task derives the structured outcome.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

ap = argparse.ArgumentParser()
ap.add_argument("phone", help="E.164 recipient")
ap.add_argument("--name", required=True, help="Patient first name")
args = ap.parse_args()

BASE = "https://api.bolna.ai"
HEADERS = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}
NAME = "demo-appointment-agent"

SYSTEM_PROMPT = (
    "You are calling on behalf of Dr. Patel's clinic to confirm tomorrow's 4pm "
    "appointment with {first_name}. Greet the patient by name. Ask if 4pm tomorrow "
    "works. If yes, confirm; if no, offer 11am or 2pm. After deciding, say goodbye "
    "and end the call. Keep replies under 2 sentences."
)

# WHY: search-by-name first so re-runs don't pile up duplicate agents.
existing = requests.get(f"{BASE}/v2/agent/all", headers=HEADERS).json()
match = next((a for a in existing if a.get("agent_name") == NAME), None)
if match:
    agent_id = match["agent_id"]
    print(f"reusing agent_id={agent_id}")
else:
    body = {
        "agent_config": {
            "agent_name": NAME,
            "agent_type": "other",
            "agent_welcome_message": "Hello, this is Dr. Patel's clinic calling.",
            "webhook_url": os.getenv("BOLNA_WEBHOOK_URL", ""),
            "tasks": [
                {
                    "task_type": "conversation",
                    "tools_config": {
                        "transcriber": {"provider": "sarvam", "model": "saarika:v2.5", "language": "en"},
                        "synthesizer": {
                            "provider": "sarvam",
                            "provider_config": {"voice": "anushka", "model": "bulbul:v2", "target_language_code": "en-IN"},
                        },
                        "llm_agent": {"provider": "openai", "model": "gpt-4o-mini"},
                        # WHY: built-in end_call lets the LLM hang up cleanly once outcome is reached.
                        "api_tools": {"tools": [{"type": "built-in", "name": "end_call"}]},
                    },
                },
                {
                    "task_type": "extraction",
                    "tools_config": {
                        "llm_agent": {
                            "llm_config": {
                                "provider": "openai",
                                "model": "gpt-4o-mini",
                                "extraction_details": "outcome:string (one of confirmed|rescheduled|declined), note:string",
                            }
                        }
                    },
                },
            ],
        },
        "agent_prompts": {"task_1": {"system_prompt": SYSTEM_PROMPT}},
    }
    agent_id = requests.post(f"{BASE}/v2/agent", headers=HEADERS, json=body).json()["agent_id"]
    print(f"created agent_id={agent_id}")

call = requests.post(
    f"{BASE}/call",
    headers=HEADERS,
    json={
        "agent_id": agent_id,
        "recipient_phone_number": args.phone,
        "from_phone_number": os.environ["BOLNA_FROM_NUMBER"],
        "user_data": {"first_name": args.name},
    },
).json()
print(f"execution_id={call.get('id')}")
