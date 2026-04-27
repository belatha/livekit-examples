"""Outbound CSAT survey agent: runs a 3-question feedback call for Sarvam Clinic.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY
Run: python examples/13_outbound_survey.py dev
Pair with examples/08_outbound_call.py to dial out and let this worker pick up the room.
"""
from dotenv import load_dotenv

load_dotenv()

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    RunContext,
    WorkerOptions,
    cli,
    function_tool,
)
from livekit.plugins import sarvam, silero

INSTRUCTIONS = (
    "You are a brief, polite survey agent calling on behalf of Sarvam Clinic to "
    "collect feedback about the patient's last visit. Run exactly these three "
    "questions in order: 1) On a scale of 1 to 5, how satisfied were you with "
    "your last visit? 2) What is the single biggest thing we could improve? "
    "3) Would you recommend us to friends or family — yes or no? After each "
    "answer, briefly acknowledge it. Once you have all three, call the "
    "record_survey tool with the structured results, thank the caller, and end "
    "the call. Keep every reply under one sentence."
)

GREETING = (
    "Greet the patient by saying you're calling from Sarvam Clinic for a "
    "30-second feedback survey, then ask question 1."
)

SURVEYS_FILE = Path("surveys.json")


@function_tool
async def record_survey(
    ctx: RunContext,
    satisfaction: int,
    improvement: str,
    would_recommend: bool,
) -> str:
    room = ctx.room.name if ctx.room else "unknown"
    row = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "room": room,
        "satisfaction": satisfaction,
        "improvement": improvement,
        "would_recommend": would_recommend,
    }
    # Read-modify-write keeps this single-file demo dependency-free.
    existing = json.loads(SURVEYS_FILE.read_text()) if SURVEYS_FILE.exists() else []
    existing.append(row)
    SURVEYS_FILE.write_text(json.dumps(existing, indent=2))

    print(f"[SURVEY] {row}", file=sys.stderr, flush=True)

    async def _wrap_up():
        await ctx.session.say("Thank you so much for your time. Goodbye!")
        # Give TTS time to flush before tearing the session down.
        await asyncio.sleep(2)
        await ctx.session.aclose()

    asyncio.create_task(_wrap_up())
    return "Survey recorded."


async def entrypoint(ctx: JobContext):
    await ctx.connect()

    session = AgentSession(
        stt=sarvam.STT(language="en-IN"),
        llm=sarvam.LLM(model="sarvam-m"),
        tts=sarvam.TTS(target_language_code="en-IN", speaker="anushka"),
        vad=silero.VAD.load(),
    )

    await session.start(
        room=ctx.room,
        agent=Agent(instructions=INSTRUCTIONS, tools=[record_survey]),
    )
    await session.generate_reply(instructions=GREETING)


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, agent_name="outbound-survey"))
