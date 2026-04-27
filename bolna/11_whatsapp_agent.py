"""WhatsApp <-> Sarvam bridge via Twilio webhook (Bolna mirror).

Env: BOLNA_API_KEY (unused, documented), SARVAM_API_KEY, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN.
Run: python 11_whatsapp_agent.py
Then: ngrok http 8013 ; set Twilio sandbox webhook to https://<ngrok>/whatsapp

NOTE: Bolna has no native WhatsApp connector and no hosted text-chat REST endpoint.
We use Sarvam (Bolna's primary Indic provider) for text + voice-note handling. For
full Bolna semantics, run the OS `bolna` package locally to get an in-process text
pipeline.
"""
import os
from collections import defaultdict, deque

import requests
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Form, Response
from twilio.twiml.messaging_response import MessagingResponse

load_dotenv()

SARVAM_KEY = os.environ["SARVAM_API_KEY"]
TWILIO_SID = os.environ["TWILIO_ACCOUNT_SID"]
TWILIO_AUTH = os.environ["TWILIO_AUTH_TOKEN"]

SYSTEM_PROMPT = (
    "You are a helpful WhatsApp assistant. Reply in the same language as the "
    "user, max 2 sentences."
)

app = FastAPI()
# WHY: maxlen=12 keeps the last 6 user+assistant turns per phone number in memory.
history: dict[str, deque] = defaultdict(lambda: deque(maxlen=12))


def sarvam_stt(audio_bytes: bytes, content_type: str) -> str:
    files = {"file": ("voice.ogg", audio_bytes, content_type)}
    data = {"language_code": "unknown", "model": "saarika:v2.5"}
    r = requests.post(
        "https://api.sarvam.ai/speech-to-text",
        headers={"api-subscription-key": SARVAM_KEY},
        files=files, data=data, timeout=60,
    )
    return r.json()["transcript"]


def sarvam_chat(messages: list[dict]) -> str:
    r = requests.post(
        "https://api.sarvam.ai/v1/chat/completions",
        headers={"api-subscription-key": SARVAM_KEY,
                 "Content-Type": "application/json"},
        json={"model": "sarvam-m", "messages": messages},
        timeout=60,
    )
    return r.json()["choices"][0]["message"]["content"].strip()


@app.post("/whatsapp")
async def whatsapp(
    Body: str = Form(""),
    From: str = Form(...),
    MediaUrl0: str | None = Form(None),
    MediaContentType0: str | None = Form(None),
):
    if MediaUrl0 and MediaContentType0 and MediaContentType0.startswith("audio/"):
        # WHY: Twilio media URLs require Basic Auth to download.
        media = requests.get(MediaUrl0, auth=(TWILIO_SID, TWILIO_AUTH), timeout=30)
        user_text = sarvam_stt(media.content, MediaContentType0)
    else:
        user_text = Body or ""

    convo = history[From]
    convo.append({"role": "user", "content": user_text})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *list(convo)]
    reply = sarvam_chat(messages)
    convo.append({"role": "assistant", "content": reply})

    twiml = MessagingResponse()
    twiml.message(reply)
    return Response(content=str(twiml), media_type="application/xml")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8013)
