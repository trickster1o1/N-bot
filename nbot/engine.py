from __future__ import annotations

from nbot import actions
from nbot.actions.apps import create_folder
from nbot.actions.system import (
    current_volume,
    logoff,
    now_date,
    now_time,
    read_clipboard,
    run_shell_command,
)
from nbot.parser import Command, parse


HELP_TEXT = """N-Bot commands:
  Apps: open chrome | close notepad | open downloads | open youtube
  Windows: switch to chrome | minimize | maximize | close this window | list windows
  Input: type hello | press enter | copy | paste | click | scroll down
  System: volume up | set volume to 40 | mute | screenshot | lock | sleep | shutdown
  Other: search for weather | what time is it | system status | help | exit
Hold F8 to speak. Destructive actions need a spoken confirm."""


class Engine:
    def __init__(self) -> None:
        self.pending: Command | None = None
        self.running = True

    def handle_text(self, text: str) -> str:
        command = parse(text)
        return self.handle(command)

    def handle(self, command: Command) -> str:
        if self.pending:
            if command.intent == "confirm":
                pending = self.pending
                self.pending = None
                return self.execute(pending)
            if command.intent in {"cancel", "cancel_shutdown"}:
                self.pending = None
                if command.intent == "cancel_shutdown":
                    return actions.cancel_shutdown()
                return "Cancelled."
            return "A confirmation is waiting. Say confirm or cancel."

        if command.intent == "confirm":
            return "There is nothing to confirm."
        if command.intent == "cancel":
            return "Nothing to cancel."
        if command.needs_confirm:
            self.pending = command
            return command.confirm_prompt
        return self.execute(command)

    def execute(self, command: Command) -> str:
        intent = command.intent
        args = command.args

        if intent == "help":
            return HELP_TEXT
        if intent == "exit_app":
            self.running = False
            return "Goodbye."
        if intent == "unknown":
            heard = command.raw or "nothing"
            return f"I heard '{heard}', but I do not know that command. Say help for examples."
        if intent == "time":
            return now_time()
        if intent == "date":
            return now_date()
        if intent == "status":
            return actions.system_status()
        if intent == "screenshot":
            return actions.screenshot()
        if intent == "mute":
            return actions.mute()
        if intent == "unmute":
            return actions.unmute()
        if intent == "volume_up":
            return actions.volume_delta("up")
        if intent == "volume_down":
            return actions.volume_delta("down")
        if intent == "set_volume":
            return actions.set_volume(int(args["percent"]))
        if intent == "volume_query":
            return current_volume()
        if intent == "brightness_up":
            return actions.set_brightness(direction="up")
        if intent == "brightness_down":
            return actions.set_brightness(direction="down")
        if intent == "set_brightness":
            return actions.set_brightness(percent=int(args["percent"]))
        if intent == "lock":
            return actions.lock_pc()
        if intent == "sleep":
            return actions.sleep_pc()
        if intent == "shutdown":
            return actions.shutdown(restart=False)
        if intent == "restart":
            return actions.shutdown(restart=True)
        if intent == "logoff":
            return logoff()
        if intent == "cancel_shutdown":
            return actions.cancel_shutdown()
        if intent == "empty_recycle":
            return actions.empty_recycle_bin()
        if intent == "minimize":
            return actions.window_action("minimize")
        if intent == "maximize":
            return actions.window_action("maximize")
        if intent == "restore":
            return actions.window_action("restore")
        if intent == "close_window":
            return actions.close_window()
        if intent == "show_desktop":
            return actions.show_desktop()
        if intent == "list_windows":
            return actions.list_windows()
        if intent == "focus_window":
            return actions.focus_window(args["query"])
        if intent == "hotkey":
            return actions.hotkey(args["name"])
        if intent == "type_text":
            return actions.type_text(args["text"])
        if intent == "press_key":
            return actions.press_key(args["keys"])
        if intent == "click":
            return actions.click(args.get("kind", "left"), args.get("x"), args.get("y"))
        if intent == "double_click":
            return actions.click("double")
        if intent == "right_click":
            return actions.click("right")
        if intent == "scroll_up":
            return actions.scroll("up")
        if intent == "scroll_down":
            return actions.scroll("down")
        if intent == "move_mouse":
            return actions.move_mouse(int(args["x"]), int(args["y"]))
        if intent == "open":
            return actions.open_target(args["target"])
        if intent == "close_app":
            return actions.close_app(args["name"])
        if intent == "search":
            return actions.search_web(args["query"])
        if intent == "create_folder":
            return create_folder(args["name"])
        if intent == "read_clipboard":
            return read_clipboard()
        if intent == "run_command":
            return run_shell_command(args["command"])
        return f"I do not know how to run {intent}."
