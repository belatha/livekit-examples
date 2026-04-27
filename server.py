"""FastAPI control plane: token minting + outbound SIP dial.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SIP_OUTBOUND_TRUNK_ID.
Run: uvicorn server:app --reload --port 8000
Endpoints: GET /health, POST /token, POST /call
"""
import asyncio
import os
from datetime import timedelta

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from livekit import api
from pydantic import BaseModel

load_dotenv()

LIVEKIT_URL = os.environ["LIVEKIT_URL"]
SIP_TRUNK_ID = os.getenv("SIP_OUTBOUND_TRUNK_ID", "")

app = FastAPI()


class TokenReq(BaseModel):
    room: str
    identity: str


class CallReq(BaseModel):
    phone: str
    room: str


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/token")
async def token(req: TokenReq):
    jwt = (
        api.AccessToken()
        .with_identity(req.identity)
        .with_name(req.identity)
        .with_grants(api.VideoGrants(
            room_join=True, room=req.room,
            can_publish=True, can_subscribe=True,
        ))
        .with_ttl(timedelta(hours=1))
        .to_jwt()
    )
    return {"token": jwt, "url": LIVEKIT_URL}


async def _dial(phone: str, room: str):
    lk = api.LiveKitAPI()
    try:
        await lk.sip.create_sip_participant(api.CreateSIPParticipantRequest(
            sip_trunk_id=SIP_TRUNK_ID,
            sip_call_to=phone,
            room_name=room,
            participant_identity=f"sip_{phone}",
            participant_name=phone,
        ))
    finally:
        await lk.aclose()


@app.post("/call")
async def call(req: CallReq):
    # Fire-and-forget: don't block the HTTP response on call setup.
    asyncio.create_task(_dial(req.phone, req.room))
    return {"room": req.room, "status": "dialing"}


if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
