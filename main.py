"""Stella entry point: GUI, text console, or offline diagnostics."""
import argparse
import importlib.util
import json
import logging
from pathlib import Path
import queue
import sys
import threading

from config import load_settings
from core_audio.hardware_guard import HardwareGuard
from core_audio.stt_cpu_whisper import CPUWhisper
from core_audio.tts_voice_clone import VoiceClone
from core_audio.wake_and_vad import AudioInput
from core_brain.memory_manager import MemoryManager
from core_brain.os_system_tools import SystemTools
from core_brain.gemini_api_brain import GeminiBrain
from core_brain.playwright_web_brain import WebBrain
from core_brain.router import Router


def build_router(settings, vector=True, on_memory=None):
    memory = MemoryManager(settings.data_dir, vector=vector, on_memory=on_memory)
    tools = SystemTools(settings, memory)
    return Router(GeminiBrain(settings, tools), WebBrain(settings), memory)


def diagnostics(settings):
    names = ["google.genai", "dotenv", "psutil", "pynvml", "chromadb", "playwright",
             "PyQt6", "numpy", "sounddevice", "soundfile", "faster_whisper", "silero_vad",
             "openwakeword", "keyboard", "pyperclip", "pycaw", "noisereduce", "vieneu"]
    installed = {}
    for name in names:
        try:
            installed[name] = importlib.util.find_spec(name) is not None
        except ModuleNotFoundError:
            installed[name] = False
    report = {"python": sys.version.split()[0], "project": str(Path(__file__).resolve().parent),
              "api_key_configured": bool(settings.api_key), "force_cpu": settings.force_cpu,
              "voice_reference": (settings.data_dir / "voice_samples" / "ref_calm.wav").exists(),
              "wake_model_configured": bool(settings.wake_model), "dependencies": installed}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(installed.values()) else 1


def play_audio(audio, sample_rate, level, stopped):
    """Meter is based on actual output samples rather than a decorative animation."""
    import numpy as np
    import sounddevice as sd
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim == 1:
        audio = audio[:, None]
    position = 0
    finished = threading.Event()

    def callback(out, count, timing, status):
        nonlocal position
        out.fill(0)
        if stopped.is_set():
            raise sd.CallbackStop()
        chunk = audio[position:position + count]
        out[:len(chunk)] = chunk
        position += len(chunk)
        level(min(100, int(float(np.sqrt(np.mean(chunk**2))) * 300)) if len(chunk) else 0)
        if position >= len(audio):
            raise sd.CallbackStop()

    try:
        with sd.OutputStream(samplerate=sample_rate, channels=audio.shape[1], callback=callback,
                             finished_callback=finished.set):
            while not finished.wait(0.05):
                if stopped.is_set():
                    break
    finally:
        level(0)


def gui(settings, no_mic=False, vector=True):
    from PyQt6.QtWidgets import QApplication
    from ui_companion.secondary_window import Events, SecondaryWindow
    app = QApplication(sys.argv[:1])
    events = Events()
    window = SecondaryWindow(settings, events)
    guard = HardwareGuard(settings)
    audio = AudioInput(settings)
    stop = threading.Event()
    jobs = queue.Queue(maxsize=1)
    busy = False

    def audio_loop():
        try:
            audio.run(events.utterance.emit, events.state.emit)
        except Exception as exc:
            logging.exception("Microphone stopped")
            events.error.emit("Microphone: " + str(exc) + ". Vẫn có thể nhập câu hỏi.")

    def worker():
        try:
            guard.configure_process()
            router = build_router(settings, vector, events.memory.emit)
            stt, tts = CPUWhisper(settings, guard), VoiceClone(settings, guard)
            events.ready.emit()
            events.state.emit("Ngủ")
        except Exception as exc:
            logging.exception("Startup failed")
            events.error.emit(str(exc))
            return
        while not stop.is_set():
            try:
                kind, value, mode, speak = jobs.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                events.state.emit("Đang nghĩ")
                prompt = stt.transcribe(value) if kind == "audio" else value
                if not prompt:
                    raise RuntimeError("Không nhận được lời nói")
                reply = router.answer(prompt, mode)
                events.answer.emit(reply)
                if speak and reply.speech and not stop.is_set():
                    samples, rate, device = tts.synthesize(reply.speech)
                    if not stop.is_set():
                        events.state.emit("Đang nói")
                        play_audio(samples, rate, events.level.emit, stop)
            except Exception as exc:
                logging.exception("Request failed")
                events.error.emit(str(exc))
            finally:
                audio.set_muted(False)
                events.state.emit("Ngủ")
                events.done.emit()
                jobs.task_done()

    def submit(kind, value):
        nonlocal busy
        if busy or stop.is_set():
            return
        busy = True
        audio.set_muted(True)
        window.set_busy(True)
        jobs.put_nowait((kind, value, window.mode.currentData(), window.speak.isChecked()))

    def done():
        nonlocal busy
        busy = False

    def close():
        stop.set()
        guard.cancel.set()
        audio.close()

    window.submitted.connect(lambda text: submit("text", text))
    window.activated.connect(audio.activate)
    window.cpu_changed.connect(guard.set_force_cpu)
    window.closing.connect(close)
    events.utterance.connect(lambda samples: submit("audio", samples))
    events.done.connect(done)
    if not no_mic:
        events.ready.connect(lambda: threading.Thread(target=audio_loop, daemon=True).start())
        events.ready.connect(lambda: window.listen.setEnabled(True))
    threading.Thread(target=worker, daemon=True).start()
    window.show()
    code = app.exec()
    close()
    return code


def main():
    parser = argparse.ArgumentParser(description="Stella · Personal Hybrid Voice Agent")
    parser.add_argument("--diagnose", action="store_true", help="Check setup without downloading models")
    parser.add_argument("--text", action="store_true", help="Text-only terminal, no microphone or TTS")
    parser.add_argument("--no-mic", action="store_true", help="GUI without microphone")
    parser.add_argument("--no-vector", action="store_true", help="Persistent JSON memory without Chroma")
    args = parser.parse_args()
    settings = load_settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if args.diagnose:
        return diagnostics(settings)
    if args.text:
        router = build_router(settings, not args.no_vector)
        print("Stella · gõ /quit để thoát")
        while True:
            try:
                text = input("Bạn: ").strip()
                if text == "/quit":
                    break
                if text:
                    try:
                        reply = router.answer(text)
                        print("Stella:", reply.display)
                        if reply.clipboard_error:
                            print("Clipboard:", reply.clipboard_error)
                    except Exception as exc:
                        print("Lỗi:", exc)
            except (EOFError, KeyboardInterrupt):
                break
        return 0
    return gui(settings, args.no_mic, not args.no_vector)


if __name__ == "__main__":
    raise SystemExit(main())
