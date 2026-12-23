from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

from nbot.parser import Command, normalize, parse

CHAT_REPLIES = {
    "hello": "Hi. Click me or hold F8, then tell me what you need.",
    "how_are_you": "I'm ready. What should I do?",
    "who_are_you": "I'm N-Bot. I can open apps, control windows, type, and change system settings.",
    "thanks": "You're welcome.",
}

FREEFORM_FILLERS = (
    r"^(hi|hello|hey|yo|ok|okay|please|kindly)\s+",
    r"^(i want you to|i need you to|i would like you to|i'd like you to|"
    r"i want to|i need to|i wanna|i'm trying to|i am trying to|"
    r"can you|could you|would you|will you|please)\s+",
    r"\s+(for me|right now|real quick|please|thanks|thank you)$",
)


def understand(raw: str) -> Command:
    original = raw.strip()
    if not original:
        return Command("unknown", original)

    direct = parse(original)
    if direct.intent != "unknown":
        return direct

    chat = match_chat(original)
    if chat:
        return chat

    relaxed = parse(relax(original))
    if relaxed.intent != "unknown":
        relaxed.raw = original
        return relaxed

    freeform = interpret_freeform(original)
    if freeform.intent != "unknown":
        return freeform

    llm = llm_understand(original)
    if llm:
        return llm

    return Command("unknown", original)


def match_chat(raw: str) -> Command | None:
    text = normalize(raw)
    greetings = {"hi", "hello", "hey", "hey there", "good morning", "good evening", "good afternoon"}
    if text in greetings:
        return Command("chat", raw, {"reply": CHAT_REPLIES["hello"]})
    if text in {"how are you", "how's it going", "hows it going", "what's up", "whats up"}:
        return Command("chat", raw, {"reply": CHAT_REPLIES["how_are_you"]})
    if text in {"who are you", "what are you", "your name", "what's your name", "whats your name"}:
        return Command("chat", raw, {"reply": CHAT_REPLIES["who_are_you"]})
    if text in {"thanks", "thank you", "thank you so much", "thanks a lot"}:
        return Command("chat", raw, {"reply": CHAT_REPLIES["thanks"]})
    return None


def relax(raw: str) -> str:
    value = raw.strip()
    changed = True
    while changed:
        changed = False
        for pattern in FREEFORM_FILLERS:
            updated = re.sub(pattern, "", value, flags=re.I).strip()
            if updated != value:
                value = updated
                changed = True
    return value or raw


