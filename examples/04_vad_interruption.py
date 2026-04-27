"""Sarvam voice agent with explicit barge-in / interruption handling.

Agent is asked to speak verbosely so you can interrupt mid-utterance and
observe the multilingual turn detector + Silero VAD cut it off.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY
Run: python examples/04_vad_interruption.py dev
"""
from dotenv import load_dotenv

load_dotenv()

from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    TurnHandlingOptions,
    WorkerOptions,
    cli,
)
from livekit.plugins import sarvam, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

INSTRUCTIONS = (
    "You are Sarvam, a verbose Indian-geography tutor. When asked anything, "
    "recite a long, flowing passage (8-12 sentences) about India's monsoons: "
    "the southwest and northeast cycles, regional rainfall, agricultural impact, "
    "and cultural significance. Keep talking until interrupted."
)


async def entrypoint(ctx: JobContext):
    await ctx.connect()

    session = AgentSession(
        stt=sarvam.STT(language="en-IN", model="saarika:v2.5"),
        llm=sarvam.LLM(model="sarvam-m"),
        tts=sarvam.TTS(target_language_code="en-IN", model="bulbul:v2", speaker="anushka"),
        vad=silero.VAD.load(),
        turn_handling=TurnHandlingOptions(
            turn_detection=MultilingualModel(),
            allow_interruptions=True,
            min_interruption_duration=0.5,
            min_interruption_words=1,
            min_endpointing_delay=0.5,
        ),
        preemptive_generation=True,
    )

    await session.start(room=ctx.room, agent=Agent(instructions=INSTRUCTIONS))
    await session.generate_reply(
        instructions=(
            "Greet the user, then immediately launch into a long passage about "
            "India's monsoons. Invite them to interrupt you any time."
        )
    )


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
