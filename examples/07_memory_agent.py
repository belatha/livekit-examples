"""Voice agent with persistent per-user memory stored as JSON on disk.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY.
Run: python examples/07_memory_agent.py dev
"""
import json
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

from livekit.agents import Agent, AgentSession, JobContext, WorkerOptions, cli, function_tool, RunContext
from livekit.plugins import sarvam, silero

MEM_DIR = Path(".memory")
MEM_DIR.mkdir(exist_ok=True)


def _path_for(user_id: str) -> Path:
    return MEM_DIR / f"memory_{user_id}.json"


def _load(user_id: str) -> list[str]:
    p = _path_for(user_id)
    return json.loads(p.read_text()) if p.exists() else []


def _save(user_id: str, facts: list[str]) -> None:
    _path_for(user_id).write_text(json.dumps(facts, indent=2))


class MemoryAgent(Agent):
    def __init__(self, user_id: str, facts: list[str]):
        self.user_id = user_id
        known = "\n".join(f"- {f}" for f in facts) if facts else "(none yet)"
        super().__init__(instructions=(
            "You remember things about the user across calls. "
            "Use `remember` when the user shares personal info; "
            "use `recall` to answer questions about their history.\n\n"
            f"Known facts about this user:\n{known}"
        ))

    @function_tool
    async def remember(self, ctx: RunContext, fact: str) -> str:
        """Persist a new fact about the user.

        Args:
            fact: A short statement to remember, e.g. 'prefers tea over coffee'.
        """
        facts = _load(self.user_id)
        facts.append(fact)
        _save(self.user_id, facts)
        return "Saved."

    @function_tool
    async def recall(self, ctx: RunContext, query: str) -> str:
        """Retrieve previously saved facts matching the query.

        Args:
            query: Keywords to search remembered facts for.
        """
        facts = _load(self.user_id)
        terms = [w for w in query.lower().split() if w]
        hits = [f for f in facts if any(t in f.lower() for t in terms)]
        return "\n".join(hits) if hits else "No matching memories."


async def entrypoint(ctx: JobContext):
    await ctx.connect()
    user_id = ctx.room.name
    facts = _load(user_id)
    session = AgentSession(
        stt=sarvam.STT(language="en-IN"),
        llm=sarvam.LLM(model="sarvam-m"),
        tts=sarvam.TTS(target_language_code="en-IN", speaker="anushka"),
        vad=silero.VAD.load(),
    )
    await session.start(room=ctx.room, agent=MemoryAgent(user_id, facts))
    await session.generate_reply(instructions="Greet the user warmly; reference a known fact if you have one.")


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
