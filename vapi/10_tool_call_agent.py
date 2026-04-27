"""Vapi custom-tools demo: bootstraps an assistant with 3 tools and serves the webhook.

Env: VAPI_API_KEY, VAPI_TOOLS_PUBLIC_URL (public base URL where /tools is reachable)
Run: python vapi/10_tool_call_agent.py --bootstrap   # create/reuse assistant, then serve
     python vapi/10_tool_call_agent.py               # just serve the webhook
NOTE: LiveKit's 10 runs tools in-process inside the agent worker. With Vapi the
LLM lives in their cloud and POSTs `tool-calls` events to this FastAPI app; we
reply with `{"results":[{"toolCallId","result"}]}` over plain HTTP.
"""
import argparse
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request

load_dotenv()

api_key = os.environ["VAPI_API_KEY"]
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
base = "https://api.vapi.ai"
public_url = os.environ.get("VAPI_TOOLS_PUBLIC_URL", "http://localhost:8003")
TOOLS_URL = f"{public_url.rstrip('/')}/tools"

_SAFE_EXPR = re.compile(r"^[0-9+\-*/.()\s]+$")
app = FastAPI()


def _get_time(timezone: str = "Asia/Kolkata") -> str:
    return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M:%S ") + timezone


def _get_weather(city: str) -> str:
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
    ).json()
    results = geo.get("results") or []
    if not results:
        return f"Could not find city '{city}'."
    lat, lon, name = results[0]["latitude"], results[0]["longitude"], results[0]["name"]
    fc = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={"latitude": lat, "longitude": lon, "current": "temperature_2m,weather_code"},
    ).json()
    cur = fc.get("current", {})
    return f"{name}: {cur.get('temperature_2m')}C, code {cur.get('weather_code')}"


def _calculator(expression: str) -> str:
    if not _SAFE_EXPR.match(expression):
        return "Invalid expression."
    # WHY: regex-allowlisted input + zeroed builtins/locals blocks arbitrary code.
    return str(eval(expression, {"__builtins__": {}}, {}))


DISPATCH = {"get_time": _get_time, "get_weather": _get_weather, "calculator": _calculator}


@app.post("/tools")
async def tools(req: Request):
    payload = await req.json()
    msg = payload.get("message", {})
    if msg.get("type") != "tool-calls":
        return {"results": []}
    results = []
    for call in msg.get("toolCallList", []):
        fn = call["function"]
        out = DISPATCH[fn["name"]](**(fn.get("arguments") or {}))
        results.append({"toolCallId": call["id"], "result": str(out)})
    return {"results": results}


def bootstrap_assistant() -> str:
    name = "vapi-tools-demo"
    existing = requests.get(f"{base}/assistant?limit=100", headers=headers).json()
    match = next((a for a in existing if a.get("name") == name), None)
    if match:
        print(f"Reusing assistant: {match['id']}")
        return match["id"]

    def fn(n, desc, props, required):
        return {
            "type": "function",
            "function": {"name": n, "description": desc,
                         "parameters": {"type": "object", "properties": props, "required": required}},
            "server": {"url": TOOLS_URL},
            "async": False,
        }

    body = {
        "name": name,
        "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "en"},
        "voice": {"provider": "11labs", "voiceId": "Burt"},
        "model": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "messages": [{"role": "system", "content": (
                "You are a helpful assistant with three tools (get_time, get_weather, "
                "calculator). Always call a tool rather than guess."
            )}],
            "tools": [
                fn("get_time", "Current time in an IANA timezone.",
                   {"timezone": {"type": "string", "default": "Asia/Kolkata"}}, []),
                fn("get_weather", "Current weather for a city.",
                   {"city": {"type": "string"}}, ["city"]),
                fn("calculator", "Evaluate a basic arithmetic expression.",
                   {"expression": {"type": "string"}}, ["expression"]),
            ],
        },
    }
    r = requests.post(f"{base}/assistant", headers=headers, json=body)
    r.raise_for_status()
    aid = r.json()["id"]
    print(f"Created assistant: {aid}")
    return aid


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bootstrap", action="store_true", help="create/reuse the demo assistant")
    cli_args = ap.parse_args()
    if cli_args.bootstrap:
        bootstrap_assistant()
    uvicorn.run(app, host="0.0.0.0", port=8003)
