"""Idempotently create a Bolna voice agent (Sarvam STT + Sarvam TTS + GPT-4o-mini).

Env: BOLNA_API_KEY
Run: python 03_voice_agent.py --name demo-voice-agent

NOTE: LiveKit agents are long-running Python processes; Bolna agents are
server-side configs identified by agent_id. We POST once and reuse via
GET /v2/agent/all on subsequent runs.
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("--name", default="demo-voice-agent")
args = parser.parse_args()

BASE = "https://api.bolna.ai"
HEADERS = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}

# WHY: search-by-name first so re-runs are idempotent and don't pile up duplicates.
existing = requests.get(f"{BASE}/v2/agent/all", headers=HEADERS).json()
match = next((a for a in existing if a.get("agent_name") == args.name), None)
if match:
    print(f"found existing agent_id={match['agent_id']}")
else:
    body = {
        "agent_config": {
            "agent_name": args.name,
            "agent_type": "other",
            "agent_welcome_message": "Hi, this is Sarvam-on-Bolna. How can I help today?",
            "webhook_url": "",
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
                            "voice": "anushka",
                            "model": "bulbul:v2",
                            "target_language_code": "en-IN",
                        },
                    },
                    "llm_agent": {"provider": "openai", "model": "gpt-4o-mini", "temperature": 0.2},
                },
                "task_config": {},
            }],
        },
        "agent_prompts": {
            "task_1": {
                "system_prompt": (
                    "You are Sarvam-on-Bolna, a helpful bilingual (English/Hindi) "
                    "voice assistant. Keep replies under 2 sentences."
                )
            }
        },
    }
    created = requests.post(f"{BASE}/v2/agent", headers=HEADERS, json=body).json()
    print(f"created agent_id={created.get('agent_id')}")
