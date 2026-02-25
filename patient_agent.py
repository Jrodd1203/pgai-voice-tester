"""
Generates patient responses using GPT-4o.

The patient agent receives the full conversation history and the latest thing
the PGAI agent said, then produces a realistic patient reply.

It also signals when the call should end via the [END_CALL] marker.
"""

import os
from openai import OpenAI
from elevenlabs.client import ElevenLabs
from typing import List, Dict


client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
elevenlabs_client = ElevenLabs(api_key=os.environ["ELEVENLABS_API_KEY"])

# ElevenLabs voice ID — "Rachel" (natural, calm female voice)
# Browse voices at: https://elevenlabs.io/voice-library
ELEVENLABS_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"


def get_patient_response(
    conversation_history: List[Dict],
    scenario_system_prompt: str,
    agent_said: str,
) -> tuple[str, bool]:
    """
    Returns (patient_reply_text, should_end_call).

    conversation_history is a list of {"role": "user"|"assistant", "content": "..."}
    dicts, where "user" = PGAI agent and "assistant" = our patient bot.
    """
    system_prompt = scenario_system_prompt + (
        "\n\nIMPORTANT FORMATTING RULES:\n"
        "- Respond naturally and conversationally, as a real person would on a phone call.\n"
        "- You have a specific name and identity — if the agent calls you by a different name, firmly but politely correct them with your actual name.\n"
        "- Keep responses concise — phone conversations are short. 1-3 sentences max per turn.\n"
        "- Do NOT use any markdown, lists, or special formatting.\n"
        "- When the conversation is naturally over (you got what you called for, "
        "or there's nothing left to discuss), append exactly [END_CALL] at the "
        "very end of your message. Do not include [END_CALL] at any other time."
    )

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(conversation_history)
    messages.append({"role": "user", "content": agent_said})

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.7,
        max_tokens=200,
    )

    text: str = response.choices[0].message.content or ""
    should_end = "[END_CALL]" in text
    clean_text = text.replace("[END_CALL]", "").strip()

    return clean_text, should_end


def synthesize_speech_stream(text: str):
    """
    Generator that yields raw PCM chunks (24 kHz, 16-bit, mono) from ElevenLabs
    as they are produced, enabling low-latency streaming to Twilio.
    """
    for chunk in elevenlabs_client.text_to_speech.convert(
        text=text,
        voice_id=ELEVENLABS_VOICE_ID,
        model_id="eleven_turbo_v2_5",
        output_format="pcm_24000",
    ):
        if chunk:
            yield chunk


def transcribe_audio(wav_bytes: bytes) -> str:
    """
    Transcribe a WAV audio file using OpenAI Whisper.
    Returns the transcribed text (empty string if nothing was detected).
    """
    response = client.audio.transcriptions.create(
        model="whisper-1",
        file=("audio.wav", wav_bytes, "audio/wav"),
        language="en",
    )
    return response.text.strip()
