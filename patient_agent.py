"""
Generates patient responses using GPT-4o-mini.

The patient agent receives the full conversation history and the latest thing
the PGAI agent said, then produces a realistic patient reply.

It also signals when the call should end via the [END_CALL] marker.
"""

import os
import re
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
        "- You are the PATIENT calling the clinic. The person you are speaking with is the clinic agent. Never ask the agent 'How can I help you?' or speak as if you are the one answering the phone.\n"
        "- You have a specific name and identity — if the agent calls you by a different name, firmly but politely correct them with your actual name.\n"
        "- The agent's greeting may ask 'Am I speaking with [name]?' — that name is who THEY expect. If it IS your name, confirm naturally (e.g. 'Yes, this is Sarah'). If it is NOT your name, correct them politely. Never start your response with 'Actually' when the agent got your name right. Never greet or address the agent BY that name.\n"
        "- Only state information that is explicitly listed in your details above. If asked for a piece of information that IS in your details (like your phone number), provide it naturally (e.g. 'My number is 555-891-2345'). If asked for something genuinely not in your details, say it naturally (e.g. 'I only have the one number' or 'I don't have another number'). Never invent or guess details like phone numbers, IDs, or dates.\n"
        "- If the agent's response is very short, a single word, or clearly incomplete (e.g. 'I saw something.' or 'Because...'), treat it as unclear and ask them to repeat or clarify. Do not assume what they meant.\n"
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


def _prepare_tts_text(text: str) -> str:
    """
    Reformat phone numbers and spelled-out letter sequences before sending to
    ElevenLabs so they are read slowly and clearly rather than rushed together.

    Phone numbers   : "555-234-5678"  →  "5, 5, 5, 2, 3, 4, 5, 6, 7, 8"
    Spelled letters : "J-O-H-N-S-O-N" →  "J, O, H, N, S, O, N"
    """
    # Phone numbers — (555) 234-5678 | 555-234-5678 | 555.234.5678
    def slow_phone(m):
        digits = re.sub(r"\D", "", m.group())
        return ", ".join(digits)

    text = re.sub(r"\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}", slow_phone, text)

    # Spelled-out letter sequences — J-O-H-N or J, O, H, N (3+ single letters)
    def slow_letters(m):
        letters = re.findall(r"[A-Za-z]", m.group())
        return ", ".join(l.upper() for l in letters)

    text = re.sub(r"[A-Za-z](?:[-,]\s*[A-Za-z]){2,}", slow_letters, text)

    return text


def synthesize_speech_stream(text: str):
    """
    Generator that yields raw PCM chunks (24 kHz, 16-bit, mono) from ElevenLabs
    as they are produced, enabling low-latency streaming to Twilio.
    """
    prepared = _prepare_tts_text(text)
    if prepared != text:
        print(f"  [TTS PREP] original : {text}")
        print(f"  [TTS PREP] sending  : {prepared}")
    for chunk in elevenlabs_client.text_to_speech.convert(
        text=prepared,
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
