from __future__ import annotations

import asyncio
import threading
import time
import warnings
from ctypes import POINTER, cast

import miniaudio
import numpy as np
import pyttsx3
import sounddevice as sd
import speech_recognition as sr

from nbot.config import (
    CHANNELS,
    KID_VOICE,
    KID_VOICE_PITCH,
    KID_VOICE_RATE,
    LANGUAGE,
    MAX_RECORD_SECONDS,
    MIN_RECORD_SECONDS,
    SAMPLE_RATE,
    SPEECH_RATE,
)

try:
    import edge_tts
except Exception:
    edge_tts = None

SKIP_DEVICE_WORDS = (
    "mapper",
    "speaker",
    "stereo mix",
    "loopback",
    "primary sound capture",
    "pc speaker",
)


class Speaker:
    def __init__(self) -> None:
        self.enabled = True
        self._say_lock = threading.Lock()
        self._playback_ready = threading.Event()
        self._loop = asyncio.new_event_loop()
        self._loop_thread = threading.Thread(target=self._run_loop, daemon=True)
        self._loop_thread.start()
        threading.Thread(target=self._warm_playback, daemon=True).start()
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", SPEECH_RATE)
            engine.stop()
        except Exception:
            self.enabled = False

    def _warm_playback(self) -> None:
        try:
            silence = np.zeros(2400, dtype=np.int16)

            def frames():
                needed = yield b""
                position = 0
                while position < silence.size:
                    request = needed or 1024
                    chunk = silence[position : position + request]
                    position += chunk.size
                    needed = yield chunk

            device = miniaudio.PlaybackDevice(
                output_format=miniaudio.SampleFormat.SIGNED16,
                nchannels=1,
                sample_rate=24000,
                buffersize_msec=80,
            )
            generator = frames()
            next(generator)
            device.start(generator)
            time.sleep(0.12)
            device.close()
        except Exception:
            pass
        finally:
            self._playback_ready.set()

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def say(self, text: str, on_start=None) -> None:
        print(f"N-Bot: {text}")
        if not self.enabled:
            return
        with self._say_lock:
            self._playback_ready.wait(timeout=3)
            if self._say_kid_voice(text, on_start):
                return
            try:
                if on_start:
                    on_start()
                engine = pyttsx3.init()
                engine.setProperty("rate", SPEECH_RATE)
                self._use_young_voice(engine)
                engine.say(text)
                engine.runAndWait()
                engine.stop()
            except Exception as exc:
                print(f"(speech output unavailable: {exc})")
                self.enabled = False

    def _say_kid_voice(self, text: str, on_start=None) -> bool:
        if edge_tts is None:
            return False
        started = {"value": False}

        def mark_started() -> None:
            started["value"] = True
            if on_start:
                on_start()

        try:
            future = asyncio.run_coroutine_threadsafe(
                self._stream_kid_voice(edge_tts, text, mark_started),
                self._loop,
            )
            future.result(timeout=60)
            return True
        except Exception as exc:
            print(f"(kid voice unavailable: {exc})")
            return started["value"]

    async def _stream_kid_voice(self, edge_tts_module, text: str, on_start) -> None:
        communicate = edge_tts_module.Communicate(
            text,
            KID_VOICE,
            rate=KID_VOICE_RATE,
            pitch=KID_VOICE_PITCH,
        )
        mp3 = bytearray()
        pcm = np.zeros(0, dtype=np.int16)
        sample_rate = 24000
        channels = 1
        lock = threading.Lock()
        download_done = False
        device: miniaudio.PlaybackDevice | None = None

        def decode_available() -> None:
            nonlocal pcm, sample_rate, channels
            if len(mp3) < 200:
                return
            try:
                decoded = miniaudio.mp3_read_s16(bytes(mp3))
            except Exception:
                return
            samples = np.array(decoded.samples, dtype=np.int16)
            with lock:
                if samples.size > pcm.size:
                    pcm = samples
                    sample_rate = decoded.sample_rate
                    channels = decoded.nchannels

        def start_playback() -> miniaudio.PlaybackDevice:
            def frames():
                needed = yield b""
                position = 0
                while True:
                    request = needed or 1024
                    with lock:
                        available = pcm.size - position
                        finished = download_done
                        rate_channels = channels
                        if available > 0:
                            take = min(request, available // rate_channels)
                            chunk = pcm[position : position + take * rate_channels].copy()
                            position += chunk.size
                        else:
                            chunk = None
                    if chunk is None:
                        if finished:
                            break
                        needed = yield np.zeros(request * rate_channels, dtype=np.int16)
                        continue
                    if chunk.size < request * rate_channels:
                        padded = np.zeros(request * rate_channels, dtype=np.int16)
                        padded[: chunk.size] = chunk
                        needed = yield padded
                        continue
                    needed = yield chunk

            playback = miniaudio.PlaybackDevice(
                output_format=miniaudio.SampleFormat.SIGNED16,
                nchannels=channels,
                sample_rate=sample_rate,
                buffersize_msec=80,
            )
            generator = frames()
            next(generator)
            playback.start(generator)
            on_start()
            return playback

        try:
            async for chunk in communicate.stream():
                if chunk["type"] != "audio":
                    continue
                mp3.extend(chunk["data"])
                decode_available()
                if device is None and pcm.size >= int(sample_rate * 0.18):
                    device = start_playback()
            download_done = True
            decode_available()
            if pcm.size == 0:
                raise RuntimeError("Kid voice returned no audio.")
            if device is None:
                device = start_playback()
            while device.running:
                await asyncio.sleep(0.02)
        finally:
            download_done = True
            if device is not None:
                device.close()

    def _use_young_voice(self, engine) -> None:
        for voice in engine.getProperty("voices"):
            name = f"{voice.name} {voice.id}".lower()
            if "zira" in name:
                engine.setProperty("voice", voice.id)
                break


class Microphone:
    def __init__(self, device: int | None = None) -> None:
        self.recognizer = sr.Recognizer()
        unmuted = unmute_capture_devices()
        if unmuted:
            print("Unmuted the Windows microphone so N-Bot can hear you.")
        self.device, self.capture_rate, self.device_name = choose_input_device(device)

    @staticmethod
    def list_devices() -> str:
        devices = sd.query_devices()
        lines = []
        for index, device in enumerate(devices):
            if device["max_input_channels"] > 0:
                lines.append(f"{index}: {device['name']}")
        return "\n".join(lines) if lines else "No input devices found."

    def describe(self) -> str:
        return f"{self.device}: {self.device_name} @ {self.capture_rate} Hz"

    def record_while(self, is_held) -> np.ndarray:
        frames: list[np.ndarray] = []

        def callback(indata, _frames, _time, status) -> None:
            if status:
                print(status)
            frames.append(indata.copy())

        with sd.InputStream(
            samplerate=self.capture_rate,
            channels=CHANNELS,
            dtype="int16",
            device=self.device,
            callback=callback,
        ):
            started = time.monotonic()
            while is_held() and (time.monotonic() - started) < MAX_RECORD_SECONDS:
                sd.sleep(30)

        if not frames:
            return np.zeros((0, CHANNELS), dtype="int16")
        audio = np.concatenate(frames, axis=0)
        return resample_audio(audio, self.capture_rate, SAMPLE_RATE)

    def record_utterance(self, max_seconds: float = 6.0, silence_seconds: float = 1.1) -> np.ndarray:
        frames: list[np.ndarray] = []
        heard_voice = False
        silent_for = 0.0

        def callback(indata, _frames, _time, status) -> None:
            if status:
                print(status)
            frames.append(indata.copy())

        with sd.InputStream(
            samplerate=self.capture_rate,
            channels=CHANNELS,
            dtype="int16",
            device=self.device,
            callback=callback,
        ):
            started = time.monotonic()
            last = started
            while (time.monotonic() - started) < max_seconds:
                sd.sleep(50)
                now = time.monotonic()
                dt = now - last
                last = now
                if not frames:
                    continue
                recent = frames[-1].astype("float32")
                rms = float(np.sqrt(np.mean(recent ** 2)))
                if rms > 400:
                    heard_voice = True
                    silent_for = 0.0
                elif heard_voice:
                    silent_for += dt
                    if silent_for >= silence_seconds:
                        break

        if not frames:
            return np.zeros((0, CHANNELS), dtype="int16")
        audio = np.concatenate(frames, axis=0)
        return resample_audio(audio, self.capture_rate, SAMPLE_RATE)

    def transcribe(self, audio: np.ndarray) -> str:
        if audio.size == 0:
            raise sr.WaitTimeoutError("No audio captured.")
        duration = audio.shape[0] / SAMPLE_RATE
        if duration < MIN_RECORD_SECONDS:
            raise sr.WaitTimeoutError("Recording was too short.")

        pcm = np.ascontiguousarray(audio.reshape(-1)).tobytes()
        payload = sr.AudioData(pcm, SAMPLE_RATE, 2)
        try:
            return self.recognizer.recognize_google(payload, language=LANGUAGE)
        except sr.UnknownValueError as exc:
            raise RuntimeError("I could not understand that.") from exc
        except sr.RequestError as exc:
            raise RuntimeError("Speech recognition needs an internet connection.") from exc


def unmute_capture_devices() -> bool:
    try:
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    except Exception:
        return False

    changed = False
    warnings.filterwarnings("ignore", category=UserWarning, module="pycaw")
    try:
        devices = AudioUtilities.GetAllDevices()
    except Exception:
        return False

    for device in devices:
        name = str(getattr(device, "FriendlyName", "") or "")
        state = str(getattr(device, "state", ""))
        if "Active" not in state:
            continue
        if "microphone" not in name.lower() and "headset" not in name.lower():
            continue
        try:
            interface = device._dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            if volume.GetMute():
                volume.SetMute(0, None)
                changed = True
        except Exception:
            continue
    return changed


def choose_input_device(requested: int | None = None) -> tuple[int, int, str]:
    devices = sd.query_devices()
    if requested is not None:
        device = devices[requested]
        rate = preferred_rate(requested, device)
        return requested, rate, str(device["name"])

    default_index = sd.default.device[0]
    if default_index is not None and int(default_index) >= 0:
        default_index = int(default_index)
        device = devices[default_index]
        if device["max_input_channels"] > 0 and not _skip_device(str(device["name"])):
            rate = preferred_rate(default_index, device)
            if probe_rms(default_index, rate) is not None:
                return default_index, rate, str(device["name"])

    best: tuple[int, int, str, float] | None = None
    for index, device in enumerate(devices):
        if device["max_input_channels"] <= 0:
            continue
        name = str(device["name"])
        if _skip_device(name):
            continue
        hostapi = sd.query_hostapis()[device["hostapi"]]["name"]
        if "WDM-KS" in hostapi:
            continue
        rate = preferred_rate(index, device)
        rms = probe_rms(index, rate)
        if rms is None:
            continue
        if best is None or rms > best[3]:
            best = (index, rate, name, rms)

    if best is None:
        device = devices[int(default_index)]
        rate = preferred_rate(int(default_index), device)
        return int(default_index), rate, str(device["name"])

    if best[3] < 2:
        print("Warning: the selected microphone looks silent. Check Windows mic mute and privacy settings.")
    return best[0], best[1], best[2]


def preferred_rate(device_index: int, device) -> int:
    for rate in (SAMPLE_RATE, int(device["default_samplerate"]) or SAMPLE_RATE, 44100, 48000):
        if probe_rms(device_index, rate) is not None:
            return rate
    return int(device["default_samplerate"]) or SAMPLE_RATE


def probe_rms(device: int, rate: int) -> float | None:
    try:
        recording = sd.rec(
            int(0.15 * rate),
            samplerate=rate,
            channels=CHANNELS,
            dtype="int16",
            device=device,
        )
        sd.wait()
        return float(np.sqrt(np.mean(recording.astype("float32") ** 2)))
    except Exception:
        return None


def resample_audio(audio: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    if source_rate == target_rate or audio.size == 0:
        return audio
    mono = audio.reshape(-1).astype("float32")
    duration = mono.shape[0] / source_rate
    target_length = max(1, int(duration * target_rate))
    source_x = np.linspace(0.0, 1.0, mono.shape[0], endpoint=False)
    target_x = np.linspace(0.0, 1.0, target_length, endpoint=False)
    resampled = np.interp(target_x, source_x, mono)
    return resampled.astype("int16").reshape(-1, 1)


def _skip_device(name: str) -> bool:
    lowered = name.lower()
    return any(word in lowered for word in SKIP_DEVICE_WORDS)
