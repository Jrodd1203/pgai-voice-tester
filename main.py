"""
CLI entry point — use this to trigger outbound calls.

Usage examples:
  python main.py --list                  # Show all scenarios
  python main.py --scenario 0            # Run scenario #0
  python main.py --scenario 2            # Run scenario #2
  python main.py --all                   # Run every scenario, 10 s apart
  python main.py --scenario 0,1,4        # Run specific scenarios

The server (server.py) must already be running before you call this script.
"""

import argparse
import os
import time

from twilio.rest import Client

from scenarios import SCENARIOS


def make_call(scenario_index: int, twilio_client: Client) -> str:
    """
    Instruct Twilio to place an outbound call to the PGAI test line.

    Twilio will:
      1. Dial +1-805-439-8008
      2. When answered, POST to our /twiml endpoint (via Ngrok)
      3. Follow the returned TwiML (open a Media Stream to /stream)

    Returns the Twilio call SID.
    """
    scenario = SCENARIOS[scenario_index]
    ngrok_url = os.environ["NGROK_URL"]
    from_number = os.environ["TWILIO_PHONE_NUMBER"]
    test_number = os.environ.get("TARGET_PHONE_NUMBER", "+18054398008")

    webhook_url = f"{ngrok_url}/twiml?scenario={scenario_index}"

    print(f"\nDialing {test_number} | Scenario [{scenario_index}]: {scenario.name}")
    print(f"  Description : {scenario.description}")
    print(f"  Webhook     : {webhook_url}")

    call = twilio_client.calls.create(
        to=test_number,
        from_=from_number,
        url=webhook_url,
        method="POST",
        # Limit call length to 5 minutes as a safety guard
        time_limit=300,
        record=True,
    )

    print(f"  Call SID    : {call.sid}")
    return call.sid


def list_scenarios():
    print("\nAvailable scenarios:")
    for i, s in enumerate(SCENARIOS):
        print(f"  [{i:2d}] {s.name}")
        print(f"        {s.description}")
    print()


def parse_scenario_arg(value: str) -> list[int]:
    """Parse '0', '0,1,2', or 'all' into a list of indices."""
    if value.lower() == "all":
        return list(range(len(SCENARIOS)))
    indices = []
    for part in value.split(","):
        idx = int(part.strip())
        if 0 <= idx < len(SCENARIOS):
            indices.append(idx)
        else:
            print(f"  Warning: scenario index {idx} out of range, skipping.")
    return indices


def main():
    parser = argparse.ArgumentParser(
        description="PGAI voice stress tester — make outbound test calls"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--scenario",
        metavar="N",
        help="Scenario index to run (e.g. 0) or comma-separated list (e.g. 0,1,4)",
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Run all scenarios sequentially",
    )
    group.add_argument(
        "--list",
        action="store_true",
        help="List all available scenarios and exit",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=10,
        metavar="SECONDS",
        help="Seconds to wait between calls when running multiple (default: 10)",
    )
    args = parser.parse_args()

    if args.list:
        list_scenarios()
        return

    # Validate required env vars
    required_vars = [
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_PHONE_NUMBER",
        "NGROK_URL",
        "OPENAI_API_KEY",
    ]
    missing = [v for v in required_vars if not os.environ.get(v)]
    if missing:
        print(f"ERROR: Missing required environment variables: {', '.join(missing)}")
        print("Copy .env.example to .env, fill in the values, then run: source .env")
        raise SystemExit(1)

    twilio_client = Client(
        os.environ["TWILIO_ACCOUNT_SID"],
        os.environ["TWILIO_AUTH_TOKEN"],
    )

    if args.all:
        indices = list(range(len(SCENARIOS)))
    else:
        indices = parse_scenario_arg(args.scenario)

    if not indices:
        print("No valid scenario indices provided.")
        raise SystemExit(1)

    for i, idx in enumerate(indices):
        make_call(idx, twilio_client)
        if i < len(indices) - 1:
            print(f"  Waiting {args.delay}s before next call...")
            time.sleep(args.delay)

    print(f"\nAll {len(indices)} call(s) initiated.")
    print("Watch server.py output for real-time transcripts.")
    print("Transcripts saved to ./transcripts/")


if __name__ == "__main__":
    # Load .env if present (simple approach without python-dotenv)
    env_file = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(), value.strip())

    main()
