from __future__ import annotations

import os
import re
import shutil
import subprocess
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus

import psutil

APP_ALIASES: dict[str, list[str]] = {
    "chrome": ["chrome", "google chrome"],
    "msedge": ["edge", "microsoft edge"],
    "firefox": ["firefox", "mozilla firefox"],
    "notepad": ["notepad"],
    "calc": ["calculator", "calc"],
    "explorer": ["file explorer", "explorer", "files", "this pc"],
    "cmd": ["command prompt", "cmd"],
    "wt": ["windows terminal", "terminal"],
    "powershell": ["powershell"],
    "taskmgr": ["task manager"],
    "mspaint": ["paint", "mspaint"],
    "snippingtool": ["snipping tool", "snip"],
    "control": ["control panel"],
    "ms-settings:": ["settings", "windows settings"],
    "code": ["vscode", "vs code", "visual studio code", "code"],
    "winword": ["word", "microsoft word"],
    "excel": ["excel", "microsoft excel"],
    "powerpnt": ["powerpoint", "microsoft powerpoint"],
    "outlook": ["outlook"],
    "spotify": ["spotify"],
    "discord": ["discord"],
    "steam": ["steam"],
}

PROCESS_ALIASES: dict[str, list[str]] = {
    "chrome": ["chrome.exe"],
    "edge": ["msedge.exe"],
    "firefox": ["firefox.exe"],
    "notepad": ["notepad.exe"],
    "calculator": ["calculatorapp.exe", "calc.exe"],
    "explorer": ["explorer.exe"],
    "terminal": ["windowsterminal.exe", "wt.exe"],
    "cmd": ["cmd.exe"],
    "powershell": ["powershell.exe", "pwsh.exe"],
    "paint": ["mspaint.exe"],
    "vscode": ["code.exe"],
    "word": ["winword.exe"],
    "excel": ["excel.exe"],
    "spotify": ["spotify.exe"],
    "discord": ["discord.exe"],
    "steam": ["steam.exe"],
}

SITE_ALIASES: dict[str, str] = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "chatgpt": "https://chatgpt.com",
    "maps": "https://maps.google.com",
    "drive": "https://drive.google.com",
    "reddit": "https://www.reddit.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "netflix": "https://www.netflix.com",
    "wikipedia": "https://www.wikipedia.org",
}

FOLDER_ALIASES: dict[str, Path] = {
    "desktop": Path.home() / "Desktop",
    "documents": Path.home() / "Documents",
    "downloads": Path.home() / "Downloads",
    "pictures": Path.home() / "Pictures",
    "music": Path.home() / "Music",
    "videos": Path.home() / "Videos",
    "home": Path.home(),
    "user folder": Path.home(),
}

START_MENU_ROOTS = [
    Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
    Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
]

URL_RE = re.compile(r"^(https?://)?([a-z0-9-]+\.)+[a-z]{2,}(/\S*)?$", re.I)


def open_target(name: str) -> str:
    target = name.strip()
    if not target:
        return "Tell me what to open."

    lowered = target.lower()

    if lowered in FOLDER_ALIASES:
        return open_folder(FOLDER_ALIASES[lowered])

    if lowered in SITE_ALIASES:
        webbrowser.open(SITE_ALIASES[lowered])
        return f"Opening {target}."

    if looks_like_url(lowered):
        url = lowered if lowered.startswith("http") else f"https://{lowered}"
        webbrowser.open(url)
        return f"Opening {url}."

    folder = Path(os.path.expandvars(os.path.expanduser(target)))
    if folder.exists():
        return open_folder(folder)

    launched = launch_app(lowered)
    if launched:
        return f"Opening {target}."

    shortcut = find_shortcut(lowered)
    if shortcut:
        os.startfile(shortcut)  # type: ignore[attr-defined]
        return f"Opening {shortcut.stem}."

    try:
        os.startfile(target)  # type: ignore[attr-defined]
        return f"Opening {target}."
    except OSError:
        pass

    try:
        subprocess.Popen(["cmd", "/c", "start", "", target], shell=False)
        return f"Trying to open {target}."
    except OSError:
        return f"I could not find {target}."


def open_folder(path: Path) -> str:
    if not path.exists():
        return f"{path} does not exist."
    os.startfile(path)  # type: ignore[attr-defined]
    return f"Opening {path.name or path}."


def create_folder(name: str) -> str:
    raw = name.strip()
    if not raw:
        return "Tell me the folder name."
    path = Path(os.path.expandvars(os.path.expanduser(raw)))
    if not path.is_absolute():
        path = Path.home() / "Desktop" / raw
    path.mkdir(parents=True, exist_ok=True)
    os.startfile(path)  # type: ignore[attr-defined]
    return f"Created {path}."


def launch_app(name: str) -> bool:
    executable = resolve_executable(name)
    if not executable:
        return False
    if executable.endswith(":"):
        os.startfile(executable)  # type: ignore[attr-defined]
        return True
    if shutil.which(executable) or Path(executable).exists():
        subprocess.Popen([executable], shell=False)
        return True
    subprocess.Popen(["cmd", "/c", "start", "", executable], shell=False)
    return True


def resolve_executable(name: str) -> str | None:
    for exe, aliases in APP_ALIASES.items():
        if name == exe or name in aliases:
            return exe
    if shutil.which(name):
        return name
    if shutil.which(f"{name}.exe"):
        return f"{name}.exe"
    return None


def find_shortcut(query: str) -> Path | None:
    exact: list[Path] = []
    partial: list[Path] = []
    for root in START_MENU_ROOTS:
        if not root.exists():
            continue
        for path in root.rglob("*.lnk"):
            stem = path.stem.lower()
            if stem == query:
                exact.append(path)
            elif query in stem:
                partial.append(path)
    if exact:
        return exact[0]
    if partial:
        partial.sort(key=lambda p: len(p.stem))
        return partial[0]
    return None


def close_app(name: str) -> str:
    query = name.strip().lower()
    if not query:
        return "Tell me which app to close."

    targets = set(PROCESS_ALIASES.get(query, []))
    for alias, processes in PROCESS_ALIASES.items():
        if query == alias or query in alias:
            targets.update(processes)

    closed = 0
    for proc in psutil.process_iter(["name", "pid"]):
        proc_name = (proc.info.get("name") or "").lower()
        if not proc_name:
            continue
        match = proc_name in targets or query.replace(" ", "") in proc_name.replace(".exe", "")
        if not match:
            continue
        if proc_name == "explorer.exe" and query in {"explorer", "file explorer", "files"}:
            continue
        try:
            proc.terminate()
            closed += 1
        except (psutil.Error, OSError):
            continue

    if closed:
        return f"Closed {name}."
    return f"I could not find a running app named {name}."


def search_web(query: str) -> str:
    text = query.strip()
    if not text:
        return "Tell me what to search for."
    webbrowser.open(f"https://www.google.com/search?q={quote_plus(text)}")
    return f"Searching for {text}."


def looks_like_url(value: str) -> bool:
    return bool(URL_RE.match(value.replace(" ", "")))
