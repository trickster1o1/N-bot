from __future__ import annotations

import pyautogui
import pyperclip

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05

KEY_ALIASES = {
    "enter": "enter",
    "return": "enter",
    "escape": "esc",
    "esc": "esc",
    "tab": "tab",
    "space": "space",
    "spacebar": "space",
    "backspace": "backspace",
    "delete": "delete",
    "del": "delete",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
    "home": "home",
    "end": "end",
    "page up": "pageup",
    "page down": "pagedown",
    "control": "ctrl",
    "ctrl": "ctrl",
    "alt": "alt",
    "shift": "shift",
    "windows": "win",
    "win": "win",
    "command": "win",
}

for index in range(1, 13):
    KEY_ALIASES[f"f{index}"] = f"f{index}"


HOTKEY_ALIASES = {
    "copy": ("ctrl", "c"),
    "paste": ("ctrl", "v"),
    "cut": ("ctrl", "x"),
    "undo": ("ctrl", "z"),
    "redo": ("ctrl", "y"),
    "save": ("ctrl", "s"),
    "select all": ("ctrl", "a"),
    "find": ("ctrl", "f"),
    "new tab": ("ctrl", "t"),
    "close tab": ("ctrl", "w"),
    "reopen tab": ("ctrl", "shift", "t"),
    "refresh": ("f5",),
    "reload": ("f5",),
    "go back": ("alt", "left"),
    "go forward": ("alt", "right"),
    "zoom in": ("ctrl", "="),
    "zoom out": ("ctrl", "-"),
    "reset zoom": ("ctrl", "0"),
    "full screen": ("f11",),
    "fullscreen": ("f11",),
    "next window": ("alt", "tab"),
    "alt tab": ("alt", "tab"),
    "switch window": ("alt", "tab"),
    "task view": ("win", "tab"),
    "snap left": ("win", "left"),
    "snap right": ("win", "right"),
    "action center": ("win", "a"),
    "clipboard history": ("win", "v"),
}


def type_text(text: str) -> str:
    value = text.strip()
    if not value:
        return "Tell me what to type."
    previous = None
    try:
        previous = pyperclip.paste()
    except pyperclip.PyperclipException:
        previous = None
    pyperclip.copy(value)
    pyautogui.hotkey("ctrl", "v")
    if previous is not None:
        pyperclip.copy(previous)
    return f"Typed: {value}"


def press_key(spoken: str) -> str:
    keys = parse_keys(spoken)
    if not keys:
        return f"I do not know the key {spoken}."
    if len(keys) == 1:
        pyautogui.press(keys[0])
    else:
        pyautogui.hotkey(*keys)
    return f"Pressed {' + '.join(keys)}."


def hotkey(name: str) -> str:
    keys = HOTKEY_ALIASES.get(name)
    if not keys:
        return f"I do not know the shortcut {name}."
    if len(keys) == 1:
        pyautogui.press(keys[0])
    else:
        pyautogui.hotkey(*keys)
    return name.capitalize() + "."


def click(kind: str = "left", x: int | None = None, y: int | None = None) -> str:
    if x is not None and y is not None:
        pyautogui.moveTo(x, y)
    if kind == "double":
        pyautogui.doubleClick()
        return "Double clicked."
    if kind == "right":
        pyautogui.rightClick()
        return "Right clicked."
    pyautogui.click()
    return "Clicked."


def scroll(direction: str, amount: int = 600) -> str:
    delta = amount if direction == "up" else -amount
    pyautogui.scroll(delta)
    return f"Scrolled {direction}."


def move_mouse(x: int, y: int) -> str:
    pyautogui.moveTo(x, y)
    return f"Moved the mouse to {x}, {y}."


def parse_keys(spoken: str) -> list[str]:
    cleaned = spoken.lower().replace("+", " ").replace("-", " ")
    parts = [part for part in cleaned.split() if part and part not in {"key", "the"}]
    keys: list[str] = []
    i = 0
    while i < len(parts):
        pair = " ".join(parts[i : i + 2])
        if pair in KEY_ALIASES:
            keys.append(KEY_ALIASES[pair])
            i += 2
            continue
        token = parts[i]
        if token in KEY_ALIASES:
            keys.append(KEY_ALIASES[token])
        elif len(token) == 1:
            keys.append(token)
        else:
            return []
        i += 1
    return keys
