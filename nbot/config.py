from __future__ import annotations

from pathlib import Path

APP_NAME = "N-Bot"
HOTKEY_NAME = "f8"
SAMPLE_RATE = 16_000
CHANNELS = 1
MAX_RECORD_SECONDS = 15
MIN_RECORD_SECONDS = 0.35
LANGUAGE = "en-US"
SPEECH_RATE = 195
KID_VOICE = "en-US-AnaNeural"
KID_VOICE_RATE = "+8%"
KID_VOICE_PITCH = "+12Hz"

ROOT_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT_DIR / "logs"
SCREENSHOT_DIR = Path.home() / "Pictures" / "N-Bot Screenshots"
