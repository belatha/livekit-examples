"""Vapi RAG agent backed by Vapi's native knowledge-base pipeline.

Env: VAPI_API_KEY
Run: python vapi/06_rag_agent.py --file kb.txt
NOTE: LiveKit example 06 keeps the KB in-process and exposes a `lookup_docs`
function tool. Vapi has a first-class KB primitive: upload a file, register a
KB pointing at it, then attach `knowledgeBaseId` on the assistant's model.
The LLM consults it automatically — no custom tool round-trip needed.
"""
import argparse
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("--file", default="kb.txt")
args = parser.parse_args()

api_key = os.environ["VAPI_API_KEY"]
auth = {"Authorization": f"Bearer {api_key}"}
json_headers = {**auth, "Content-Type": "application/json"}
base = "https://api.vapi.ai"

# WHY: mirror LiveKit's in-file KB so the example is runnable without external docs.
kb_path = Path(args.file)
if not kb_path.exists():
    kb_path.write_text("\n\n".join([
        "LiveKit is an open-source WebRTC stack for building real-time audio, video, and data applications. It provides SFU servers, client SDKs, and cloud infrastructure.",
        "LiveKit Agents is a Python framework for building voice AI agents. Version 1.5 introduced TurnHandlingOptions and improved interruption handling for natural conversations.",
        "An AgentSession orchestrates STT, LLM, TTS, and VAD components. You start a session by calling session.start(room=..., agent=...) inside a JobContext entrypoint.",
        "Function tools are declared with the @function_tool decorator on Agent methods. The agent invokes them automatically when the LLM emits a tool call during a turn.",
        "Silero VAD is the default voice activity detector used to detect end-of-utterance. It runs locally and adds minimal latency to the pipeline.",
        "Sarvam AI provides STT, LLM, and TTS plugins for Indic languages. The sarvam-m model supports multilingual reasoning across English and major Indian languages.",
        "LiveKit rooms are identified by name. Workers receive jobs via the JobContext, which exposes ctx.room and ctx.connect() to join the media session.",
    ]))
    print(f"Wrote seed KB to {kb_path}")

# WHY: requests sets multipart Content-Type with the boundary; passing it manually breaks upload.
with kb_path.open("rb") as fh:
    up = requests.post(f"{base}/file", headers=auth, files={"file": (kb_path.name, fh, "text/plain")})
up.raise_for_status()
file_id = up.json()["id"]
print(f"Uploaded file: {file_id}")

kb = requests.post(f"{base}/knowledge-base", headers=json_headers, json={
    "provider": "google",
    "name": "livekit-docs",
    "fileIds": [file_id],
})
kb.raise_for_status()
kb_id = kb.json()["id"]
print(f"Created KB:    {kb_id}")

assistant = requests.post(f"{base}/assistant", headers=json_headers, json={
    "name": "livekit-rag",
    "firstMessage": "Hi! Ask me anything about LiveKit.",
    "transcriber": {"provider": "deepgram", "model": "nova-3", "language": "en"},
    "voice": {"provider": "11labs", "voiceId": "burt"},
    "model": {
        "provider": "openai",
        "model": "gpt-4o-mini",
        # WHY: knowledgeBaseId on model auto-injects retrieved chunks into each turn.
        "knowledgeBaseId": kb_id,
        "messages": [{"role": "system", "content": (
            "You answer questions about LiveKit. Always consult the attached "
            "knowledge base. Quote verbatim when possible."
        )}],
    },
})
assistant.raise_for_status()
print(f"Assistant:     {assistant.json()['id']}")
