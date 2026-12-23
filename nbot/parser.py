from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Command:
    intent: str
    raw: str
    args: dict = field(default_factory=dict)
    needs_confirm: bool = False
    confirm_prompt: str = ""


PREFIXES = (
    r"^(please|hey n[- ]?bot|n[- ]?bot|ok n[- ]?bot|okay n[- ]?bot|"
    r"can you|could you|would you|will you)\s+"
)

FILLER_SUFFIXES = (
    r"\s+(please|for me|now|thanks|thank you)$"
)


def parse(raw: str) -> Command:
    original = raw.strip()
    if not original:
        return Command("unknown", original)

    text = normalize(original)

    simple = {
        "help": ("help", "what can you do", "commands", "what can you do for me"),
        "exit_app": ("exit", "quit", "goodbye", "stop", "close nbot", "quit nbot", "exit nbot"),
        "confirm": ("confirm", "yes", "do it", "proceed", "yes confirm"),
        "cancel": ("cancel", "no", "never mind", "nevermind", "stop that"),
        "time": ("what time is it", "what's the time", "whats the time", "time"),
        "date": ("what's the date", "whats the date", "what day is it", "date", "today's date"),
        "status": ("system status", "status", "how's the system", "how is the system", "battery", "battery status"),
        "screenshot": ("screenshot", "take a screenshot", "take screenshot", "capture the screen"),
        "mute": ("mute", "mute volume", "mute the volume", "silence"),
        "unmute": ("unmute", "unmute volume", "unmute the volume"),
        "volume_up": ("volume up", "increase volume", "louder", "turn it up", "turn up the volume"),
        "volume_down": ("volume down", "decrease volume", "quieter", "turn it down", "turn down the volume"),
        "volume_query": ("what's the volume", "whats the volume", "volume level"),
        "brightness_up": ("brightness up", "increase brightness", "brighter"),
        "brightness_down": ("brightness down", "decrease brightness", "dimmer", "dim the screen"),
        "lock": ("lock", "lock the pc", "lock the computer", "lock screen", "lock the screen"),
        "sleep": ("sleep", "go to sleep", "sleep the pc", "put the computer to sleep"),
        "shutdown": ("shutdown", "shut down", "shut down the pc", "shut down the computer", "power off"),
        "restart": ("restart", "reboot", "restart the pc", "restart the computer"),
        "logoff": ("log off", "sign out", "log out"),
        "cancel_shutdown": ("cancel shutdown", "abort shutdown", "stop shutdown"),
        "empty_recycle": ("empty recycle bin", "empty the recycle bin", "clear recycle bin"),
        "minimize": ("minimize", "minimize window", "minimize this window", "minimize the window"),
        "maximize": ("maximize", "maximize window", "maximize this window", "maximize the window"),
        "restore": ("restore", "restore window", "restore the window"),
        "close_window": ("close window", "close this window", "close the window", "close this"),
        "show_desktop": ("show desktop", "show the desktop", "desktop"),
        "list_windows": ("list windows", "what windows are open", "open windows", "what's open"),
        "click": ("click", "left click", "click here"),
        "double_click": ("double click", "double-click"),
        "right_click": ("right click", "right-click"),
        "scroll_up": ("scroll up",),
        "scroll_down": ("scroll down",),
        "read_clipboard": ("read clipboard", "what's on the clipboard", "whats on the clipboard", "clipboard"),
    }

    for intent, phrases in simple.items():
        if text in phrases:
            command = Command(intent, original)
            if intent in {"sleep", "shutdown", "restart", "logoff", "empty_recycle"}:
                command.needs_confirm = True
                command.confirm_prompt = f"Say confirm to {intent.replace('_', ' ')}."
            return command

    hotkeys = {
        "copy": ("copy", "copy that", "copy this"),
        "paste": ("paste", "paste that"),
        "cut": ("cut", "cut that"),
        "undo": ("undo", "undo that"),
        "redo": ("redo", "redo that"),
        "save": ("save", "save this", "save the file"),
        "select all": ("select all",),
        "find": ("find", "search this page"),
        "new tab": ("new tab", "open a new tab"),
        "close tab": ("close tab", "close this tab"),
        "reopen tab": ("reopen tab", "restore tab"),
        "refresh": ("refresh", "reload", "refresh the page"),
        "go back": ("go back", "back"),
        "go forward": ("go forward", "forward"),
        "zoom in": ("zoom in",),
        "zoom out": ("zoom out",),
        "reset zoom": ("reset zoom",),
        "full screen": ("full screen", "fullscreen"),
        "next window": ("next window", "alt tab", "switch window"),
        "task view": ("task view",),
        "snap left": ("snap left", "snap window left"),
        "snap right": ("snap right", "snap window right"),
        "action center": ("action center", "notifications"),
        "clipboard history": ("clipboard history",),
    }
    for name, phrases in hotkeys.items():
        if text in phrases:
            return Command("hotkey", original, {"name": name})

    match = re.match(r"^(type|write|dictate|enter text)\s+(.+)$", original, re.I)
    if match:
        typed = match.group(2).strip()
        typed = re.sub(r"\s+(please|for me)$", "", typed, flags=re.I)
        return Command("type_text", original, {"text": typed})

    match = re.match(r"^(press|hit|tap)\s+(.+)$", text)
    if match:
        return Command("press_key", original, {"keys": match.group(2)})

    match = re.match(r"^(click|double click|right click)\s+(at\s+)?(\d+)\s+(\d+)$", text)
    if match:
        kind = "left"
        if match.group(1).startswith("double"):
            kind = "double"
        elif match.group(1).startswith("right"):
            kind = "right"
        return Command("click", original, {"kind": kind, "x": int(match.group(3)), "y": int(match.group(4))})

    match = re.match(r"^(move mouse|move the mouse)\s+(to\s+)?(\d+)\s+(\d+)$", text)
    if match:
        return Command("move_mouse", original, {"x": int(match.group(3)), "y": int(match.group(4))})

    match = re.match(r"^(set volume to|volume to|volume)\s+(\d+)\s*(percent|%)?$", text)
    if match:
        return Command("set_volume", original, {"percent": int(match.group(2))})

    match = re.match(r"^(set brightness to|brightness to|brightness)\s+(\d+)\s*(percent|%)?$", text)
    if match:
        return Command("set_brightness", original, {"percent": int(match.group(2))})

    match = re.match(r"^(switch to|focus|go to window|bring up)\s+(.+)$", text)
    if match:
        return Command("focus_window", original, {"query": match.group(2)})

    match = re.match(r"^(search for|search|google|look up)\s+(.+)$", text)
    if match:
        return Command("search", original, {"query": match.group(2)})

    match = re.match(r"^(go to|open website|browse to)\s+(.+)$", text)
    if match:
        return Command("open", original, {"target": match.group(2)})

    match = re.match(r"^(create folder|make folder|new folder)\s+(.+)$", text)
    if match:
        return Command("create_folder", original, {"name": match.group(2)})

    match = re.match(r"^(open folder|open the folder)\s+(.+)$", text)
    if match:
        return Command("open", original, {"target": match.group(2)})

    match = re.match(r"^(run command|execute)\s+(.+)$", original, re.I)
    if match:
        command = Command("run_command", original, {"command": match.group(2).strip()}, needs_confirm=True)
        command.confirm_prompt = f"Say confirm to run: {command.args['command']}"
        return command

    match = re.match(r"^(open|launch|start|run)\s+(.+)$", text)
    if match:
        return Command("open", original, {"target": match.group(2)})

    match = re.match(r"^(close|quit|kill|exit)\s+(.+)$", text)
    if match:
        target = match.group(2)
        if target in {"nbot", "n bot", "n-bot"}:
            return Command("exit_app", original)
        return Command("close_app", original, {"name": target})

    return Command("unknown", original)


def normalize(text: str) -> str:
    value = text.strip().lower()
    value = value.replace("’", "'")
    value = re.sub(r"[?!.,]+$", "", value)
    changed = True
    while changed:
        changed = False
        updated = re.sub(PREFIXES, "", value).strip()
        if updated != value:
            value = updated
            changed = True
        updated = re.sub(FILLER_SUFFIXES, "", value).strip()
        if updated != value:
            value = updated
            changed = True
    value = re.sub(r"\s+", " ", value)
    return value
