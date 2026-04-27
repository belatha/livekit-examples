"""Sarvam voice agent that hot-swaps STT + TTS language via a function tool.

Starts in English; the LLM calls `switch_language` whenever the user asks
to change languages, retuning both Sarvam STT and TTS in place.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY
Run: python examples/05_language_switch.py dev
"""
from dotenv import load_dotenv

load_dotenv()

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

# Sarvam bulbul:v2 speaker per language. Anushka covers en/hi well.
LANG_TO_SPEAKER = {
    "en-IN": "anushka",
    "hi-IN": "anushka",
    "te-IN": "manisha",
    "ta-IN": "vidya",
    "kn-IN": "arya",
}

CONFIRMATIONS = {
    "en-IN": "Switched to English. How can I help?",
    "hi-IN": "Theek hai, ab main Hindi mein baat karunga.",
    "te-IN": "Sare, ippudu Telugu lo matladuthanu.",
    "ta-IN": "Sari, ippo Tamil-la pesaren.",
    "kn-IN": "Aithu, naanu Kannada-dalli maathaadtheeni.",
}

INSTRUCTIONS = (
    "You are Sarvam, a multilingual Indian voice assistant. You start in English. "
    "Whenever the user asks to switch language (e.g. 'speak Hindi', 'Tamil mein "
    "baat karo'), call the `switch_language` tool with the matching BCP-47 code "
    "(en-IN, hi-IN, te-IN, ta-IN, kn-IN) before replying. Keep replies short."
)


class SarvamAgent(Agent):
    def __init__(self, stt: sarvam.STT, tts: sarvam.TTS):
        super().__init__(instructions=INSTRUCTIONS)
        self._stt = stt
        self._tts = tts

    @function_tool
    async def switch_language(self, ctx: RunContext, language: str) -> str:
        """Switch the agent's STT input and TTS output language mid-call.

        Args:
            language: BCP-47 code, one of en-IN, hi-IN, te-IN, ta-IN, kn-IN.
        """
        if language not in LANG_TO_SPEAKER:
            return f"Unsupported language {language}."
        speaker = LANG_TO_SPEAKER[language]
        self._stt.update_options(language=language)
        self._tts.update_options(target_language_code=language, speaker=speaker)
        return CONFIRMATIONS.get(language, f"Switched to {language}.")


async def entrypoint(ctx: JobContext):
    await ctx.connect()
    stt = sarvam.STT(language="en-IN", model="saarika:v2.5")
    tts = sarvam.TTS(target_language_code="en-IN", model="bulbul:v2", speaker="anushka")

    session = AgentSession(
        stt=stt,
        llm=sarvam.LLM(model="sarvam-m"),
        tts=tts,
        vad=silero.VAD.load(),
    )

    await session.start(room=ctx.room, agent=SarvamAgent(stt=stt, tts=tts))
    await session.generate_reply(
        instructions="Greet the user in English and mention you can switch to Hindi, Telugu, Tamil, or Kannada on request."
    )


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
