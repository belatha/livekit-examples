"""Inbound dynamic dispatch: respond to Vapi assistant-request with a per-call assistant.

Env: VAPI_API_KEY, NURSE_PHONE
Run: uvicorn 12_inbound_call:app --port 8012  (or python this file); ngrok http 8012
NOTE (LiveKit-vs-Vapi): LiveKit dispatches via SIP trunks + agent workers; Vapi POSTs
assistant-request to your serverUrl and you reply within ~7s with a transient assistant.
Set the phone number's serverUrl: PATCH /phone-number/{id} {"serverUrl":"https://<ngrok>/assistant-request"}.
"""
import os
import sys
import requests  # noqa: F401  (kept for parity; PATCH the phone number out-of-band)
from dotenv import load_dotenv; load_dotenv()
from fastapi import FastAPI, Request
import uvicorn

app = FastAPI()
NURSE_PHONE = os.environ["NURSE_PHONE"]

BASE_PROMPT = (
    "You are the front-desk receptionist at Sarvam Clinic. Greet warmly, "
    "can book/reschedule appointments, answer hours (Mon-Sat 9am-6pm) and "
    "location (MG Road, Bangalore), or transfer to nurse for medical "
    "questions. Reply <=2 sentences."
)


@app.post("/assistant-request")
async def assistant_request(req: Request):
    msg = (await req.json())["message"]
    # Inject caller phone so the model can personalize / look up records later
    phone = msg["call"]["customer"]["number"]
    system = BASE_PROMPT + f" You are speaking with caller {phone}."
    tools_url = str(req.url).rsplit("/", 1)[0] + "/tools"
    assistant = {
        "name": "Sarvam Clinic Receptionist",
        "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "en"},
        "model": {
            "provider": "openai", "model": "gpt-4o-mini",
            "messages": [{"role": "system", "content": system}],
            "tools": [
                {"type": "transferCall",
                 "destinations": [{"type": "number", "number": NURSE_PHONE,
                                   "message": "Transferring you to our nurse."}]},
                {"type": "function",
                 "function": {
                     "name": "book_appointment",
                     "description": "Book an appointment slot for the caller.",
                     "parameters": {"type": "object", "properties": {
                         "date": {"type": "string"},
                         "time": {"type": "string"},
                         "reason": {"type": "string"},
                     }, "required": ["date", "time", "reason"]},
                 },
                 "server": {"url": tools_url}},
            ],
        },
        "voice": {"provider": "11labs", "voiceId": "Burt"},
    }
    return {"assistant": assistant}


@app.post("/tools")
async def tools(req: Request):
    msg = (await req.json())["message"]
    results = []
    for tc in msg.get("toolCallList", []):
        args = tc["function"]["arguments"]
        # Real impl would hit a clinic scheduling API here
        print(f"[book_appointment] {args}", file=sys.stderr)
        results.append({
            "toolCallId": tc["id"],
            "result": f"Confirmed for {args['date']} at {args['time']}.",
        })
    return {"results": results}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8012)
