# Voice AI Examples (LiveKit + Vapi + Bolna)

Standalone Python examples showing the same set of voice-AI capabilities across **three platforms**:

- `examples/` — **LiveKit Agents 1.5 + Sarvam AI** (the canonical set; 13 numbered examples).
- `vapi/` — same set rewritten on top of **Vapi (vapi.ai)**, end-to-end voice agent platform.
- `bolna/` — same set rewritten on top of **Bolna AI (bolna.ai)**, Indic-first voice agent platform.

Each example is a single self-contained Python file. Where a platform doesn't natively expose a feature (e.g. Vapi has no standalone TTS endpoint; Bolna has no native WhatsApp connector), the file is documented with a short NOTE in its docstring and substitutes the closest equivalent. See `vapi/README.md` and `bolna/README.md` for per-platform gap notes.

This README documents the LiveKit+Sarvam set below.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in your keys in `.env` (see the env vars list at the bottom).

## Run the FastAPI server

```bash
uvicorn server:app --reload
```

Endpoints:

- `GET /health` — liveness probe.
- `POST /token` — body `{"room": "...", "identity": "..."}`, returns a LiveKit JWT and URL.
- `POST /call` — body `{"phone": "+14155551234", "room": "..."}`, dials a SIP participant into the room.

## Examples

| File | Description |
| --- | --- |
| `examples/01_tts.py` | One-shot Sarvam TTS: text -> WAV file. |
| `examples/02_stt.py` | One-shot Sarvam STT: audio file -> transcript + detected language. |
| `examples/03_voice_agent.py` | Minimal LiveKit voice agent (Sarvam STT + LLM + TTS + Silero VAD). |
| `examples/04_vad_interruption.py` | Voice agent with barge-in / mid-utterance interruption via Silero + multilingual turn detector. |
| `examples/05_language_switch.py` | Voice agent that switches STT/TTS language mid-call via a `switch_language` tool. |
| `examples/06_rag_agent.py` | Tiny in-memory RAG voice agent over a hard-coded LiveKit knowledge base. |
| `examples/07_memory_agent.py` | Voice agent with persistent per-room JSON memory (`remember`/`recall` tools). |
| `examples/08_outbound_call.py` | Standalone dialer that places an outbound SIP call into a LiveKit room. |
| `examples/09_call_with_task.py` | Worker that joins outbound calls and runs a goal-oriented appointment-confirmation dialog. |
| `examples/10_tool_call_agent.py` | Voice agent with `get_time` / `get_weather` / `calculator` function tools. |
| `examples/11_whatsapp_agent.py` | WhatsApp <-> Sarvam bridge (Twilio webhook): handles text + voice notes, replies via Sarvam chat + TwiML. |
| `examples/12_inbound_call.py` | Inbound SIP receptionist worker: reads caller number/name, books appointments, transfers to a nurse. |
| `examples/13_outbound_survey.py` | Alternate outbound worker: runs a 3-question CSAT survey and writes results to `surveys.json`. |

## Run an agent example

```bash
python examples/03_voice_agent.py dev
```

Then connect via the LiveKit Playground at https://agents-playground.livekit.io/ using a `room` + `token` from `POST /token`.

## Run the dialer

In one terminal, run the worker that will join calls:

```bash
python examples/09_call_with_task.py dev
```

In another terminal, place the outbound call:

```bash
python examples/08_outbound_call.py +14155551234
```

## Run inbound calls

Register the receptionist worker:

```bash
python examples/12_inbound_call.py dev
```

One-time setup (in the LiveKit dashboard or via the `lk` CLI): create an inbound SIP trunk for your provider's numbers, then a dispatch rule pointing at `agent_name: inbound-receptionist`. Calls into that number then auto-spawn the worker into a fresh room.

## Run an outbound survey

```bash
python examples/13_outbound_survey.py dev          # worker
python examples/08_outbound_call.py +14155551234   # dial
```

Results append to `surveys.json` in the cwd.

## Run WhatsApp

```bash
python examples/11_whatsapp_agent.py
```

Expose locally with `ngrok http 8001` and set the Twilio WhatsApp sandbox "When a message comes in" webhook to `https://<ngrok>/whatsapp` (HTTP POST).

## Env vars

Set these in `.env`:

- `SARVAM_API_KEY`
- `LIVEKIT_URL`
- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`
- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_WHATSAPP_FROM`
- `SIP_OUTBOUND_TRUNK_ID`
