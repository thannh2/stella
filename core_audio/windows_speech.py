"""Installed Windows voice, bounded synchronous worker; no network or audio files."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess


def run_worker(job, timeout=45):
    if os.name != "nt":
        raise OSError("Giọng đọc này cần Windows.")
    source = Path(__file__).with_suffix(".ps1").read_text(encoding="utf-8")
    encoded = base64.b64encode(source.encode("utf-16-le")).decode("ascii")
    executable = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    child = subprocess.Popen([str(executable), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
                              "-EncodedCommand", encoded], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        stdout, _ = child.communicate(json.dumps(job, ensure_ascii=False).encode("utf-8"), timeout=timeout)
        if child.returncode != 0:
            raise RuntimeError("Windows không tổng hợp/phát được giọng đã chọn.")
        return json.loads(stdout.decode("utf-8-sig"))
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)
        if child.stdin:
            child.stdin.close()
        if child.stdout:
            child.stdout.close()


def spoken_text(text):
    if not isinstance(text, str):
        raise ValueError("Câu đọc phải là văn bản.")
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"https?://\S+", "đường dẫn", text)
    text = re.sub(r"[*_`#]", "", text)
    return " ".join(text.split())[:500]


class WindowsSpeaker:
    def __init__(self, voice_name=None):
        self.voices = run_worker({"action": "voices"}, timeout=10)
        if not isinstance(self.voices, list):
            raise ValueError("Danh sách giọng Windows không hợp lệ.")
        matches = [v for v in self.voices if (v.get("name") == voice_name if voice_name else v.get("language") == "vi-VN")]
        if not matches:
            raise ValueError("Chưa có giọng tiếng Việt Windows hoặc tên giọng đã chọn không tồn tại.")
        self.voice = matches[0]["name"]

    def speak(self, text):
        text = spoken_text(text)
        if text:
            return run_worker({"action": "speak", "voice": self.voice, "text": text})

    def render_check(self):
        return run_worker({"action": "render", "voice": self.voice, "text": "Xin chào, mình là Stella."})
