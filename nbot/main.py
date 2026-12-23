from __future__ import annotations

import argparse
import sys
import threading
from datetime import datetime

from nbot.config import APP_NAME, HOTKEY_NAME, LOG_DIR
from nbot.engine import HELP_TEXT, Engine
from nbot.ptt import PushToTalk
from nbot.speech import Microphone, Speaker


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Control Windows with voice commands.")
    parser.add_argument("--text", action="store_true", help="Type commands instead of using the microphone.")
    parser.add_argument("--once", metavar="COMMAND", help="Run one command and exit.")
    parser.add_argument("--list-mics", action="store_true", help="List microphone devices and exit.")
    parser.add_argument("--mic", type=int, help="Microphone device index from --list-mics.")
    parser.add_argument("--no-speak", action="store_true", help="Print replies without speaking them.")
    parser.add_argument("--cli", action="store_true", help="Use the old console interface.")
    args = parser.parse_args(argv)

    if args.list_mics:
        print(Microphone.list_devices())
        return 0

    if not args.cli and not args.text and not args.once:
        from nbot.gui import run_gui

        return run_gui(mic_index=args.mic, speak=not args.no_speak)

    engine = Engine()
    speaker = Speaker()
    if args.no_speak:
        speaker.enabled = False

    if args.once:
        reply = engine.handle_text(args.once)
        speaker.say(reply)
        log_line(args.once, reply)
        return 0

    if args.text:
        print_banner()
        speaker.say("N-Bot is ready. Type a command and press Enter.")
        return typed_loop(engine, speaker)

    microphone = Microphone(device=args.mic)
    print_banner(microphone)
    speaker.say("N-Bot is ready. Hold F8 and speak a command.")

    ptt = PushToTalk()
    ptt.start()
    typed = start_typed_thread(engine, speaker)

    try:
        while engine.running:
            if not ptt.wait_for_press(0.2):
                continue
            print("Listening... release F8 when you finish speaking.")
            audio = microphone.record_while(ptt.is_held)
            try:
                heard = microphone.transcribe(audio)
            except Exception as exc:
                speaker.say(str(exc))
                continue
            print(f"You: {heard}")
            reply = engine.handle_text(heard)
            speaker.say(reply)
            log_line(heard, reply)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        ptt.stop()
        engine.running = False
        typed.join(timeout=0.2)
    return 0


def typed_loop(engine: Engine, speaker: Speaker) -> int:
    print("Type a command and press Enter. Type exit to quit.")
    while engine.running:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        reply = engine.handle_text(text)
        speaker.say(reply)
        log_line(text, reply)
    return 0


def start_typed_thread(engine: Engine, speaker: Speaker) -> threading.Thread:
    def loop() -> None:
        while engine.running:
            try:
                text = input()
            except (EOFError, KeyboardInterrupt):
                break
            text = text.strip()
            if not text:
                continue
            reply = engine.handle_text(text)
            speaker.say(reply)
            log_line(text, reply)

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()
    return thread


def print_banner(microphone: Microphone | None = None) -> None:
    print(f"{APP_NAME} — Windows voice control")
    print(f"Hold {HOTKEY_NAME.upper()} to talk. You can also type a command and press Enter.")
    print("Say help for example commands. Move the mouse to a screen corner to abort mouse actions.")
    if microphone is not None:
        print(f"Microphone: {microphone.describe()}")
    print()
    print(HELP_TEXT)
    print()


def log_line(heard: str, reply: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    with (LOG_DIR / "nbot.log").open("a", encoding="utf-8") as handle:
        handle.write(f"{stamp}\t{heard}\t{reply.replace(chr(10), ' | ')}\n")


if __name__ == "__main__":
    sys.exit(main())
