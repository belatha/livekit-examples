"""Bolna agent tuned for interruption handling and VAD-style turn taking.

Env: BOLNA_API_KEY
Run: python 04_vad_interruption.py

NOTE: LiveKit exposes VAD as a plugin you tune in code; Bolna instead exposes
turn-taking knobs in `task_config` (incremental_delay, interruption_backoff_period,
backchanneling, voicemail_detection). We bake aggressive values for low-latency
interruption demos.
"""
import os

import requests
from dotenv import load_dotenv

load_dotenv()

BASE = "https://api.bolna.ai"
HEADERS = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}
NAME = "demo-vad-interruption"

# WHY: tight task_config = snappier endpointing + backchannels + voicemail detection.
TASK_CONFIG = {
    "hangup_after_silence": 30.0,
    "incremental_delay": 80,
    "interruption_backoff_period": 100,
    "ambient_noise": False,
    "backchanneling": True,
    "backchanneling_start_delay": 5,
    "voicemail_detection": True,
    "optimize_latency": True,
}

# WHY: idempotent create — reuse on re-runs so the agent_id stays stable.
existing = requests.get(f"{BASE}/v2/agent/all", headers=HEADERS).json()
match = next((a for a in existing if a.get("agent_name") == NAME), None)
if match:
    print(f"found existing agent_id={match['agent_id']}")
else:
    body = {
        "agent_config": {
            "agent_name": NAME,
            "agent_type": "other",
            "agent_welcome_message": "Hi! Ask me about India's monsoons — feel free to interrupt.",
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
                    "llm_agent": {"provider": "openai", "model": "gpt-4o-mini", "temperature": 0.4},
                },
                "task_config": TASK_CONFIG,
            }],
        },
        "agent_prompts": {
            "task_1": {
                "system_prompt": (
                    "You are a chatty assistant. When asked, recite a long descriptive "
                    "paragraph about India's monsoons so the user can interrupt mid-sentence; "
                    "yield gracefully when interrupted."
                )
            }
        },
    }
    created = requests.post(f"{BASE}/v2/agent", headers=HEADERS, json=body).json()
    print(f"created agent_id={created.get('agent_id')}")
