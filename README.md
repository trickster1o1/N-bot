# N-Bot

N-Bot is a local Windows assistant. You hold **F8**, speak a command, and it controls apps, windows, typing, volume, and other system actions on this PC.

Speech recognition uses the internet. The assistant runs only while you start it.

## Setup

Python 3.14 is already available on this machine as `py`.

```bat
run.bat
```

The first launch creates `.venv`, installs packages, and starts N-Bot.

Manual setup:

```bat
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m nbot
```

Allow microphone access if Windows asks. If the microphone is muted, N-Bot unmutes it at startup. If the wrong mic is chosen, run `--list-mics` and then `--mic` with that index.

## How to use

1. Start N-Bot.
2. Hold **F8**.
3. Speak a command.
4. Release **F8**.

You can also type a command in the console and press Enter.

Useful launch options:

```bat
.venv\Scripts\python.exe -m nbot --text
.venv\Scripts\python.exe -m nbot --once "what time is it"
.venv\Scripts\python.exe -m nbot --list-mics
.venv\Scripts\python.exe -m nbot --mic 33
.venv\Scripts\python.exe -m nbot --no-speak
```

## Example commands

- `open chrome`
- `open downloads`
- `open youtube`
- `close notepad`
- `switch to chrome`
- `minimize`
- `maximize`
- `close this window`
- `list windows`
- `type hello from nbot`
- `press enter`
- `copy` / `paste` / `undo` / `save`
- `click` / `right click` / `scroll down`
- `volume up` / `set volume to 40` / `mute`
- `screenshot`
- `search for weather today`
- `what time is it`
- `system status`
- `lock`
- `sleep` then `confirm`
- `shutdown` then `confirm`
- `cancel shutdown`
- `help`
- `exit`

Shutdown, restart, sleep, sign-out, emptying the Recycle Bin, and `run command ...` wait for you to say **confirm**.

## Safety

- N-Bot only acts after you hold F8 or type a command.
- Destructive actions need a second confirmation.
- Move the mouse to a screen corner to abort PyAutoGUI mouse and keyboard actions.
- Commands are logged in `logs/nbot.log`.

## Limits

This first version matches spoken phrases to a command list. It does not freely operate every part of Windows the way a person would. If a phrase is missed, type it or say `help`.
