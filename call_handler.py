"""
Handles the real-time audio for a single phone call.

This class is instantiated once per call and plugged into the WebSocket
handler in server.py.  It manages:

  1. Voice Activity Detection (VAD)
     Collects incoming mu-law audio chunks from Twilio.
     When RMS drops below SILENCE_THRESHOLD for SILENCE_FRAMES consecutive
     20 ms frames (≈ 1.0 seconds), we consider the agent's turn over.

  2. Speech-to-Text
     Calls Whisper on the buffered audio to get a transcript of what
     the PGAI agent just said.

  3. LLM response generation
     Passes the transcript + conversation history + scenario prompt to
     GPT-4o, which generates what our patient bot should say next.

  4. Text-to-Speech + audio send
     Converts the reply to mu-law audio and streams it back to Twilio
     via the WebSocket so the phone plays it.

  5. Transcript logging
     Every agent and patient turn is appended to a TranscriptLogger.
"""

import asyncio
import base64
import json

from audio_utils import mulaw_rms, mulaw_chunks_to_whisper_wav, tts_pcm_to_mulaw
from patient_agent import get_patient_response, synthesize_speech_stream, transcribe_audio
from scenarios import Scenario
from transcript import TranscriptLogger


# ── VAD tuning constants ──────────────────────────────────────────────────────
# Twilio sends 160 bytes of mu-law per message = 20 ms of audio at 8 kHz.
# At SILENCE_THRESHOLD RMS, we consider that chunk "silent."
# After SILENCE_FRAMES consecutive silent chunks we trigger processing.
SILENCE_THRESHOLD = 300        # RMS units — tune up if noisy line
SILENCE_FRAMES = 50            # 50 × 20 ms = 1.0 s of silence to trigger
MIN_SPEECH_FRAMES = 10         # ignore very short noise bursts (< 200 ms)


class CallHandler:
    def __init__(self, scenario: Scenario, logger: TranscriptLogger):
        self.scenario = scenario
        self.logger = logger

        # Audio accumulation
        self._audio_buffer: list[bytes] = []   # mu-law chunks of current agent turn
        self._silent_frames: int = 0
        self._speech_frames: int = 0

        # Conversation state
        self._history: list[dict] = []         # GPT message history
        self._stream_sid: str = ""
        self._call_active: bool = True
        self._bot_is_speaking: bool = False    

    # ── Public entry point ────────────────────────────────────────────────────

    async def handle_message(self, raw_message: str, websocket) -> bool:
        """
        Called for every WebSocket message from Twilio.
        Returns False when the call should be ended/hung up.
        """
        data = json.loads(raw_message)
        event = data.get("event")

        if event == "start":
            self._stream_sid = data["start"]["streamSid"]
            print(f"\n  Stream started — SID: {self._stream_sid}")

        elif event == "media":
            if not self._bot_is_speaking:
                await self._process_audio_chunk(
                    data["media"]["payload"], websocket
                )

        elif event == "stop":
            print("  Stream stopped by Twilio.")
            self._call_active = False

        return self._call_active

    # ── Audio chunk processing (VAD) ─────────────────────────────────────────

    async def _process_audio_chunk(self, b64_payload: str, websocket):
        mulaw_bytes = base64.b64decode(b64_payload)
        rms = mulaw_rms(mulaw_bytes)

        if rms > SILENCE_THRESHOLD:
            # Active speech
            self._audio_buffer.append(mulaw_bytes)
            self._speech_frames += 1
            self._silent_frames = 0
        else:
            # Silence
            if self._audio_buffer:
                # Keep a bit of trailing silence in the buffer for natural cuts
                self._audio_buffer.append(mulaw_bytes)
                self._silent_frames += 1

                if self._silent_frames >= SILENCE_FRAMES:
                    # Agent's turn is over — process only if we heard real speech
                    if self._speech_frames >= MIN_SPEECH_FRAMES:
                        await self._on_agent_turn_complete(websocket)
                    else:
                        # Too short — probably noise, discard
                        self._reset_audio_buffer()

    def _reset_audio_buffer(self):
        self._audio_buffer = []
        self._silent_frames = 0
        self._speech_frames = 0

    # ── Full turn pipeline ────────────────────────────────────────────────────

    async def _on_agent_turn_complete(self, websocket):
        """
        We have a full buffer of the agent speaking.
        Run the full pipeline: STT → LLM → TTS → send audio.
        """
        buffer_snapshot = list(self._audio_buffer)
        self._reset_audio_buffer()

        # 1. Transcribe what the agent said
        wav_bytes = mulaw_chunks_to_whisper_wav(buffer_snapshot)
        agent_text = await asyncio.to_thread(transcribe_audio, wav_bytes)

        if not agent_text:
            print("  [WARN] Whisper returned empty transcription — skipping turn.")
            return   # Whisper returned nothing (background noise, hold music, etc.)

        self.logger.add_turn("agent", agent_text)

        # 2. Generate the patient's reply
        patient_text, should_end = await asyncio.to_thread(
            get_patient_response,
            self._history,
            self.scenario.system_prompt,
            agent_text,
        )

        # Update conversation history for GPT context
        self._history.append({"role": "user", "content": agent_text})
        self._history.append({"role": "assistant", "content": patient_text})

        self.logger.add_turn("patient", patient_text)

        # 3. Synthesize speech and send back over the WebSocket
        self._bot_is_speaking = True
        try:
            pcm_bytes = await asyncio.to_thread(
                lambda: b"".join(synthesize_speech_stream(patient_text))
            )
            mulaw_audio = tts_pcm_to_mulaw(pcm_bytes, source_rate=24000)
            await self._stream_audio_to_twilio(websocket, mulaw_audio)
        except Exception as exc:
            print(f"  [ERROR] TTS/audio pipeline failed: {exc}")
        finally:
            # Brief cooldown so Twilio audio bleed doesn't immediately re-trigger
            await asyncio.sleep(0.4)
            self._bot_is_speaking = False

        # 4. End the call if the patient said goodbye (honored even if TTS failed)
        if should_end:
            print("  Patient scenario complete — ending call.")
            self._call_active = False

    # ── Audio output to Twilio ────────────────────────────────────────────────

    async def _stream_audio_to_twilio(self, websocket, mulaw_bytes: bytes):
        """
        Send mu-law audio back to Twilio in 20 ms chunks.
        Twilio will play this audio on the phone call in real time.
        """
        chunk_size = 160  # 160 bytes = 20 ms at 8 kHz mu-law
        for i in range(0, len(mulaw_bytes), chunk_size):
            chunk = mulaw_bytes[i : i + chunk_size]
            payload = base64.b64encode(chunk).decode("utf-8")
            await websocket.send_text(json.dumps({
                "event": "media",
                "streamSid": self._stream_sid,
                "media": {"payload": payload},
            }))
            await asyncio.sleep(0.02)
