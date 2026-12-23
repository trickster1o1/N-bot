from __future__ import annotations

import math
import threading
import time
import tkinter as tk
from tkinter import simpledialog

import numpy as np
from PIL import Image, ImageTk

from nbot.config import APP_NAME
from nbot.engine import Engine
from nbot.main import log_line
from nbot.ptt import PushToTalk
from nbot.speech import Microphone, Speaker
from nbot.sprites import flipped, load_sprite, load_walk_cycle

TRANSPARENT = "#ff00ff"


class NBotGUI:
    def __init__(self, mic_index: int | None = None, speak: bool = True) -> None:
        self.engine = Engine()
        self.speaker = Speaker()
        self.speaker.enabled = speak
        self.mic_index = mic_index
        self.microphone: Microphone | None = None
        self.busy = False
        self.listening = False
        self.talking = False
        self.ptt = PushToTalk()

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=TRANSPARENT)
        self.root.wm_attributes("-transparentcolor", TRANSPARENT)

        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()
        self.frames = self._load_frames()
        self.bot_w = max(frame.width() for frame in self.frames.values())
        self.bot_h = max(frame.height() for frame in self.frames.values())
        self.win_w = max(self.bot_w + 36, 280)
        self.win_h = self.bot_h + 96

        self.x = self.screen_w - self.win_w - 36
        self.y = self.screen_h - self.win_h - 56
        self.direction = -1
        self.tick = 0
        self.paused_until = 0.0
        self.next_blink = time.time() + 2.4
        self.blink_until = 0.0
        self.drag_origin: tuple[int, int] | None = None
        self.dragged = False
        self.current_frame_name = ""

        self.bubble = tk.Label(
            self.root,
            text="Hi. Click me or hold F8.",
            wraplength=250,
            justify="left",
            bg="#fff7fb",
            fg="#3b2a32",
            font=("Segoe UI", 10),
            padx=10,
            pady=6,
            relief="solid",
            bd=1,
        )
        self.bubble.pack(pady=(4, 2))

        self.canvas = tk.Canvas(
            self.root,
            width=self.win_w,
            height=self.bot_h + 10,
            bg=TRANSPARENT,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack()
        self.sprite = self.canvas.create_image(
            self.win_w // 2, 6, image=self.frames["idle"], anchor="n"
        )

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._on_menu)
        self.bubble.bind("<Button-3>", self._on_menu)

        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="Talk", command=self.listen_once)
        self.menu.add_command(label="Type a request", command=self.type_request)
        self.menu.add_command(label="Help", command=lambda: self.respond_to("help"))
        self.menu.add_separator()
        self.menu.add_command(label="Quit", command=self.quit)

        self.root.geometry(f"{self.win_w}x{self.win_h}+{int(self.x)}+{int(self.y)}")
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

    def run(self) -> None:
        self.ptt.start()
        threading.Thread(target=self._boot_microphone, daemon=True).start()
        threading.Thread(target=self._ptt_loop, daemon=True).start()
        self._animate()
        self.root.mainloop()

    def quit(self) -> None:
        self.engine.running = False
        self.ptt.stop()
        self.root.destroy()

    def listen_once(self) -> None:
        if self.busy:
            return
        threading.Thread(target=self._listen_click, daemon=True).start()

    def type_request(self) -> None:
        text = simpledialog.askstring(APP_NAME, "What should I do?", parent=self.root)
        if text:
            self.respond_to(text)

    def respond_to(self, text: str) -> None:
        if self.busy:
            return
        self.busy = True
        self.set_bubble(f"You: {text}")
        threading.Thread(target=self._handle_text, args=(text,), daemon=True).start()

    def set_bubble(self, text: str) -> None:
        self.root.after(0, lambda: self.bubble.config(text=text))

    def _boot_microphone(self) -> None:
        try:
            self.microphone = Microphone(device=self.mic_index)
            self._speak_reply("Ready. Click me or hold F8, then talk.")
        except Exception as exc:
            self.set_bubble(f"Microphone error: {exc}")

    def _ptt_loop(self) -> None:
        while self.engine.running:
            if not self.ptt.wait_for_press(0.2):
                continue
            if self.busy or self.microphone is None:
                continue
            self.busy = True
            self.listening = True
            self.set_bubble("Listening... release F8 when you finish.")
            try:
                audio = self.microphone.record_while(self.ptt.is_held)
                heard = self.microphone.transcribe(audio)
            except Exception as exc:
                self.listening = False
                self._speak_reply(str(exc))
                continue
            self.listening = False
            self._handle_text(heard)

    def _listen_click(self) -> None:
        if self.microphone is None:
            self.set_bubble("Still starting the microphone...")
            return
        self.busy = True
        self.listening = True
        self.set_bubble("Listening... speak now.")
        try:
            audio = self.microphone.record_utterance()
            heard = self.microphone.transcribe(audio)
        except Exception as exc:
            self.listening = False
            self._speak_reply(str(exc))
            return
        self.listening = False
        self._handle_text(heard)

    def _handle_text(self, text: str) -> None:
        self.set_bubble(f"You: {text}")
        reply = self.engine.handle_text(text)
        log_line(text, reply)
        self._speak_reply(reply)
        if not self.engine.running:
            self.root.after(800, self.quit)

    def _speak_reply(self, reply: str) -> None:
        self.set_bubble(reply)
        try:
            self.speaker.say(reply, on_start=self._start_talking)
        except Exception:
            pass
        self.talking = False
        self.busy = False
        self.paused_until = time.time() + 1.2

    def _start_talking(self) -> None:
        self.talking = True

    def _animate(self) -> None:
        if not self.engine.running:
            return
        self.tick += 1
        now = time.time()
        walking = (
            now > self.paused_until
            and not self.busy
            and not self.talking
            and self.drag_origin is None
        )
        if walking:
            self.x += self.direction * 2.4
            left = 8
            right = self.screen_w - self.win_w - 8
            if self.x <= left or self.x >= right:
                self.direction *= -1
                self.x = min(max(self.x, left), right)
                self.paused_until = now + 0.7

        if now >= self.next_blink and not self.talking:
            self.blink_until = now + 0.14
            self.next_blink = now + 2.6 + (self.tick % 5) * 0.15

        frame = self._choose_frame(walking, now)
        if frame != self.current_frame_name:
            self.canvas.itemconfig(self.sprite, image=self.frames[frame])
            self.current_frame_name = frame

        bob_speed = 4.2 if walking else 7.0
        bob_amp = 8 if walking else (5 if self.listening or self.talking else 3)
        bob = math.sin(self.tick / bob_speed) * bob_amp
        hop = abs(math.sin(self.tick / 4.2)) * 6 if walking else 0
        self.root.geometry(
            f"{self.win_w}x{self.win_h}+{int(self.x)}+{int(self.y + bob - hop)}"
        )
        self.root.after(33, self._animate)

    def _choose_frame(self, walking: bool, now: float) -> str:
        if self.talking:
            return "talk" if (self.tick // 4) % 2 == 0 else "idle"
        if self.listening:
            return "idle"
        if now < self.blink_until:
            return "blink"
        if walking:
            step = (self.tick // 5) % 4
            name = f"walk_{step}"
            return name if self.direction > 0 else f"{name}_left"
        return "idle"

    def _on_press(self, event) -> None:
        self.drag_origin = (event.x_root, event.y_root)
        self.dragged = False
        self._drag_win = (self.x, self.y)

    def _on_drag(self, event) -> None:
        if not self.drag_origin:
            return
        dx = event.x_root - self.drag_origin[0]
        dy = event.y_root - self.drag_origin[1]
        if abs(dx) > 4 or abs(dy) > 4:
            self.dragged = True
        self.x = self._drag_win[0] + dx
        self.y = self._drag_win[1] + dy

    def _on_release(self, _event) -> None:
        was_drag = self.dragged
        self.drag_origin = None
        self.dragged = False
        if not was_drag:
            self.listen_once()

    def _on_menu(self, event) -> None:
        self.menu.tk_popup(event.x_root, event.y_root)

    def _load_frames(self) -> dict[str, ImageTk.PhotoImage]:
        idle = load_sprite("idle.jpg")
        talk = load_sprite("talk.jpg")
        blink = load_sprite("blink.jpg")
        walk_cycle = load_walk_cycle()
        images = {
            "idle": idle,
            "talk": talk,
            "blink": blink,
        }
        for index, frame in enumerate(walk_cycle):
            images[f"walk_{index}"] = frame
            images[f"walk_{index}_left"] = flipped(frame)
        return {name: ImageTk.PhotoImage(_on_magenta(image)) for name, image in images.items()}


def _on_magenta(image: Image.Image) -> Image.Image:
    canvas = Image.new("RGBA", image.size, (255, 0, 255, 255))
    canvas.alpha_composite(image)
    rgb = np.array(canvas.convert("RGB"))
    # Force leftover fringe to the window key color so no pink halo remains.
    key = (rgb[:, :, 0] > 220) & (rgb[:, :, 2] > 220) & (rgb[:, :, 1] < 80)
    rgb[key] = (255, 0, 255)
    return Image.fromarray(rgb, "RGB")


def run_gui(mic_index: int | None = None, speak: bool = True) -> int:
    app = NBotGUI(mic_index=mic_index, speak=speak)
    app.run()
    return 0
