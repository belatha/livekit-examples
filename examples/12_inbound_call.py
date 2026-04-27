"""Inbound SIP receptionist for Sarvam Clinic: bilingual (en/hi) front-desk agent.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY
Run: python examples/12_inbound_call.py dev
One-time LiveKit setup (dashboard or CLI):
  1) Inbound trunk:  lk sip inbound create --numbers +1...
  2) Dispatch rule that targets this worker by agent_name:
     {"trunk_ids":[...], "rule":{"dispatchRuleIndividual":{"roomPrefix":"inbound-"}},
      "room_config":{"agents":[{"agent_name":"inbound-receptionist"}]}}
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


async def entrypoint(ctx: JobContext):
    await ctx.connect()
    # Block until SIP carrier dials in; attributes are only populated after join.
    participant = await ctx.wait_for_participant()
    phone = participant.attributes.get("sip.phoneNumber", "unknown")
    caller_name = participant.attributes.get("sip.callerName", "")

    @function_tool
    async def book_appointment(ctx: RunContext, date: str, time: str, reason: str) -> str:
        """Book an appointment slot for the caller.

        Args:
            date: ISO date like '2026-05-03'.
            time: Local time like '15:30'.
            reason: Short reason for visit.
        """
        print(
            f"[BOOKING] phone={phone} date={date} time={time} reason={reason}",
            file=sys.stderr,
            flush=True,
        )
        return f"Confirmed for {date} at {time}."

    @function_tool
    async def transfer_to_nurse(ctx: RunContext, reason: str) -> str:
        """Hand the call off to a human nurse for medical questions.

        Args:
            reason: Why the caller needs a nurse.
        """
        print(f"[TRANSFER] phone={phone} reason={reason}", file=sys.stderr, flush=True)
        await ctx.session.say("Transferring you now, please hold.")

        async def _close():
            # Let the goodbye TTS flush before tearing down the session.
            await asyncio.sleep(2)
            await ctx.session.aclose()

        asyncio.create_task(_close())
        return "Transfer initiated."

    instructions = (
        f"You are the front-desk receptionist at Sarvam Clinic. You are speaking with "
        f"caller {phone}"
        + (f" (name: {caller_name})" if caller_name else "")
        + ". Greet the caller by name if known. You are bilingual in English and Hindi; "
        "match the caller's language. You can: book or reschedule appointments via "
        "book_appointment, answer questions about clinic hours (Mon-Sat 9am-6pm) and "
        "location (MG Road, Bangalore), and use transfer_to_nurse for medical questions. "
        "Keep replies under 2 sentences."
    )

    session = AgentSession(
        stt=sarvam.STT(language="en-IN"),
        llm=sarvam.LLM(model="sarvam-m"),
        tts=sarvam.TTS(target_language_code="en-IN", speaker="anushka"),
        vad=silero.VAD.load(),
    )
    await session.start(
        room=ctx.room,
        agent=Agent(instructions=instructions, tools=[book_appointment, transfer_to_nurse]),
    )
    await session.generate_reply(
        instructions=f"Greet caller from {phone} warmly and ask how you can help."
    )


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, agent_name="inbound-receptionist"))
