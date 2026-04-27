# Bolna mirror of LiveKit examples

These files mirror the LiveKit + Sarvam examples in `examples/`, but use Bolna AI
instead. Bolna is an end-to-end voice agent platform with strong Indic support
(Sarvam transcriber/synthesizer first-class). A few examples don't have a clean 1:1
LiveKit equivalent — those are noted below.

## Setup

```
pip install -r ../requirements.txt requests
cp ../.env.example ../.env
```

The SDK package `bolna` is only needed for self-hosting; we use plain `requests`
against the hosted API (`https://api.bolna.ai`).

## Env vars

- `BOLNA_API_KEY` — server key, used in `Authorization: Bearer ...`
- `BOLNA_FROM_NUMBER` — E.164 number purchased from Bolna for outbound calls
- `BOLNA_AGENT_ID` — default agent for memory + survey + call
- `BOLNA_TOOL_WEBHOOK_URL` — endpoint Bolna POSTs custom function-tool calls to
- `BOLNA_PHONE_NUMBER_ID` — Bolna-owned number id, used for inbound binding
- `BOLNA_BOOKING_URL` — webhook for the `book_appointment` tool in `12_inbound_call.py`
- `BOLNA_LANG_SWITCH_URL` — webhook for the optional `switch_language` tool in `05`
- `BOLNA_TTS_ENABLED` — optional flag (`1`) to use Bolna's gated TTS sample endpoint
- Bridges: `SARVAM_API_KEY`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`

## Examples

| File | One-liner |
| --- | --- |
| `01_tts.py` | Text-to-speech via Sarvam direct (Bolna's standalone TTS sample is enterprise-gated; opt-in via `BOLNA_TTS_ENABLED=1`). |
| `02_stt.py` | Speech-to-text via Sarvam direct (Bolna has no public standalone STT endpoint). |
| `03_voice_agent.py` | Idempotently create a Bolna voice agent (Sarvam STT + Sarvam TTS + gpt-4o-mini). |
| `04_vad_interruption.py` | Tune endpointing/interruption thresholds on the agent's transcriber + task config. |
| `05_language_switch.py` | Multilingual agent via `language="unknown"` per-turn auto-detect (no mid-call provider swap). |
| `06_rag_agent.py` | Attach a knowledge base to a Bolna agent for retrieval-augmented replies. |
| `07_memory_agent.py` | Cross-call memory via post-call webhook persistence + `user_data` re-injection. |
| `08_outbound_call.py` | Place an outbound call via `POST /call`. |
| `09_call_with_task.py` | Goal-oriented appointment-confirmation agent driven by `extracted_data`. |
| `10_tool_call_agent.py` | Custom function tools (`get_time`, `get_weather`, `calculator`) with `tools_params` URL. |
| `11_whatsapp_agent.py` | Bridge: Twilio WhatsApp -> Sarvam STT -> Sarvam chat (Bolna has no native WhatsApp/text-chat endpoint). |
| `12_inbound_call.py` | Create receptionist agent + bind via `POST /inbound/setup`, or paste the dashboard "Inbound API URL" into Twilio/Plivo. |
| `13_outbound_survey.py` | 3-question CSAT survey agent; results read from the post-call webhook payload. |

## Notes / gaps

- Standalone TTS is enterprise-gated; `01` defaults to Sarvam direct.
- No public standalone STT endpoint; `02` and `11` (voice notes) call Sarvam directly.
- No native WhatsApp connector and no hosted text-chat REST endpoint; `11` bridges
  through Twilio + Sarvam.
- Mid-call language switching is handled via per-turn Sarvam auto-detect
  (`language="unknown"`), not a mid-call provider swap.
- Memory is implemented via the post-call webhook persisting a summary, then
  re-injecting it as `user_data` on the next `/call`.
