"""RAG voice agent backed by a Bolna-hosted knowledge base.

Env: BOLNA_API_KEY
Run: python 06_rag_agent.py --file kb.pdf

NOTE: LiveKit RAG demos typically wire a vector store (pgvector/Chroma) into the agent
loop. Bolna ships a managed KB: upload a PDF, poll until "processed", then attach the
returned rag_id to the agent under tools_config.llm_agent.llm_config.rag_config.
Bolna currently only accepts .pdf for KB upload.
"""
import argparse
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser()
parser.add_argument("--file", default="kb.pdf")
args = parser.parse_args()

headers = {"Authorization": f"Bearer {os.environ['BOLNA_API_KEY']}"}

# WHY: KB upload is multipart; `language="english"` routes to the English embedder.
with open(args.file, "rb") as f:
    up = requests.post(
        "https://api.bolna.ai/knowledgebase",
        headers=headers,
        files={"file": (os.path.basename(args.file), f, "application/pdf")},
        data={"name": "livekit-docs", "language": "english"},
    )
rag_id = up.json()["rag_id"]
print("rag_id:", rag_id, "- waiting for processing...")

# WHY: indexing is async; poll up to 60s. Bolna marks status="processed" when ready.
for _ in range(20):
    status = requests.get(f"https://api.bolna.ai/knowledgebase/{rag_id}", headers=headers).json()
    print("  status:", status.get("status"))
    if status.get("status") == "processed":
        break
    time.sleep(3)

agent_config = {
    "agent_name": "demo-rag-agent",
    "agent_type": "other",
    "agent_welcome_message": "Hi! Ask me anything from the LiveKit docs.",
    "tasks": [
        {
            "task_type": "conversation",
            "tools_config": {
                "transcriber": {
                    "provider": "sarvam",
                    "model": "saarika:v2.5",
                    "language": "unknown",
                    "stream": True,
                    "endpointing": 400,
                },
                "synthesizer": {
                    "provider": "sarvam",
                    "stream": True,
                    "audio_format": "wav",
                    "provider_config": {
                        "voice": "anushka",
                        "model": "bulbul:v2",
                        "target_language_code": "en-IN",
                    },
                },
                "llm_agent": {
                    "llm_config": {
                        "provider": "openai",
                        "model": "gpt-4o-mini",
                        "max_tokens": 200,
                        "system_prompt": (
                            "You answer questions about LiveKit using the attached "
                            "knowledge base. Quote verbatim where possible."
                        ),
                        # WHY: this is the wiring point — Bolna injects retrieved chunks
                        # into the LLM context for every turn automatically.
                        "rag_config": {"rag_id": rag_id},
                    }
                },
            },
        }
    ],
}

resp = requests.post("https://api.bolna.ai/v2/agent", headers=headers, json=agent_config)
agent_id = resp.json()["agent_id"]
print("agent_id:", agent_id)
print("rag_id: ", rag_id)
