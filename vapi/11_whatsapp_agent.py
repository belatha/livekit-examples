"""WhatsApp agent: Twilio webhook -> Vapi /chat (text), Deepgram STT for voice notes.

Env: VAPI_API_KEY, VAPI_ASSISTANT_ID, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, DEEPGRAM_API_KEY
Run: python vapi/11_whatsapp_agent.py  (then ngrok http 8011, point Twilio sandbox webhook)
NOTE (LiveKit-vs-Vapi): Vapi has no native WhatsApp channel and no standalone STT,
so we bridge: Twilio inbound WhatsApp -> (optional Deepgram STT for audio) -> Vapi /chat.
previousChatId chains turns so the assistant has context across messages per sender.
"""
import os
import requests
from dotenv import load_dotenv; load_dotenv()
from fastapi import FastAPI, Form
from fastapi.responses import Response
from twilio.twiml.messaging_response import MessagingResponse
import uvicorn

app = FastAPI()
chats: dict[str, str] = {}  # From -> previousChatId, keeps per-user thread context

VAPI_KEY = os.environ["VAPI_API_KEY"]
ASSISTANT_ID = os.environ["VAPI_ASSISTANT_ID"]
TWILIO_SID = os.environ["TWILIO_ACCOUNT_SID"]
TWILIO_TOK = os.environ["TWILIO_AUTH_TOKEN"]
DG_KEY = os.environ["DEEPGRAM_API_KEY"]


def transcribe(url: str, content_type: str) -> str:
    # Twilio media URLs require Basic Auth with account SID/token
    audio = requests.get(url, auth=(TWILIO_SID, TWILIO_TOK)).content
    r = requests.post(
        "https://api.deepgram.com/v1/listen?model=nova-3&language=en",
        headers={"Authorization": f"Token {DG_KEY}", "Content-Type": content_type},
        data=audio,
    )
    return r.json()["results"]["channels"][0]["alternatives"][0]["transcript"]


def chat(sender: str, text: str) -> str:
    body = {"assistantId": ASSISTANT_ID, "input": text}
    # previousChatId threads the conversation server-side on Vapi
    if prev := chats.get(sender):
        body["previousChatId"] = prev
    r = requests.post(
        "https://api.vapi.ai/chat",
        headers={"Authorization": f"Bearer {VAPI_KEY}"},
        json=body,
    ).json()
    chats[sender] = r["id"]
    return r["output"][0]["content"]


@app.post("/whatsapp")
def whatsapp(
    Body: str = Form(""),
    From: str = Form(...),
    MediaUrl0: str = Form(None),
    MediaContentType0: str = Form(None),
):
    # Voice notes arrive as media; transcribe first, then treat as text
    text = transcribe(MediaUrl0, MediaContentType0) if MediaUrl0 else Body
    reply = chat(From, text)
    twiml = MessagingResponse()
    twiml.message(reply)
    return Response(content=str(twiml), media_type="application/xml")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8011)
