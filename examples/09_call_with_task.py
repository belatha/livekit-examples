"""Goal-oriented voice agent: confirms tomorrow's 4pm appointment over a SIP call.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY
Run: python examples/09_call_with_task.py dev
Pair with examples/08_outbound_call.py — this worker is auto-dispatched into the room.
"""
from dotenv import load_dotenv

load_dotenv()

import asyncio
import sys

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
    "You are calling on behalf of Dr. Patel's clinic to confirm tomorrow's 4pm "
    "appointment. Greet the patient, confirm their name, then ask if 4pm tomorrow "
    "still works. If yes, say 'Confirmed'. If no, offer 11am or 2pm instead. "
    "Once you have a clear outcome, call the report_outcome tool with status one of "
    "'confirmed' | 'rescheduled' | 'declined' and a one-line note. Then say goodbye "
    "politely. Keep every reply under two sentences."
)

GREETING = (
    "Greet the patient warmly, identify yourself as calling from Dr. Patel's clinic, "
    "and ask to confirm their name."
)


@function_tool
async def report_outcome(ctx: RunContext, status: str, note: str) -> str:
    # stderr so the human operator sees the result even when stdout is piped.
    print(f"[OUTCOME] status={status} note={note}", file=sys.stderr, flush=True)

    async def _wrap_up():
        await ctx.session.say("Thank you, have a great day. Goodbye!")
        # Give TTS time to flush before tearing the session down.
        await asyncio.sleep(2)
        await ctx.session.aclose()

    asyncio.create_task(_wrap_up())
    return "Outcome reported."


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
        agent=Agent(instructions=INSTRUCTIONS, tools=[report_outcome]),
    )
    await session.generate_reply(instructions=GREETING)


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
