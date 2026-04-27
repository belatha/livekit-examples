"""Voice agent demonstrating function tools: time, weather, and a calculator.

Env: LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY.
Run: python examples/10_tool_call_agent.py dev
"""
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import aiohttp
from dotenv import load_dotenv
load_dotenv()

from livekit.agents import Agent, AgentSession, JobContext, WorkerOptions, cli, function_tool, RunContext
from livekit.plugins import sarvam, silero

_SAFE_EXPR = re.compile(r"^[0-9+\-*/.()\s]+$")


class ToolAgent(Agent):
    def __init__(self):
        super().__init__(instructions=(
            "You are a helpful assistant. Use tools whenever appropriate. "
            "Always call a tool rather than guess."
        ))

    @function_tool
    async def get_time(self, ctx: RunContext, timezone: str = "Asia/Kolkata") -> str:
        """Return the current local time in the given IANA timezone.

        Args:
            timezone: IANA tz name like 'Asia/Kolkata' or 'America/New_York'.
        """
        now = datetime.now(ZoneInfo(timezone))
        return now.strftime("%Y-%m-%d %H:%M:%S ") + timezone

    @function_tool
    async def get_weather(self, ctx: RunContext, city: str) -> str:
        """Look up current temperature and weather code for a city.

        Args:
            city: City name, e.g. 'Mumbai' or 'Tokyo'.
        """
        async with aiohttp.ClientSession() as http:
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
            async with http.get(geo_url) as r:
                geo = await r.json()
            results = geo.get("results") or []
            if not results:
                return f"Could not find city '{city}'."
            lat, lon, name = results[0]["latitude"], results[0]["longitude"], results[0]["name"]
            fc_url = (
                f"https://api.open-meteo.com/v1/forecast?latitude={lat}"
                f"&longitude={lon}&current=temperature_2m,weather_code"
            )
            async with http.get(fc_url) as r:
                fc = await r.json()
        cur = fc.get("current", {})
        return f"{name}: {cur.get('temperature_2m')}C, weather code {cur.get('weather_code')}"

    @function_tool
    async def calculator(self, ctx: RunContext, expression: str) -> str:
        """Evaluate a basic arithmetic expression.

        Args:
            expression: An expression using digits and + - * / . ( ) only.
        """
        if not _SAFE_EXPR.match(expression):
            return "Invalid expression."
        # restricted globals/locals block builtins and names
        return str(eval(expression, {"__builtins__": {}}, {}))


async def entrypoint(ctx: JobContext):
    await ctx.connect()
    session = AgentSession(
        stt=sarvam.STT(language="en-IN"),
        llm=sarvam.LLM(model="sarvam-m"),
        tts=sarvam.TTS(target_language_code="en-IN", speaker="anushka"),
        vad=silero.VAD.load(),
    )
    await session.start(room=ctx.room, agent=ToolAgent())
    await session.generate_reply(instructions="Greet the user and mention you can tell time, weather, and do math.")


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
