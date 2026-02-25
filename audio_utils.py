"""
Audio format conversion utilities.

Twilio Media Streams sends/receives audio as:
  - Encoding : mu-law (G.711 ulaw)
  - Sample rate: 8000 Hz
  - Channels   : 1 (mono)
  - Chunk size : 160 bytes = 20 ms per WebSocket message

OpenAI Whisper wants: WAV file (we use 16 kHz PCM for best accuracy)
OpenAI TTS returns  : raw PCM (24 kHz, 16-bit, mono) when format="pcm"

This module handles all conversions between those formats.
"""

import io
import wave

# audioop is built-in through Python 3.12.
# For Python 3.13+ install audioop-lts: pip install audioop-lts
try:
    import audioop
except ImportError:
    try:
        import audioop_lts as audioop  # type: ignore
    except ImportError:
        raise ImportError(
            "audioop not found. If you are on Python 3.13+, run: pip install audioop-lts"
        )


# ── Twilio → Whisper ──────────────────────────────────────────────────────────

def mulaw_to_pcm16(mulaw_bytes: bytes) -> bytes:
    """Decode mu-law bytes to 16-bit linear PCM (keeps 8 kHz sample rate)."""
    return audioop.ulaw2lin(mulaw_bytes, 2)


def pcm16_resample(pcm_bytes: bytes, from_rate: int, to_rate: int) -> bytes:
    """Resample mono 16-bit PCM from one sample rate to another."""
    resampled, _ = audioop.ratecv(pcm_bytes, 2, 1, from_rate, to_rate, None)
    return resampled


def pcm16_to_wav(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes:
    """Wrap raw 16-bit PCM in a WAV container (needed by Whisper)."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)          # 2 bytes = 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def mulaw_chunks_to_whisper_wav(mulaw_chunks: list[bytes]) -> bytes:
    """
    Convert a list of mu-law chunks (collected during one agent turn) into a
    single WAV file ready for the Whisper API.

    Pipeline: concat → ulaw→PCM(8k) → resample(8k→16k) → wrap in WAV
    """
    raw_mulaw = b"".join(mulaw_chunks)
    pcm_8k = mulaw_to_pcm16(raw_mulaw)
    pcm_16k = pcm16_resample(pcm_8k, 8000, 16000)
    return pcm16_to_wav(pcm_16k, 16000)


# ── Whisper RMS / VAD helper ──────────────────────────────────────────────────

def mulaw_rms(mulaw_bytes: bytes) -> float:
    """
    Return the RMS (loudness) of a mu-law audio chunk.
    Used by the voice-activity detector: low RMS → silence.
    """
    if not mulaw_bytes:
        return 0.0
    pcm_bytes = audioop.ulaw2lin(mulaw_bytes, 2)
    return audioop.rms(pcm_bytes, 2)


# ── OpenAI TTS → Twilio ───────────────────────────────────────────────────────

def tts_pcm_to_mulaw(pcm_bytes: bytes, source_rate: int = 24000) -> bytes:
    """
    Convert OpenAI TTS PCM output (24 kHz, 16-bit, mono) to mu-law 8 kHz
    so Twilio can play it back on the phone call.

    Pipeline: resample(24k→8k) → PCM→ulaw
    """
    pcm_8k = pcm16_resample(pcm_bytes, source_rate, 8000)
    return audioop.lin2ulaw(pcm_8k, 2)


def stream_pcm_chunks_to_mulaw(pcm_chunks, source_rate: int = 24000):
    """
    Generator that converts a stream of raw PCM chunks (e.g. from ElevenLabs)
    into mu-law 8 kHz chunks suitable for Twilio, one at a time.

    Maintains audioop resampler state across chunks so pitch/speed is correct.
    Yields mulaw bytes as soon as each PCM chunk is received.
    """
    resample_state = None
    leftover = b""

    for pcm_chunk in pcm_chunks:
        if not pcm_chunk:
            continue

        data = leftover + pcm_chunk

        # audioop requires an even number of bytes (16-bit samples)
        if len(data) % 2 != 0:
            leftover = data[-1:]
            data = data[:-1]
        else:
            leftover = b""

        resampled, resample_state = audioop.ratecv(
            data, 2, 1, source_rate, 8000, resample_state
        )
        yield audioop.lin2ulaw(resampled, 2)

    # Flush any leftover byte
    if leftover:
        padded = leftover + b"\x00"
        resampled, _ = audioop.ratecv(padded, 2, 1, source_rate, 8000, resample_state)
        yield audioop.lin2ulaw(resampled, 2)
