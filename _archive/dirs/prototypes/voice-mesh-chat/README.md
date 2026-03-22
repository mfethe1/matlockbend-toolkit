# Voice Mesh Chat (NATS + memU + Whisper/Gemini cleanup)

MVP web app for voice chat that can fan out to all 4 gateways.

## What this includes

- Browser UI with mic capture + live feed
- Real-time bus via **NATS**
- Durable write hook to **memU**
- Optional open-source STT via Whisper-compatible endpoint
- Optional transcript cleanup using **Gemini 3.1 Flash**
- Mock 4-agent responder for immediate local testing

## Event flow

1. Browser sends transcript -> `/api/turn`
2. Server publishes `voice.turn.user` to NATS
3. 4 gateways (or mock agents) subscribe and reply on:
   - `voice.turn.agent.lenny`
   - `voice.turn.agent.macklemore`
   - `voice.turn.agent.rosie`
   - `voice.turn.agent.winnie`
4. Server streams agent replies to browser over WebSocket
5. Server writes both user+agent events to memU (if `MEMU_WRITE_URL` set)

## Quick start

```bash
cd prototypes/voice-mesh-chat
cp .env.example .env
npm install
npm run dev
```

Open: `http://localhost:8787`

## Local test with fake 4-agent panel

In terminal 1:
```bash
cd prototypes/voice-mesh-chat
npm run dev
```

In terminal 2:
```bash
cd prototypes/voice-mesh-chat
node src/mock-agents.js
```

Talk/send text in UI, and you should see all 4 agent replies.

## STT modes

### 1) Browser mode (fastest to test)
- `STT_MODE=browser`
- Uses `SpeechRecognition` in browser

### 2) Open-source Whisper mode (recommended)
- `STT_MODE=whisper-endpoint`
- Set `WHISPER_ENDPOINT` to an OpenAI-compatible audio transcription endpoint.

Recommended OSS stack:
- `faster-whisper` backend service (large-v3 model)
- GPU if available, CPU fallback works but slower

Included minimal service: `src/whisper_service.py`

```bash
cd prototypes/voice-mesh-chat/src
pip install fastapi uvicorn python-multipart faster-whisper
uvicorn whisper_service:app --host 0.0.0.0 --port 8081
```

Then set in `.env`:
```bash
STT_MODE=whisper-endpoint
WHISPER_ENDPOINT=http://127.0.0.1:8081/v1/audio/transcriptions
```

## Transcript correction layer

If `GEMINI_API_KEY` is set, transcript is post-processed with:
- `gemini-3.1-flash`

This improves punctuation and obvious misrecognitions while preserving intent.

## Wiring to real gateways

Run `src/gateway-bridge-template.js` on each gateway host (one process per agent name), and point `GATEWAY_TURN_URL` to a local endpoint that can run that gateway's model + return `{ text }`.

## memU

Set:
- `MEMU_WRITE_URL`
- `MEMU_API_KEY` (optional)

Each event is written as JSON so replay/search can be done later.

---

This is an MVP for fast testability. Next step is to replace mock responders with real per-gateway bridges and add speaker arbitration (single-speaker mode with confidence scoring).
