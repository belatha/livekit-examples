"""FastAPI app exposing 3 live tool endpoints + idempotent Bolna agent that calls them.

Env: BOLNA_API_KEY, BOLNA_TOOL_WEBHOOK_URL (public base url for this app, e.g. ngrok)
Run: python 10_tool_call_agent.py --bootstrap   (creates agent, then serves on :8005)

NOTE: in LiveKit's 10, tools are Python @function_tool methods invoked in-process. In
Bolna, tool calls are HTTP webhooks — Bolna POSTs/GETs the URL templated with LLM args
and feeds the JSON `result` back into the conversation. Hence FastAPI here.
"""
import argparse
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

load_dotenv()

BASE_API = "https://api.bolna.ai"
HEADERS = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}
PUBLIC = os.environ["BOLNA_TOOL_WEBHOOK_URL"].rstrip("/")  # public base hosting THIS FastAPI app
NAME = "demo-tools-agent"
_SAFE_EXPR = re.compile(r"^[0-9+\-*/.()\s]+$")

app = FastAPI()


@app.get("/tools/get_time/{timezone:path}")
def get_time(timezone: str):
    now = datetime.now(ZoneInfo(timezone))
    return {"result": now.strftime("%Y-%m-%d %H:%M:%S ") + timezone}


@app.get("/tools/get_weather/{city}")
def get_weather(city: str):
    geo = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1").json()
    results = geo.get("results") or []
    if not results:
        return {"result": f"Could not find city '{city}'."}
    lat, lon, name = results[0]["latitude"], results[0]["longitude"], results[0]["name"]
    fc = requests.get(
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,weather_code"
    ).json()
    cur = fc.get("current", {})
    return {"result": f"{name}: {cur.get('temperature_2m')}C, code {cur.get('weather_code')}"}


class CalcBody(BaseModel):
    expression: str


@app.post("/tools/calculator")
def calculator(body: CalcBody):
    if not _SAFE_EXPR.match(body.expression):
        return {"result": "Invalid expression."}
    # WHY: restricted globals/locals prevents access to builtins/names — eval-safe-ish.
    return {"result": str(eval(body.expression, {"__builtins__": {}}, {}))}


def bootstrap_agent() -> str:
    existing = requests.get(f"{BASE_API}/v2/agent/all", headers=HEADERS).json()
    match = next((a for a in existing if a.get("agent_name") == NAME), None)
    if match:
        return match["agent_id"]
    def fn(name, desc, prop):
        return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": {prop: {"type": "string"}}, "required": [prop]}}}
    tools = [fn("get_time", "Current time in IANA tz", "timezone"),
             fn("get_weather", "Current weather for a city", "city"),
             fn("calculator", "Evaluate arithmetic", "expression")]
    tools_params = {
        "get_time": {"url": f"{PUBLIC}/tools/get_time/{{timezone}}", "method": "GET"},
        "get_weather": {"url": f"{PUBLIC}/tools/get_weather/{{city}}", "method": "GET"},
        # WHY: expression may contain +-*/() — POST JSON avoids URL-escaping headaches.
        "calculator": {"url": f"{PUBLIC}/tools/calculator", "method": "POST",
                       "param": '{"expression":"{expression}"}'},
    }
    task = {"task_type": "conversation", "tools_config": {
        "transcriber": {"provider": "sarvam", "model": "saarika:v2.5", "language": "en"},
        "synthesizer": {"provider": "sarvam", "provider_config":
            {"voice": "anushka", "model": "bulbul:v2", "target_language_code": "en-IN"}},
        "llm_agent": {"provider": "openai", "model": "gpt-4o-mini"},
        "api_tools": {"tools": tools, "tools_params": tools_params}}}
    body = {"agent_config": {"agent_name": NAME, "agent_type": "other",
        "agent_welcome_message": "Hi! I can tell time, weather, and do math.", "tasks": [task]},
        "agent_prompts": {"task_1": {"system_prompt":
            "You are a helpful assistant with three tools. Always call the tool rather than guess."}}}
    return requests.post(f"{BASE_API}/v2/agent", headers=HEADERS, json=body).json()["agent_id"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bootstrap", action="store_true")
    a = ap.parse_args()
    if a.bootstrap:
        print(f"agent_id={bootstrap_agent()}")
    uvicorn.run(app, host="0.0.0.0", port=8005)
