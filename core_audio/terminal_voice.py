"""Opt-in bounded microphone capture + Groq transcription. Audio stays in RAM locally."""
from array import array
import hashlib
import io
import json
import os
import time
import wave

from core_brain.confirmation import ConfirmationManager
from .speech_gate import filter_speech, validate_transcript_metadata

ENDPOINT = "https://api.groq.com/openai/v1/audio/transcriptions"
MODEL = "whisper-large-v3-turbo"
RATE = 16000


def encode_wav(pcm):
    target = io.BytesIO()
    with wave.open(target, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(pcm)
    return target.getvalue()


class WindowsRecorder:
    def __init__(self, device=None, seconds=10):
        if device is not None and (isinstance(device, bool) or not isinstance(device, int) or device < 0):
            raise ValueError("Microphone ID phải là số không âm.")
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not 2 <= seconds <= 20:
            raise ValueError("Thời gian thu từ 2 đến 20 giây.")
        self.device, self.seconds = device, seconds

    @staticmethod
    def microphones():
        import sounddevice as sd
        return [(i, d["name"]) for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]

    def record(self, output=print):
        if os.name != "nt":
            raise OSError("Thu âm terminal hiện chỉ hỗ trợ Windows.")
        import msvcrt
        import sounddevice as sd
        pcm = bytearray()
        overflow = False
        peak = 0
        info = sd.query_devices(self.device, "input")
        output("Thiết bị thu: " + json.dumps(str(info["name"]), ensure_ascii=False))
        name = str(info["name"]).casefold()
        if any(label in name for label in ("stereo mix", "stereomix", "what u hear", "loopback", "wave out mix")):
            raise ValueError("Đầu vào có dấu hiệu thu âm thanh hệ thống, chưa mở thu. Dùng /microphones và --mic-device để chọn microphone thật.")
        output(f"Thu tối đa {self.seconds:g} giây. Enter kết thúc; Esc/Ctrl+C hủy. Bản có tiếng nói sẽ gửi Groq.")
        output("Microphone có thể thu tiếng YouTube/loa. Dùng tai nghe hoặc tạm dừng âm thanh nền; tránh Stereo Mix/loopback.")
        with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", device=self.device) as stream:
            started = time.monotonic()
            while len(pcm) < int(self.seconds * RATE) * 2 and time.monotonic() - started < self.seconds + 1:
                if msvcrt.kbhit():
                    key = msvcrt.getwch()
                    if key in {"\x1b", "\x03"}:
                        raise KeyboardInterrupt()
                    if key == "\r":
                        break
                block, dropped = stream.read(1600)
                overflow = overflow or dropped
                data = bytes(block)
                pcm.extend(data)
                samples = array("h", data)
                peak = max(peak, max((abs(v) for v in samples), default=0))
        if overflow:
            raise ValueError("Thu âm bị mất mẫu; chưa gửi API. Hãy thử lại khi microphone ổn định.")
        if len(pcm) < RATE or peak < 200:
            raise ValueError("Bản thu quá ngắn hoặc gần như im lặng; chưa gửi API.")
        return encode_wav(bytes(pcm[:int(self.seconds * RATE) * 2]))


class GroqTranscriber:
    def __init__(self, client, speech_filter=filter_speech):
        self.client = client
        self.speech_filter = speech_filter

    def transcribe(self, audio):
        if not isinstance(audio, bytes) or len(audio) > 700000:
            raise ValueError("Bản thu không hợp lệ hoặc quá lớn.")
        try:
            with wave.open(io.BytesIO(audio), "rb") as stream:
                if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (1, 2, RATE):
                    raise ValueError("Cần WAV mono PCM16 16 kHz.")
                if not .5 <= stream.getnframes() / RATE <= 20:
                    raise ValueError("Thời lượng bản thu không hợp lệ.")
                if len(stream.readframes(stream.getnframes())) != stream.getnframes() * 2:
                    raise ValueError("WAV bị cắt ngắn.")
        except (wave.Error, EOFError) as exc:
            raise ValueError("Không đọc được WAV.") from exc
        audio = self.speech_filter(audio)
        response = self.client.post(ENDPOINT,
            data={"model": MODEL, "language": "vi", "response_format": "verbose_json", "temperature": "0"},
            files={"file": ("audio.wav", audio, "audio/wav")})
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("Không đọc được kết quả STT.")
        text = payload.get("text")
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 2000:
            raise ValueError("Không có bản chép lời hợp lệ.")
        validate_transcript_metadata(payload)
        return text.strip()


class VoiceInput:
    def __init__(self, transcriber, recorder=None):
        self.transcriber = transcriber
        self.recorder = recorder if recorder is not None else WindowsRecorder()

    def read(self, input_fn=input, output=print):
        audio = self.recorder.record(output)
        output("Đang kiểm tra tiếng nói; chỉ gửi Groq nếu bản thu đạt kiểm tra, không tự thử lại.")
        text = self.transcriber.transcribe(audio)
        output("Bản chép âm thanh (chưa xác định người nói): " + json.dumps(text, ensure_ascii=False))
        if text.startswith("/"):
            output("Không thực thi lệnh / từ bản chép lời. Hãy nhập lệnh điều khiển trực tiếp.")
            return None
        manager = ConfirmationManager()
        request = manager.begin("use_transcript", hashlib.sha256(text.encode("utf-8")).hexdigest(), text)
        try:
            result = manager.submit(request.id, input_fn("Dùng câu đã nghe làm yêu cầu? [đồng ý / hủy, 30 giây]: "))
            if result.approved:
                return text
            output("Đã bỏ bản chép lời; chưa gửi cho bộ điều phối hoặc lưu bộ nhớ.")
            return None
        finally:
            manager.cancel(request.id)
