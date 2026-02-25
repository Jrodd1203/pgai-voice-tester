"""
FastAPI server — the bridge between Twilio and our bot logic.

Two endpoints:

  POST /twiml
    Twilio calls this when our outbound call connects.
    We return TwiML that opens a bidirectional audio stream (WebSocket).

  WS /stream
    Twilio opens this WebSocket and streams mu-law audio both ways.
    We hand each message to CallHandler which runs the VAD → STT → LLM → TTS
    pipeline and writes audio back into the socket.

How Ngrok fits in:
    Twilio needs a public URL for both endpoints.
    Ngrok creates a tunnel: internet → localhost:8000.
    Set NGROK_URL in .env before making calls.
"""

import json
import os

import uvicorn
from fastapi import FastAPI, WebSocket
from fastapi.requests import Request
from fastapi.responses import Response

from call_handler import CallHandler
from scenarios import SCENARIOS, Scenario
from transcript import TranscriptLogger


app = FastAPI(title="PGAI Voice Stress Tester")


# ── TwiML webhook ─────────────────────────────────────────────────────────────

@app.post("/twiml")
async def twiml(request: Request):
    """
    Twilio POSTs here when the outbound call is answered.
    We read the scenario index from the query string (set by main.py when
    creating the call) and return TwiML that opens a Media Stream.

    The <Connect><Stream> TwiML tells Twilio to keep the call alive and
    route all audio through the WebSocket at /stream.
    """
    scenario_index = int(request.query_params.get("scenario", 0))
    call_sid = (await request.form()).get("CallSid", "unknown")

    ngrok_url: str = os.environ["NGROK_URL"]
    # Build the wss:// URL for the WebSocket stream
    ws_host = ngrok_url.replace("https://", "").replace("http://", "")

    twiml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Connect>
        <Stream url="wss://{ws_host}/stream">
            <Parameter name="scenario" value="{scenario_index}" />
        </Stream>
    </Connect>
</Response>"""

    return Response(content=twiml_response, media_type="application/xml")


# ── WebSocket stream handler ──────────────────────────────────────────────────

@app.websocket("/stream")
async def stream_websocket(websocket: WebSocket):
    """
    Twilio opens this WebSocket after receiving the <Stream> TwiML.
    Audio flows in both directions:
      Twilio → server : mu-law audio from the PGAI agent (and background)
      server → Twilio : mu-law audio of our patient bot's replies
    """
    await websocket.accept()

    # Wait for the 'start' event, which carries our custom parameters and callSid.
    # This is the correct Twilio way to pass data — query params are not reliable
    # for Media Stream WebSockets.
    scenario_index = 0
    call_sid = "unknown"

    while True:
        raw = await websocket.receive_text()
        data = json.loads(raw)
        if data.get("event") == "start":
            start = data["start"]
            call_sid = start.get("callSid", "unknown")
            custom = start.get("customParameters", {})
            scenario_index = int(custom.get("scenario", 0))
            break
        if data.get("event") == "stop":
            return  # Call ended before start event

    scenario_index = max(0, min(scenario_index, len(SCENARIOS) - 1))
    scenario: Scenario = SCENARIOS[scenario_index]

    print(f"\n{'='*60}")
    print(f"  Call connected | SID: {call_sid[:8]}...")
    print(f"  Scenario: {scenario.name}")
    print(f"{'='*60}")

    logger = TranscriptLogger(call_sid, scenario.name)
    handler = CallHandler(scenario, logger)

    # Re-process the start event so CallHandler captures the streamSid
    await handler.handle_message(raw, websocket)

    try:
        while True:
            message = await websocket.receive_text()
            should_continue = await handler.handle_message(message, websocket)
            if not should_continue:
                break
    except Exception as exc:
        print(f"  WebSocket error: {exc}")
    finally:
        logger.save()
        print(f"  Call {call_sid[:8]}... ended.\n")


# ── Dev server entry point ────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False)
