"""Outbound SIP dialer: places a call via LiveKit and drops the callee into a room.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SIP_OUTBOUND_TRUNK_ID
Run: python examples/08_outbound_call.py +14155551234 [--room my-room]
Note: run examples/09_call_with_task.py as a worker on the same project so an
agent is auto-dispatched into the room and actually talks to the callee.
"""
from dotenv import load_dotenv

load_dotenv()

import argparse
import asyncio
import os
import time

from livekit import api
from livekit.protocol.sip import CreateSIPParticipantRequest


async def dial(phone: str, room: str) -> None:
    lk = api.LiveKitAPI()
    try:
        print(f"Calling {phone} into room {room}...")
        try:
            p = await lk.sip.create_sip_participant(
                CreateSIPParticipantRequest(
                    sip_trunk_id=os.environ["SIP_OUTBOUND_TRUNK_ID"],
                    sip_call_to=phone,
                    room_name=room,
                    participant_identity="sip-callee",
                    participant_name="Callee",
                    wait_until_answered=True,
                )
            )
            print(f"Connected: {p.participant_id}")
        except api.TwirpError as e:
            # Twirp surfaces SIP errors (busy, no-answer, trunk misconfig) as RPC errors.
            print(f"Call failed: {e.message} (code={e.code})")
    finally:
        await lk.aclose()


def main() -> None:
    ap = argparse.ArgumentParser(description="Place a LiveKit SIP outbound call.")
    ap.add_argument("phone", help="E.164 phone number, e.g. +14155551234")
    ap.add_argument("--room", default=f"outbound-{int(time.time())}")
    args = ap.parse_args()
    asyncio.run(dial(args.phone, args.room))


if __name__ == "__main__":
    main()
