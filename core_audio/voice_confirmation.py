"""Push-to-record, one-request spoken approval; no LLM interprets authorization."""
import json
import secrets

from core_brain.app_catalog import normalize
from core_brain.confirmation import NO


DIGITS = {word: str(i) for i, word in enumerate(
    ("khong", "mot", "hai", "ba", "bon", "nam", "sau", "bay", "tam", "chin"))}


def matches_approval(text, code):
    if not isinstance(text, str):
        return False
    tokens = normalize(text).rstrip(".!? ").replace(",", " ").split()
    if tokens[:2] != ["dong", "y"]:
        return False
    tokens = tokens[2:]
    if tokens[:1] == ["ma"]:
        tokens = tokens[1:]
    digits = "".join(DIGITS.get(token, token) for token in tokens)
    return digits == code and all(token in DIGITS or token.isascii() and token.isdigit() for token in tokens)


class VoiceConfirmation:
    def __init__(self, voice, speak, input_fn=input, output=print, code_factory=None):
        self.voice, self.speak = voice, speak
        self.input_fn, self.output = input_fn, output
        self.code_factory = code_factory or (lambda: str(secrets.randbelow(900) + 100))

    def confirm(self, manager, request, prompt):
        """Returns a consumed ConfirmationResult, bound to the caller's request ID."""
        if not manager.is_pending(request.id):
            return manager.submit(request.id, "")
        code = self.code_factory()
        if not isinstance(code, str) or len(code) != 3 or not code.isascii() or not code.isdigit():
            raise ValueError("Invalid voice challenge")
        sentence = (request.target_name + ". Để đồng ý, nói: đồng ý mã "
                    + " ".join(code) + ". Để từ chối, nói hủy.")
        try:
            # Synchronous playback ends before recording can start.
            self.speak(sentence)
            if not manager.is_pending(request.id):
                self.output("Yêu cầu xác nhận đã hết hạn hoặc không còn hiệu lực; chưa thu âm.")
                return manager.submit(request.id, "")
            answer = self.input_fn(prompt + "Nhập /voice để trả lời bằng giọng nói, hoặc xác nhận bằng chữ: ")
            if answer.strip().casefold() != "/voice":
                return manager.submit(request.id, answer)
            if not manager.is_pending(request.id):
                return manager.submit(request.id, "")
            self.output("Mã xác nhận lượt này: " + code + ". Chỉ nói sau khi giọng Stella đã dừng; dùng tai nghe/tạm dừng tiếng nền.")
            audio = self.voice.recorder.record(self.output)
            if not manager.is_pending(request.id):
                return manager.submit(request.id, "")
            text = self.voice.transcriber.transcribe(audio)
            self.output("Câu xác nhận nghe được (chưa xác định người nói): " + json.dumps(text, ensure_ascii=False))
            if normalize(text).rstrip(".!? ") in NO:
                return manager.submit(request.id, "n")
            if not matches_approval(text, code):
                self.output("Câu xác nhận không khớp mã; đã hủy, không tự thu lại.")
                return manager.submit(request.id, "n")
            return manager.submit(request.id, "y")
        except (EOFError, KeyboardInterrupt):
            manager.cancel(request.id)
            raise
        except Exception as exc:
            manager.cancel(request.id)
            self.output("Chưa xác nhận bằng giọng nói: " + type(exc).__name__ + "; đã hủy, không tự thử lại.")
            return manager.submit(request.id, "n")
