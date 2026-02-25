"""
Saves conversation transcripts to disk.
Each call gets its own .txt file under the transcripts/ directory.
"""

import os
from datetime import datetime
from typing import List, Dict


class TranscriptLogger:
    def __init__(self, call_sid: str, scenario_name: str):
        self.call_sid = call_sid
        self.scenario_name = scenario_name
        self.turns: List[Dict] = []
        self.start_time = datetime.now()
        os.makedirs("transcripts", exist_ok=True)

    def add_turn(self, speaker: str, text: str):
        """speaker should be 'agent' or 'patient'"""
        entry = {
            "speaker": speaker,
            "text": text.strip(),
            "timestamp": datetime.now().isoformat(),
        }
        self.turns.append(entry)
        # Also print to console so you can watch in real time
        label = "[PGAI AGENT]" if speaker == "agent" else "[OUR BOT]  "
        print(f"  {label}: {text.strip()}")

    def save(self) -> str:
        """Write the transcript to a file and return the path."""
        timestamp_str = self.start_time.strftime("%Y%m%d_%H%M%S")
        sid_short = self.call_sid[:8] if len(self.call_sid) >= 8 else self.call_sid
        filename = f"transcripts/{self.scenario_name}_{timestamp_str}_{sid_short}.txt"

        with open(filename, "w") as f:
            f.write(f"Scenario   : {self.scenario_name}\n")
            f.write(f"Call SID   : {self.call_sid}\n")
            f.write(f"Started    : {self.start_time.isoformat()}\n")
            f.write(f"Turns      : {len(self.turns)}\n")
            f.write("=" * 60 + "\n\n")

            for turn in self.turns:
                speaker_label = (
                    "PGAI AGENT" if turn["speaker"] == "agent" else "OUR BOT   "
                )
                f.write(f"[{speaker_label}]: {turn['text']}\n\n")

        print(f"\n  Transcript saved → {filename}")
        return filename
