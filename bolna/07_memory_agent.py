"""Cross-call memory for a Bolna agent via post-call webhook re-injection.

Env: BOLNA_API_KEY, BOLNA_AGENT_ID, BOLNA_FROM_NUMBER
Run: uvicorn 07_memory_agent:app --port 8004   (or just `python 07_memory_agent.py`)

NOTE: LiveKit agents can hold memory in-process across a session. Bolna has no native
cross-call memory: we persist the post-call summary to bolna_memory.json keyed by phone
and re-inject it as user_data on the next /call. The agent's system prompt MUST reference
{caller_name} and {previous_summary} for Bolna to interpolate them. Bolna's hosted
webhook fires post-call only.
"""
import json
import os
import pathlib

import requests
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()

app = FastAPI()
STORE = pathlib.Path("bolna_memory.json")
HEADERS = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}


def _load() -> dict:
    # WHY: tiny JSON-on-disk store keeps the example single-file and dependency-free.
    return json.loads(STORE.read_text()) if STORE.exists() else {}


def _save(data: dict) -> None:
    STORE.write_text(json.dumps(data, indent=2))


@app.post("/place_call")
def place_call(body: dict):
    phone = body["phone"]
    name = body.get("name", "")
    memory = _load()
    stored = memory.get(phone, {})
    payload = {
        "agent_id": os.environ["BOLNA_AGENT_ID"],
        "recipient_phone_number": phone,
        "from_phone_number": os.environ["BOLNA_FROM_NUMBER"],
        # WHY: Bolna interpolates user_data keys as {key} placeholders inside the agent's
        # system prompt — this is how we "remember" the caller across calls.
        "user_data": {
            "caller_name": name or stored.get("name", "there"),
            "previous_summary": stored.get("summary", ""),
        },
    }
    resp = requests.post("https://api.bolna.ai/call", headers=HEADERS, json=payload)
    return resp.json()


@app.post("/webhook")
def webhook(body: dict):
    # WHY: Bolna's post-call webhook delivers transcript+summary; we key memory by the
    # callee number (telephony_data.to_number) so the next /place_call finds it.
    tel = body.get("telephony_data", {}) or {}
    phone = tel.get("to_number") or body.get("to_number")
    summary = body.get("summary", "")
    extracted = body.get("extracted_data", {}) or {}
    memory = _load()
    memory[phone] = {
        "name": extracted.get("caller_name") or memory.get(phone, {}).get("name", ""),
        "summary": summary,
    }
    _save(memory)
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
