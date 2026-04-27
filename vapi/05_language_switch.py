"""Vapi bilingual receptionist via two assistants + transferCall.

Env: VAPI_API_KEY
Run: python vapi/05_language_switch.py
NOTE: Vapi can't atomically swap voice/transcriber providers mid-call (LiveKit
example 05 hot-swaps Sarvam STT/TTS in place). The idiomatic Vapi pattern is to
build sister assistants per language and bounce between them with the built-in
`transferCall` tool. This script provisions both, idempotently by name.
"""
import os

import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ["VAPI_API_KEY"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"

# WHY: idempotency — list once, reuse both by name on re-runs.
existing = requests.get(f"{base}/assistant?limit=100", headers=headers)
existing.raise_for_status()
by_name = {a.get("name"): a for a in existing.json()}


def upsert(name: str, body: dict) -> str:
    if name in by_name:
        print(f"Reusing {name}: {by_name[name]['id']}")
        return by_name[name]["id"]
    body["name"] = name
    r = requests.post(f"{base}/assistant", headers=headers, json=body)
    r.raise_for_status()
    aid = r.json()["id"]
    print(f"Created {name}: {aid}")
    return aid


# WHY: Hindi must exist first so the English assistant can target it in transferCall.
hindi_id = upsert("hindi-receptionist", {
    "firstMessage": "Namaste! Main aapki kaise madad kar sakta hoon?",
    "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "hi"},
    "voice": {"provider": "11labs", "voiceId": "burt", "model": "eleven_multilingual_v2"},
    "model": {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "messages": [{"role": "system", "content": (
            "Aap ek Hindi receptionist hain. Agar caller English mein switch karne "
            "ko kahe, transferCall tool ka istemal karke English assistant par bhej dein."
        )}],
    },
})

english_id = upsert("english-receptionist", {
    "firstMessage": "Hi! I'm your English receptionist. How can I help?",
    "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "en"},
    "voice": {"provider": "11labs", "voiceId": "burt"},
    "model": {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "messages": [{"role": "system", "content": (
            "You are a friendly English assistant. If the caller asks to switch to "
            f"Hindi, call transferCall to assistant {hindi_id}."
        )}],
        # WHY: transferCall is a default Vapi tool; destinations live on the tool itself.
        "tools": [{
            "type": "transferCall",
            "destinations": [{"type": "assistant", "assistantId": hindi_id}],
        }],
    },
})

# WHY: patch English-already-existing case so destinations stay current.
requests.patch(f"{base}/assistant/{english_id}", headers=headers, json={
    "model": {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "tools": [{
            "type": "transferCall",
            "destinations": [{"type": "assistant", "assistantId": hindi_id}],
        }],
    },
}).raise_for_status()

print(f"\nEnglish: {english_id}\nHindi:   {hindi_id}")
print("Test: bind English id to an inbound number, or web-call it; ask 'switch to Hindi'.")
