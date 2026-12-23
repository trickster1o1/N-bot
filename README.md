# N-Bot

N-Bot is a Windows desktop assistant. A live animated character walks, blinks, and talks on screen, listens when you click it or hold **F8**, and can carry out everyday spoken requests.

Speech recognition uses the internet. The assistant runs only while you start it.

## Setup

```bat
run.bat
```

The first launch creates `.venv`, installs packages, and starts the GUI.

Allow microphone access if Windows asks. If the microphone is muted, N-Bot unmutes it at startup.

## How to use

1. Start N-Bot. The character appears and walks along the bottom of the screen.
2. Click the character, or hold **F8**.
3. Speak naturally, for example `Can you open Chrome for me?`
4. Drag the character to move it. Right-click for Talk, Type, Help, or Quit.

Useful launch options:

```bat
.venv\Scripts\python.exe -m nbot --cli
.venv\Scripts\python.exe -m nbot --text
.venv\Scripts\python.exe -m nbot --once "what time is it"
.venv\Scripts\python.exe -m nbot --list-mics
.venv\Scripts\python.exe -m nbot --no-speak
```

## Example requests

- `Can you open Chrome for me?`
- `It's too loud, turn it down.`
- `Search for weather today.`
- `Minimize this window.`
- `What time is it?`
- `Take a screenshot.`
- `Lock the computer.`
- `Shut down` then `confirm`

Shutdown, restart, sleep, sign-out, emptying the Recycle Bin, and `run command ...` wait for **confirm**.

If `GROQ_API_KEY` or `OPENAI_API_KEY` is set, N-Bot can use that model for harder phrasing. Without a key, it still understands common everyday requests.

## Safety

- N-Bot acts after you click it, hold F8, or type a request.
- Destructive actions need a second confirmation.
- Move the mouse to a screen corner to abort mouse and keyboard actions.
- Requests are logged in `logs/nbot.log`.
