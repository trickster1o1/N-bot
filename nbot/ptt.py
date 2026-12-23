from __future__ import annotations

import threading

from pynput import keyboard

from nbot.config import HOTKEY_NAME


class PushToTalk:
    def __init__(self, key_name: str = HOTKEY_NAME) -> None:
        self.key = getattr(keyboard.Key, key_name)
        self._held = threading.Event()
        self._pressed = threading.Event()
        self._listener = keyboard.Listener(on_press=self._on_press, on_release=self._on_release)

    def start(self) -> None:
        self._listener.start()

    def stop(self) -> None:
        self._listener.stop()

    def wait_for_press(self, timeout: float | None = 0.2) -> bool:
        triggered = self._pressed.wait(timeout)
        if triggered:
            self._pressed.clear()
        return triggered

    def is_held(self) -> bool:
        return self._held.is_set()

    def _on_press(self, key) -> None:
        if key == self.key and not self._held.is_set():
            self._held.set()
            self._pressed.set()

    def _on_release(self, key) -> None:
        if key == self.key:
            self._held.clear()
