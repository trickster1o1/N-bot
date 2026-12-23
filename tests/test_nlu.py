from nbot.nlu import understand


def test_natural_open():
    command = understand("hey can you open google chrome for me please")
    assert command.intent == "open"
    assert "chrome" in command.args["target"]


def test_natural_volume():
    command = understand("it's too loud, turn it down")
    assert command.intent == "volume_down"


def test_natural_search():
    command = understand("could you look up weather today")
    assert command.intent == "search"
    assert "weather" in command.args["query"]


def test_chat_greeting():
    command = understand("hello")
    assert command.intent == "chat"


def test_natural_time():
    command = understand("do you know what time it is right now?")
    assert command.intent == "time"


def test_exact_command_still_works():
    command = understand("open notepad")
    assert command.intent == "open"
    assert command.args["target"] == "notepad"
