"""Outbound CSAT survey: idempotent agent with extraction task + dial.

Env: BOLNA_API_KEY, BOLNA_FROM_NUMBER, BOLNA_WEBHOOK_URL (optional, post-call)
Run: python 13_outbound_survey.py +14155551234

NOTE: unlike LiveKit's 13 (which writes surveys.json from an in-process tool callback),
Bolna delivers the structured survey via the post-call webhook's `extracted_data` field.
Point agent_config.webhook_url at any handler that appends payload['extracted_data'] to
surveys.json — that handler is out of scope for this single-file demo.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

ap = argparse.ArgumentParser()
ap.add_argument("phone", help="E.164 recipient")
args = ap.parse_args()

BASE = "https://api.bolna.ai"
HEADERS = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}
NAME = "demo-survey-agent"

SYSTEM_PROMPT = (
    "You are running a 30-second feedback survey for Sarvam Clinic. Ask exactly: "
    "(1) On a scale of 1 to 5 how satisfied were you with your last visit, "
    "(2) what is the single biggest thing we could improve, "
    "(3) would you recommend us yes or no. After all three, thank the caller and "
    "end the call. Replies under one sentence."
)

# WHY: idempotent by name so re-runs reuse the same agent_id.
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
            "agent_welcome_message": "Hi, calling from Sarvam Clinic for a quick 30-second survey.",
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
                                "extraction_details": (
                                    "satisfaction:integer (1-5), improvement:string, "
                                    "would_recommend:string (yes or no)"
                                ),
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
        "user_data": {},
    },
).json()
print(f"execution_id={call.get('id')}")
