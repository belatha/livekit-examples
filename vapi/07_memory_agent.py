"""Vapi memory agent: per-caller summaries injected via assistantOverrides.

Env: VAPI_API_KEY, VAPI_ASSISTANT_ID
Run: uvicorn vapi.07_memory_agent:app --port 8002  (or just `python vapi/07_memory_agent.py`)
NOTE: LiveKit example 07 keeps facts in @function_tool calls during a single
session. Vapi has no native cross-call memory, so we bridge it with a webhook:
capture `end-of-call-report`, persist a summary keyed by phone, then on the
next /place_call inject it via `assistantOverrides.variableValues`. The bound
assistant MUST reference {{previous_summary}} and {{caller_name}} in its system
prompt for Vapi to interpolate them.
"""
import json
import os
from pathlib import Path

import requests
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request

load_dotenv()

api_key = os.environ["VAPI_API_KEY"]
assistant_id = os.environ["VAPI_ASSISTANT_ID"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"

MEM_PATH = Path("vapi_memory.json")
app = FastAPI()


def _load() -> dict:
    return json.loads(MEM_PATH.read_text()) if MEM_PATH.exists() else {}


def _save(data: dict) -> None:
    MEM_PATH.write_text(json.dumps(data, indent=2))


@app.post("/place_call")
async def place_call(req: Request):
    body = await req.json()
    phone, name = body["phone"], body["name"]
    mem = _load().get(phone, {})

    payload = {
        "assistantId": assistant_id,
        "customer": {"number": phone},
        # WHY: variableValues are interpolated into {{tokens}} in the assistant's prompt.
        "assistantOverrides": {
            "variableValues": {
                "caller_name": mem.get("name", name),
                "previous_summary": mem.get("summary", ""),
            },
        },
    }
    r = requests.post(f"{base}/call/phone", headers=headers, json=payload)
    r.raise_for_status()
    return r.json()


@app.post("/webhook")
async def webhook(req: Request):
    msg = (await req.json()).get("message", {})
    if msg.get("type") != "end-of-call-report":
        return {"ok": True}

    phone = msg.get("customer", {}).get("number")
    # WHY: prefer Vapi's own summary field; fall back to last 200 chars of transcript.
    transcript = msg.get("transcript") or ""
    summary = msg.get("summary") or transcript[-200:]  # FIXME: replace with real LLM summary in prod.

    data = _load()
    prev = data.get(phone, {})
    data[phone] = {"name": prev.get("name", ""), "summary": summary}
    _save(data)
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
