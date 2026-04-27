# Vapi mirror of LiveKit examples

These files mirror the LiveKit + Sarvam examples in `examples/`, but use Vapi instead.
Vapi is an end-to-end voice agent platform, so a few examples don't have a clean 1:1
LiveKit equivalent — those are noted below.

## Setup

```
pip install -r ../requirements.txt
cp ../.env.example ../.env
```

The top-level `requirements.txt` pulls in `vapi_server_sdk==1.11.0`, but these examples
use plain `requests` for clarity (one HTTP call per concept, no SDK abstraction).
Then add your Vapi keys to `.env`.

## Env vars

- `VAPI_API_KEY` — server (private) key, used in `Authorization: Bearer ...`
- `VAPI_PHONE_NUMBER_ID` — id of the imported/Vapi-owned phone number
- `VAPI_ASSISTANT_ID` — default assistant for chat/static binding
- `VAPI_TOOL_WEBHOOK_URL` — where Vapi posts `tool-calls` server messages
- `VAPI_SURVEY_WEBHOOK_URL` — outbound survey webhook (end-of-call-report)
- `ELEVENLABS_API_KEY` — used directly in `01_tts.py` (Vapi has no standalone TTS)
- `DEEPGRAM_API_KEY` — used directly in `02_stt.py` and `11_whatsapp_agent.py`
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` — WhatsApp bridge media auth
- `NURSE_PHONE` — transfer target for the inbound receptionist demo

## Examples

| File | One-liner |
| --- | --- |
| `01_tts.py` | Text-to-speech via ElevenLabs REST (Vapi has no standalone TTS endpoint). |
| `02_stt.py` | Speech-to-text via Deepgram REST (Vapi has no standalone STT endpoint). |
| `03_voice_agent.py` | Create + call a basic Vapi assistant (gpt-4o-mini, Deepgram, 11labs). |
| `04_vad_interruption.py` | Tune `startSpeakingPlan` / `stopSpeakingPlan` for barge-in. |
| `05_language_switch.py` | Two assistants (en / hi) wired together via `transferCall` (no mid-call provider swap). |
| `06_rag_agent.py` | Knowledge base attached to assistant via `model.knowledgeBase`. |
| `07_memory_agent.py` | Lookup-and-inject memory pattern via `assistant-request` webhook. |
| `08_outbound_call.py` | Place an outbound call via `POST /call`. |
| `09_tool_calls.py` | Custom function tool with `server.url` webhook. |
| `10_transfer_call.py` | Warm transfer to a human via `transferCall` tool. |
| `11_whatsapp_agent.py` | Bridge: Twilio WhatsApp -> Deepgram STT -> Vapi `/chat` (no native WhatsApp). |
| `12_inbound_call.py` | Dynamic inbound: reply to `assistant-request` with a transient per-call assistant. |
| `13_outbound_survey.py` | Outbound survey caller; collect answers from `end-of-call-report`. |

## Notes / gaps

- No native standalone TTS/STT endpoints — call ElevenLabs/Deepgram directly for those.
- Mid-call provider swap is not supported; `05` uses `transferCall` between two assistants.
- Native long-term memory is not built in; `07` shows the lookup-and-inject pattern via webhooks.
- No native WhatsApp channel — `11` bridges through Twilio + Deepgram + Vapi `/chat`.
- Browser/web calls use the public key with the `@vapi-ai/web` JS SDK (out of scope here).
