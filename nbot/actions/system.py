from __future__ import annotations

import ctypes
import datetime as dt
import subprocess

import psutil
import pyautogui

from nbot.config import SCREENSHOT_DIR


def screenshot() -> str:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = SCREENSHOT_DIR / f"screenshot-{stamp}.png"
    image = pyautogui.screenshot()
    image.save(path)
    return f"Saved a screenshot to {path}."


def mute() -> str:
    endpoint = _volume_endpoint()
    if endpoint is not None:
        endpoint.SetMute(1, None)
        return "Muted."
    pyautogui.press("volumemute")
    return "Toggled mute."


def unmute() -> str:
    endpoint = _volume_endpoint()
    if endpoint is not None:
        endpoint.SetMute(0, None)
        return "Unmuted."
    pyautogui.press("volumemute")
    return "Toggled mute."


def volume_delta(direction: str, steps: int = 5) -> str:
    endpoint = _volume_endpoint()
    if endpoint is not None:
        current = endpoint.GetMasterVolumeLevelScalar()
        change = 0.05 * steps
        target = min(1.0, current + change) if direction == "up" else max(0.0, current - change)
        endpoint.SetMasterVolumeLevelScalar(target, None)
        return f"Volume {int(target * 100)} percent."
    key = "volumeup" if direction == "up" else "volumedown"
    for _ in range(steps):
        pyautogui.press(key)
    return f"Volume {direction}."


def set_volume(percent: int) -> str:
    value = max(0, min(100, percent))
    endpoint = _volume_endpoint()
    if endpoint is not None:
        endpoint.SetMasterVolumeLevelScalar(value / 100, None)
        endpoint.SetMute(0, None)
        return f"Volume set to {value} percent."
    return "I could not set an exact volume on this PC."


def current_volume() -> str:
    endpoint = _volume_endpoint()
    if endpoint is None:
        return "Volume level is unavailable."
    percent = int(round(endpoint.GetMasterVolumeLevelScalar() * 100))
    muted = bool(endpoint.GetMute())
    if muted:
        return f"Volume is {percent} percent and muted."
    return f"Volume is {percent} percent."


def set_brightness(percent: int | None = None, direction: str | None = None) -> str:
    current = _get_brightness()
    if current is None:
        return "Brightness control is not available on this display."
    if percent is not None:
        target = max(0, min(100, percent))
    elif direction == "up":
        target = min(100, current + 10)
    else:
        target = max(0, current - 10)
    if not _set_brightness(target):
        return "I could not change brightness."
    return f"Brightness set to {target} percent."


def lock_pc() -> str:
    ctypes.windll.user32.LockWorkStation()
    return "Locking the PC."


def sleep_pc() -> str:
    ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
    return "Going to sleep."


def shutdown(restart: bool = False) -> str:
    flag = "/r" if restart else "/s"
    subprocess.Popen(["shutdown", flag, "/t", "8"], shell=False)
    action = "Restarting" if restart else "Shutting down"
    return f"{action} in 8 seconds. Say cancel shutdown to stop it."


def cancel_shutdown() -> str:
    subprocess.Popen(["shutdown", "/a"], shell=False)
    return "Shutdown cancelled."


def logoff() -> str:
    subprocess.Popen(["shutdown", "/l"], shell=False)
    return "Signing out."


def empty_recycle_bin() -> str:
    try:
        from win32com.shell import shell, shellcon

        shell.SHEmptyRecycleBin(None, None, shellcon.SHERB_NOCONFIRMATION | shellcon.SHERB_NOPROGRESSUI)
        return "Recycle Bin emptied."
    except Exception:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Clear-RecycleBin -Force"],
            check=False,
            capture_output=True,
        )
        return "Tried to empty the Recycle Bin."


def system_status() -> str:
    cpu = psutil.cpu_percent(interval=0.3)
    memory = psutil.virtual_memory()
    battery = psutil.sensors_battery()
    parts = [
        f"CPU {cpu:.0f} percent",
        f"memory {memory.percent:.0f} percent",
    ]
    if battery:
        plugged = "charging" if battery.power_plugged else "on battery"
        parts.append(f"battery {battery.percent:.0f} percent, {plugged}")
    parts.append(current_volume().rstrip("."))
    return ". ".join(parts) + "."


def now_time() -> str:
    return dt.datetime.now().strftime("It is %I:%M %p.")


def now_date() -> str:
    return dt.datetime.now().strftime("Today is %A, %B %d, %Y.")


def read_clipboard() -> str:
    try:
        import pyperclip

        text = pyperclip.paste().strip()
    except Exception:
        return "I could not read the clipboard."
    if not text:
        return "The clipboard is empty."
    if len(text) > 240:
        return "Clipboard starts with: " + text[:240]
    return "Clipboard: " + text


def run_shell_command(command: str) -> str:
    completed = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    output = (completed.stdout or completed.stderr or "").strip()
    if not output:
        return f"Command finished with code {completed.returncode}."
    if len(output) > 300:
        output = output[:300] + "..."
    return output


def _volume_endpoint():
    try:
        from ctypes import POINTER, cast

        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        device = AudioUtilities.GetSpeakers()
        if hasattr(device, "EndpointVolume"):
            return device.EndpointVolume
        interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return cast(interface, POINTER(IAudioEndpointVolume))
    except Exception:
        return None


def _get_brightness() -> int | None:
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness",
            ],
            capture_output=True,
            text=True,
            timeout=8,
        )
        text = result.stdout.strip().splitlines()
        if not text:
            return None
        return int(text[0])
    except Exception:
        return None


def _set_brightness(percent: int) -> bool:
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "$m = Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods; "
                    f"$m | ForEach-Object {{ $_.WmiSetBrightness(1, {percent}) }}"
                ),
            ],
            capture_output=True,
            text=True,
            timeout=8,
        )
        return result.returncode == 0
    except Exception:
        return False