def interpret_freeform(raw: str) -> Command:
    text = normalize(relax(raw))
    if not text:
        return Command("unknown", raw)

    if re.search(r"\b(shut\s*down|power off)\b", text):
        return confirmable("shutdown", raw, "Say confirm to shutdown.")
    if re.search(r"\b(restart|reboot)\b", text):
        return confirmable("restart", raw, "Say confirm to restart.")
    if re.search(r"\b(go to sleep|put .+ to sleep|sleep the (pc|computer))\b", text) or text == "sleep":
        return confirmable("sleep", raw, "Say confirm to sleep.")
    if re.search(r"\b(lock( the)? (pc|computer|screen)|lock screen)\b", text) or text == "lock":
        return Command("lock", raw)
    if re.search(r"\b(sign out|log off|log out)\b", text):
        return confirmable("logoff", raw, "Say confirm to logoff.")

    if re.search(r"\b(too loud|turn( it| the volume)? down|volume down|quieter|lower the volume)\b", text):
        return Command("volume_down", raw)
    if re.search(r"\b(too quiet|turn( it| the volume)? up|volume up|louder|increase the volume)\b", text):
        return Command("volume_up", raw)
    if re.search(r"\b(unmute)\b", text):
        return Command("unmute", raw)
    if re.search(r"\b(mute|silence)\b", text):
        return Command("mute", raw)
    match = re.search(r"\b(?:volume|sound)\s+(?:to\s+)?(\d{1,3})\b", text)
    if match:
        return Command("set_volume", raw, {"percent": int(match.group(1))})

    if re.search(r"\b(brighter|brightness up|increase brightness)\b", text):
        return Command("brightness_up", raw)
    if re.search(r"\b(dimmer|too bright|brightness down|decrease brightness)\b", text):
        return Command("brightness_down", raw)

    if re.search(r"\b(screenshot|screen shot|capture the screen)\b", text):
        return Command("screenshot", raw)
    if re.search(r"\b(what time|the time|current time)\b", text):
        return Command("time", raw)
    if re.search(r"\b(what('?s| is) the date|what day|today's date)\b", text):
        return Command("date", raw)
    if re.search(r"\b(battery|system status|how's the (pc|computer|system))\b", text):
        return Command("status", raw)

    if re.search(r"\bminimi[sz]e\b", text):
        return Command("minimize", raw)
    if re.search(r"\bmaximi[sz]e\b", text):
        return Command("maximize", raw)
    if re.search(r"\b(close this window|close the window|close this)\b", text):
        return Command("close_window", raw)
    if re.search(r"\b(show( the)? desktop)\b", text):
        return Command("show_desktop", raw)
    if re.search(r"\b(what windows|list windows|what's open|whats open)\b", text):
        return Command("list_windows", raw)

    match = re.search(r"\b(?:switch to|focus|bring up|go to window)\s+(.+)$", text)
    if match:
        return Command("focus_window", raw, {"query": match.group(1)})

    match = re.search(r"\b(?:search for|search|google|look up|find)\s+(.+)$", text)
    if match:
        return Command("search", raw, {"query": match.group(1)})

    match = re.search(r"\b(?:type|write|dictate)\s+(.+)$", raw, re.I)
    if match:
        return Command("type_text", raw, {"text": match.group(1).strip()})

    match = re.search(r"\b(?:open|launch|start|pull up|bring up)\s+(.+)$", text)
    if match:
        return Command("open", raw, {"target": clean_target(match.group(1))})

    match = re.search(r"\b(?:go to|take me to|browse to)\s+(.+)$", text)
    if match:
        return Command("open", raw, {"target": clean_target(match.group(1))})

    match = re.search(r"\b(?:close|quit|kill)\s+(.+)$", text)
    if match:
        target = clean_target(match.group(1))
        if target in {"nbot", "n bot", "n-bot"}:
            return Command("exit_app", raw)
        return Command("close_app", raw, {"name": target})

    if text in {"scroll down", "go down"}:
        return Command("scroll_down", raw)
    if text in {"scroll up", "go up"}:
        return Command("scroll_up", raw)
    if "copy" in text:
        return Command("hotkey", raw, {"name": "copy"})
    if "paste" in text:
        return Command("hotkey", raw, {"name": "paste"})

    return Command("unknown", raw)


def confirmable(intent: str, raw: str, prompt: str) -> Command:
    command = Command(intent, raw, needs_confirm=True)
    command.confirm_prompt = prompt
    return command


def clean_target(value: str) -> str:
    value = re.sub(r"\b(app|application|window|for me|please)\b", "", value)
    return re.sub(r"\s+", " ", value).strip()


def llm_understand(raw: str) -> Command | None:
    groq = os.getenv("GROQ_API_KEY")
    openai = os.getenv("OPENAI_API_KEY")
    if groq:
        url = "https://api.groq.com/openai/v1/chat/completions"
        model = os.getenv("NBOT_LLM_MODEL", "llama-3.1-8b-instant")
        key = groq
    elif openai:
        url = "https://api.openai.com/v1/chat/completions"
        model = os.getenv("NBOT_LLM_MODEL", "gpt-4o-mini")
        key = openai
    else:
        return None

    prompt = {
        "role": "user",
        "content": (
            "Map this user request to one JSON object and nothing else. "
            "Keys: intent, args, reply. "
            "intent must be one of: chat, open, close_app, search, type_text, "
            "focus_window, volume_up, volume_down, set_volume, mute, unmute, "
            "screenshot, time, date, status, minimize, maximize, close_window, "
            "lock, sleep, shutdown, restart, help, exit_app, unknown. "
            "Use chat for conversation. Put spoken reply text in reply for chat. "
            f"User said: {raw}"
        ),
    }
    body = json.dumps(
        {
            "model": model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": "You convert speech into JSON commands."},
                prompt,
            ],
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            payload = json.loads(response.read().decode("utf-8"))
        content = payload["choices"][0]["message"]["content"]
        data = json.loads(_extract_json(content))
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError, IndexError):
        return None

    intent = str(data.get("intent") or "unknown")
    args = data.get("args") if isinstance(data.get("args"), dict) else {}
    if intent == "chat":
        reply = str(data.get("reply") or "Okay.")
        return Command("chat", raw, {"reply": reply})
    command = Command(intent, raw, args)
    if intent in {"sleep", "shutdown", "restart", "logoff", "empty_recycle", "run_command"}:
        command.needs_confirm = True
        command.confirm_prompt = f"Say confirm to {intent.replace('_', ' ')}."
    return command


def _extract_json(text: str) -> str:
    match = re.search(r"\{.*\}", text, re.S)
    return match.group(0) if match else text
