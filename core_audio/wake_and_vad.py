"""Bounded audio queue, CPU Silero VAD and optional ONNX wake detector."""
from collections import deque
import queue
import threading


class AudioInput:
    def __init__(self, settings):
        self.settings = settings
        self.trigger = threading.Event()
        self.stop = threading.Event()
        self.muted = threading.Event()
        self.frames = queue.Queue(maxsize=64)
        self.wake = None
        self.hotkey_handle = None

    def activate(self):
        if not self.muted.is_set():
            self.trigger.set()

    def set_muted(self, muted):
        if muted:
            self.muted.set()
            self.trigger.clear()
        else:
            self.flush()
            self.muted.clear()

    def flush(self):
        while True:
            try:
                self.frames.get_nowait()
            except queue.Empty:
                break

    def run(self, on_utterance, on_state):
        import numpy as np
        import sounddevice as sd
        import torch
        from silero_vad import load_silero_vad
        import keyboard
        torch.set_num_threads(1)
        vad = load_silero_vad(onnx=True)
        if self.settings.wake_model:
            from openwakeword.model import Model
            self.wake = Model(wakeword_models=[self.settings.wake_model], inference_framework="onnx")
        self.hotkey_handle = keyboard.add_hotkey(self.settings.hotkey, self.activate)

        def callback(indata, frames, timing, status):
            if not self.muted.is_set():
                try:
                    self.frames.put_nowait(indata[:, 0].copy())
                except queue.Full:
                    pass

        pre = deque(maxlen=10)
        recorded, wake_buffer = [], np.empty(0, dtype=np.int16)
        active = heard = False
        quiet = elapsed = 0.0
        try:
            with sd.InputStream(samplerate=16000, channels=1, dtype="float32", blocksize=512, callback=callback):
                while not self.stop.is_set():
                    if self.muted.is_set():
                        active = heard = False
                        recorded.clear()
                        pre.clear()
                        wake_buffer = np.empty(0, dtype=np.int16)
                        self.stop.wait(0.05)
                        continue
                    try:
                        frame = self.frames.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    pre.append(frame)
                    if not active and self.wake is not None:
                        wake_buffer = np.concatenate((wake_buffer, (frame * 32767).astype(np.int16)))
                        while len(wake_buffer) >= 1280:
                            scores = self.wake.predict(wake_buffer[:1280])
                            wake_buffer = wake_buffer[1280:]
                            if max(scores.values(), default=0) >= 0.5:
                                self.trigger.set()
                    if not active and self.trigger.is_set():
                        self.trigger.clear()
                        active, heard, quiet, elapsed = True, False, 0.0, 0.0
                        recorded = list(pre)[:-1]
                        vad.reset_states()
                        if self.wake is not None:
                            self.wake.reset()
                        on_state("Đang nghe")
                    if active:
                        probability = float(vad(torch.from_numpy(frame), 16000).item())
                        recorded.append(frame)
                        elapsed += 512 / 16000
                        if probability >= 0.55:
                            heard, quiet = True, 0.0
                        else:
                            quiet += 512 / 16000
                        if (heard and quiet >= self.settings.silence_seconds) or elapsed >= self.settings.max_record_seconds:
                            active = False
                            if heard:
                                self.set_muted(True)
                                on_utterance(np.concatenate(recorded))
                            else:
                                on_state("Ngủ")
                            recorded = []
        finally:
            keyboard.remove_hotkey(self.hotkey_handle)
            self.hotkey_handle = None

    def close(self):
        self.stop.set()
