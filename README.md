# PGAI Voice Stress Tester

An automated voice bot that calls PrettyGoodAI's Athena agent, simulates realistic patient scenarios, and records full transcripts of each conversation for bug analysis.

## How It Works

```
main.py  ──Twilio API──►  dials +1-805-439-8008
                                    │
              Twilio POSTs to  ◄────┘
              /twiml (via Ngrok)
                    │
              Returns TwiML: open a Media Stream WebSocket
                    │
              Twilio ◄──WSS──► /stream (our server)
                    │
          Audio flows both ways (mu-law 8kHz)
                    │
    ┌───────────────▼────────────────────┐
    │  VAD detects end of agent's turn   │
    │  Whisper transcribes agent speech  │
    │  GPT-4o-mini generates patient reply│
    │  ElevenLabs TTS speaks the reply   │
    │  Transcript saved to ./transcripts │
    └────────────────────────────────────┘
```

## Prerequisites

- Python 3.11 or 3.12 (recommended) — or 3.13+ with `audioop-lts`
- A [Twilio account](https://twilio.com) with a phone number (~$1/month)
- An [OpenAI account](https://platform.openai.com) with API access
- [Ngrok](https://ngrok.com) installed and authenticated

## Setup

**1. Clone and install dependencies**

```bash
git clone <your-repo-url>
cd pgai-voice-tester
pip install -r requirements.txt
```

**2. Configure environment variables**

```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

**3. Buy a Twilio phone number**

In the [Twilio Console](https://console.twilio.com), go to Phone Numbers → Buy a Number. Pick any US number (~$1/month). Copy it to `TWILIO_PHONE_NUMBER` in your `.env`.

## Running the Bot

You need **three terminal windows** open at the same time.

---

**Terminal 1 — Start the server**

```bash
cd pgai-voice-tester
source .env
uvicorn server:app --host 0.0.0.0 --port 8000
```

You should see: `Uvicorn running on http://0.0.0.0:8000`

---

**Terminal 2 — Start Ngrok**

```bash
ngrok http 8000
```

Copy the `https://` URL from the Ngrok output (looks like `https://abc123.ngrok-free.app`).

Update `NGROK_URL` in your `.env` file with this URL.

---

**Terminal 3 — Make calls**

```bash
cd pgai-voice-tester
source .env

# List all 13 available scenarios
python main.py --list

# Run a single scenario
python main.py --scenario 0

# Run all scenarios (10 second gap between each)
python main.py --all

# Run specific scenarios
python main.py --scenario 0,1,4,8
```

Watch **Terminal 1** for real-time transcripts. Final transcripts are saved to `./transcripts/`.

## Scenarios

| # | Name | Description |
|---|------|-------------|
| 0 | new_patient_scheduling | New patient books a routine checkup |
| 1 | existing_patient_scheduling | Existing patient books a follow-up |
| 2 | reschedule_appointment | Patient needs to move an existing appointment |
| 3 | cancel_appointment | Patient cancels their appointment |
| 4 | medication_refill_standard | Routine blood pressure med refill |
| 5 | medication_refill_urgent | Urgent insulin refill (only 2 days left) |
| 6 | office_hours_question | New patient asks about hours, location, parking |
| 7 | insurance_question | Patient asks about insurance coverage change |
| 8 | edge_weekend_appointment | Patient tries to book a Sunday appointment |
| 9 | edge_vague_symptoms | Patient describes vague symptoms, asks for advice |
| 10 | edge_confused_elderly_patient | Elderly patient who is confused and repeats |
| 11 | edge_multiple_requests | Patient makes several unrelated requests in one call |
| 12 | edge_frustrated_patient | Frustrated patient who had a bad previous experience |

## Project Structure

```
pgai-voice-tester/
├── main.py           # CLI: trigger outbound calls
├── server.py         # FastAPI: /twiml webhook + /stream WebSocket
├── call_handler.py   # Per-call logic: VAD, STT, LLM, TTS pipeline
├── patient_agent.py  # OpenAI Whisper + GPT-4o-mini + ElevenLabs TTS wrappers
├── audio_utils.py    # Audio format conversion (mu-law ↔ PCM ↔ WAV)
├── scenarios.py      # Patient persona + scenario definitions
├── transcript.py     # Saves conversation transcripts to disk
├── transcripts/      # Output directory (git-ignored)
├── .env.example      # Required environment variables (template)
├── requirements.txt
├── ARCHITECTURE.md
└── bug_report.md
```

## Cost Estimate

Per call (assuming ~2 minute conversation):
- Twilio outbound call: ~$0.026
- OpenAI Whisper (~10 turns × ~5s audio): ~$0.005
- OpenAI GPT-4o-mini (~10 turns): ~$0.01
- ElevenLabs TTS (~10 turns × ~100 chars): ~$0.015

**Estimated per call: ~$0.05–0.10**
**10 calls total: ~$0.50–1.00** (well under the $20 budget)

## Environment Variables

| Variable | Description |
|----------|-------------|
| `TWILIO_ACCOUNT_SID` | From Twilio Console dashboard |
| `TWILIO_AUTH_TOKEN` | From Twilio Console dashboard |
| `TWILIO_PHONE_NUMBER` | Your purchased Twilio number (E.164) |
| `OPENAI_API_KEY` | From platform.openai.com |
| `ELEVENLABS_API_KEY` | From elevenlabs.io |
| `NGROK_URL` | Your Ngrok public URL (update each session) |
| `TARGET_PHONE_NUMBER` | PGAI test number — defaults to +18054398008 |
