"""Multilingual voice agent (English + Hindi + Telugu + Tamil + Kannada) via Bolna + Sarvam.

Env: BOLNA_API_KEY, BOLNA_LANG_SWITCH_URL (only with --switch-via-tool)
Run: python 05_language_switch.py [--switch-via-tool]

NOTE: LiveKit examples typically swap TTS/STT plugins per language at runtime. Bolna's
idiom is different: configure transcriber language="unknown" + Sarvam bulbul:v2 once and
the model auto-detects per turn. The synthesizer's target_language_code is just a default;
Bolna re-routes per turn when the transcriber language is "unknown".
"""
import argparse
import os

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("--switch-via-tool", action="store_true")
args = parser.parse_args()

prompt = (
    "You are Sarvam, a multilingual Indian voice assistant. Reply in the SAME language "
    "the user spoke. Supported: English, Hindi, Telugu, Tamil, Kannada. "
    "Keep replies under 2 sentences."
)

agent_config = {
    "agent_name": "demo-multilingual",
    "agent_type": "other",
    "agent_welcome_message": "Hello! Speak to me in any Indian language.",
    "tasks": [
        {
            "task_type": "conversation",
            "tools_config": {
                # WHY: language="unknown" tells Sarvam to detect per turn; bulbul:v2 then
                # renders TTS in that detected language regardless of target_language_code.
                "transcriber": {
                    "provider": "sarvam",
                    "model": "saarika:v2.5",
                    "language": "unknown",
                    "stream": True,
                    "endpointing": 400,
                },
                "synthesizer": {
                    "provider": "sarvam",
                    "stream": True,
                    "audio_format": "wav",
                    "provider_config": {
                        "voice": "anushka",
                        "model": "bulbul:v2",
                        "target_language_code": "en-IN",
                    },
                },
                "llm_agent": {
                    "llm_config": {
                        "provider": "openai",
                        "model": "gpt-4o-mini",
                        "max_tokens": 150,
                    }
                },
            },
            "task_config": {"hangup_after_silence": 30},
        }
    ],
}

if args.switch_via_tool:
    # WHY: optional explicit language-switch tool. The handler URL is out-of-scope here;
    # in production it would PATCH /v2/agent/{id} to update synthesizer.target_language_code.
    prompt += (
        " If the user explicitly asks to change language, call switch_language with "
        "the BCP-47 code (en-IN, hi-IN, te-IN, ta-IN, kn-IN)."
    )
    agent_config["tasks"][0]["tools_config"]["api_tools"] = {
        "tools": [
            {
                "name": "switch_language",
                "description": "Switch the synthesizer language to a BCP-47 code.",
                "parameters": {
                    "type": "object",
                    "properties": {"language": {"type": "string"}},
                    "required": ["language"],
                },
            }
        ],
        "tools_params": {
            "switch_language": {
                "url": os.environ["BOLNA_LANG_SWITCH_URL"],
                "method": "POST",
                "param": {"language": "%(language)s"},
            }
        },
    }

agent_config["tasks"][0]["tools_config"]["llm_agent"]["llm_config"]["system_prompt"] = prompt

resp = requests.post(
    "https://api.bolna.ai/v2/agent",
    headers={"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"},
    json=agent_config,
)
agent_id = resp.json()["agent_id"]
print("agent_id:", agent_id)
