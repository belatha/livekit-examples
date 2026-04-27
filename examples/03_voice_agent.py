"""Minimal Sarvam voice agent: STT -> LLM -> TTS over LiveKit.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY
Run: python examples/03_voice_agent.py dev
"""
from dotenv import load_dotenv

load_dotenv()

from livekit.agents import Agent, AgentSession, JobContext, WorkerOptions, cli
from livekit.plugins import sarvam, silero

INSTRUCTIONS = (
    "You are Sarvam, a helpful bilingual (English/Hindi) voice assistant. "
    "Keep replies under 2 sentences."
)


async def entrypoint(ctx: JobContext):
    await ctx.connect()

    session = AgentSession(
        stt=sarvam.STT(language="en-IN", model="saarika:v2.5"),
        llm=sarvam.LLM(model="sarvam-m"),
        tts=sarvam.TTS(target_language_code="en-IN", model="bulbul:v2", speaker="anushka"),
        vad=silero.VAD.load(),
    )

    await session.start(room=ctx.room, agent=Agent(instructions=INSTRUCTIONS))
    await session.generate_reply(
        instructions="Greet the user warmly in English and ask how you can help today."
    )


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
