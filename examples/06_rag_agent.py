"""Tiny RAG voice agent over a hard-coded LiveKit knowledge base.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY.
Run: python examples/06_rag_agent.py dev
"""
import re
from collections import Counter
from dotenv import load_dotenv
load_dotenv()

from livekit.agents import Agent, AgentSession, JobContext, WorkerOptions, cli, function_tool, RunContext
from livekit.plugins import sarvam, silero

KB: list[str] = [
    "LiveKit is an open-source WebRTC stack for building real-time audio, video, and data applications. It provides SFU servers, client SDKs, and cloud infrastructure.",
    "LiveKit Agents is a Python framework for building voice AI agents. Version 1.5 introduced TurnHandlingOptions and improved interruption handling for natural conversations.",
    "An AgentSession orchestrates STT, LLM, TTS, and VAD components. You start a session by calling session.start(room=..., agent=...) inside a JobContext entrypoint.",
    "Function tools are declared with the @function_tool decorator on Agent methods. The agent invokes them automatically when the LLM emits a tool call during a turn.",
    "Silero VAD is the default voice activity detector used to detect end-of-utterance. It runs locally and adds minimal latency to the pipeline.",
    "Sarvam AI provides STT, LLM, and TTS plugins for Indic languages. The sarvam-m model supports multilingual reasoning across English and major Indian languages.",
    "LiveKit rooms are identified by name. Workers receive jobs via the JobContext, which exposes ctx.room and ctx.connect() to join the media session.",
    "The cli.run_app helper launches a worker process. WorkerOptions takes an entrypoint_fnc that gets called with a JobContext for each dispatched job.",
]

_WORD = re.compile(r"[a-z0-9]+")

def _retrieve(query: str, k: int = 2) -> list[str]:
    q = Counter(_WORD.findall(query.lower()))
    scored = [(sum((q & Counter(_WORD.findall(p.lower()))).values()), p) for p in KB]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [p for s, p in scored[:k] if s > 0]


class RagAgent(Agent):
    def __init__(self):
        super().__init__(instructions=(
            "You answer questions about LiveKit. Always call `lookup_docs` first; "
            "quote the docs verbatim when possible. Keep answers concise and spoken-friendly."
        ))

    @function_tool
    async def lookup_docs(self, ctx: RunContext, query: str) -> str:
        """Retrieve LiveKit documentation snippets relevant to the query.

        Args:
            query: The user's question or topic to search the docs for.
        """
        hits = _retrieve(query, k=2)
        return "\n\n".join(hits) if hits else "No matching docs found."


async def entrypoint(ctx: JobContext):
    await ctx.connect()
    session = AgentSession(
        stt=sarvam.STT(language="en-IN"),
        llm=sarvam.LLM(model="sarvam-m"),
        tts=sarvam.TTS(target_language_code="en-IN", speaker="anushka"),
        vad=silero.VAD.load(),
    )
    await session.start(room=ctx.room, agent=RagAgent())
    await session.generate_reply(instructions="Greet the caller and offer to answer LiveKit questions.")


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
