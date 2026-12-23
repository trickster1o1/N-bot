from nbot.parser import parse


def test_open_app():
    command = parse("please open chrome")
    assert command.intent == "open"
    assert command.args["target"] == "chrome"


def test_type_keeps_original_text():
    command = parse("type Hello World")
    assert command.intent == "type_text"
    assert command.args["text"] == "Hello World"


def test_shutdown_needs_confirm():
    command = parse("shut down the computer")
    assert command.intent == "shutdown"
    assert command.needs_confirm is True


def test_volume_percent():
    command = parse("set volume to 35 percent")
    assert command.intent == "set_volume"
    assert command.args["percent"] == 35


def test_switch_window():
    command = parse("switch to visual studio")
    assert command.intent == "focus_window"
    assert command.args["query"] == "visual studio"


def test_hotkey_copy():
    command = parse("copy that")
    assert command.intent == "hotkey"
    assert command.args["name"] == "copy"


def test_unknown():
    command = parse("make me a sandwich")
    assert command.intent == "unknown"


def test_run_command_needs_confirm():
    command = parse("run command echo hello")
    assert command.intent == "run_command"
    assert command.needs_confirm is True
    assert command.args["command"] == "echo hello"
