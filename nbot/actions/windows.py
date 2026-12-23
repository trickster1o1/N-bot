from __future__ import annotations

import time

import win32api
import win32con
import win32gui
import win32process

import pyautogui


def list_windows() -> str:
    titles = visible_windows()
    if not titles:
        return "I could not see any open windows."
    preview = titles[:12]
    extra = len(titles) - len(preview)
    text = "Open windows: " + "; ".join(preview)
    if extra > 0:
        text += f"; and {extra} more."
    return text


def focus_window(query: str) -> str:
    matches = find_windows(query)
    if not matches:
        return f"I could not find a window matching {query}."
    hwnd, title = matches[0]
    bring_to_front(hwnd)
    return f"Switched to {title}."


def window_action(action: str) -> str:
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return "There is no active window."
    if action == "minimize":
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
        return "Minimized the window."
    if action == "maximize":
        win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
        return "Maximized the window."
    if action == "restore":
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        return "Restored the window."
    return "Unknown window action."


def close_window() -> str:
    pyautogui.hotkey("alt", "f4")
    return "Closed the current window."


def show_desktop() -> str:
    pyautogui.hotkey("win", "d")
    return "Showing the desktop."


def visible_windows() -> list[str]:
    titles: list[str] = []

    def callback(hwnd: int, _: object) -> None:
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd).strip()
        if title:
            titles.append(title)

    win32gui.EnumWindows(callback, None)
    return titles


def find_windows(query: str) -> list[tuple[int, str]]:
    needle = query.strip().lower()
    matches: list[tuple[int, str]] = []

    def callback(hwnd: int, _: object) -> None:
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd).strip()
        if title and needle in title.lower():
            matches.append((hwnd, title))

    win32gui.EnumWindows(callback, None)
    matches.sort(key=lambda item: len(item[1]))
    return matches


def bring_to_front(hwnd: int) -> None:
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

    foreground = win32gui.GetForegroundWindow()
    current_thread = win32api.GetCurrentThreadId()
    target_thread, _ = win32process.GetWindowThreadProcessId(hwnd)
    foreground_thread, _ = win32process.GetWindowThreadProcessId(foreground) if foreground else (0, 0)

    attached_fg = False
    attached_target = False
    try:
        if foreground_thread and foreground_thread != current_thread:
            attached_fg = bool(win32process.AttachThreadInput(current_thread, foreground_thread, True))
        if target_thread and target_thread != current_thread:
            attached_target = bool(win32process.AttachThreadInput(current_thread, target_thread, True))
        win32gui.BringWindowToTop(hwnd)
        win32gui.SetForegroundWindow(hwnd)
    except win32gui.error:
        pyautogui.keyDown("alt")
        try:
            win32gui.SetForegroundWindow(hwnd)
        finally:
            pyautogui.keyUp("alt")
    finally:
        if attached_target:
            win32process.AttachThreadInput(current_thread, target_thread, False)
        if attached_fg:
            win32process.AttachThreadInput(current_thread, foreground_thread, False)
    time.sleep(0.05)
