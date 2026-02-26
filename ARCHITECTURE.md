# Architecture

## How the System Works

This bot uses **Twilio Media Streams** to create a real-time, bidirectional voice conversation with the PGAI Athena agent. Rather than the simpler record-and-reply approach (where you wait for a full recording upload before responding), Media Streams routes audio through a WebSocket in real time, enabling much more natural conversation flow with lower latency between turns.

The pipeline for each conversation turn is:

1. **Twilio** streams 20ms chunks of mu-law audio from the PGAI agent to our WebSocket server
2. **Voice Activity Detection (VAD)** accumulates audio chunks and measures RMS energy per chunk. After ~1.6 seconds of consecutive silence, we consider the agent's turn complete
3. **OpenAI Whisper** transcribes the buffered audio (resampled from 8kHz → 16kHz for best accuracy)
4. **GPT-4o-mini** receives the full conversation history and the latest agent transcript, and generates the next patient reply based on a scenario-specific system prompt
5. **ElevenLabs TTS** converts the reply text to PCM audio (24kHz), which is downsampled to 8kHz and re-encoded as mu-law
6. The mu-law audio is streamed back to Twilio in 20ms chunks, which plays it on the phone call

## Key Design Decisions

**Why Twilio Media Streams over `<Record>` + `<Say>`?** The record-and-playback approach would create 5-8 second gaps between every turn, making conversations sound robotic. Media Streams gives us near-real-time audio routing so the conversation feels much more like a real patient call — which produces more realistic bugs and stress patterns.

**Why OpenAI Whisper over Twilio's built-in speech recognition?** Whisper is significantly more accurate on medical/healthcare vocabulary (medication names, insurance terms, procedure names). Twilio's built-in recognition is optimized for short DTMF-style responses, not multi-sentence patient dialogue.

**Why pass the scenario via URL query param rather than shared state?** The server process handles many concurrent WebSocket connections, and the `main.py` CLI runs as a separate process. Encoding the scenario index in the webhook URL (`/twiml?scenario=2`) makes each call self-contained — no shared memory, no race conditions, no database needed.

**Why GPT-4o-mini with `[END_CALL]` markers?** Having the LLM decide when the call is naturally over (rather than setting a fixed turn limit) produces more realistic conversations. Each scenario has a clear goal; once the goal is achieved, the patient naturally wraps up the call.
