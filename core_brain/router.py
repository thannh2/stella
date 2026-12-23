from dataclasses import dataclass
import re
import logging
from .gemini_api_brain import APIUnavailable

log = logging.getLogger(__name__)


@dataclass
class Reply:
    display: str
    speech: str
    code: str
    route: str
    clipboard_error: str = ""


def postprocess(text, route, copier=None):
    blocks = re.findall(r"```[^\n`]*\n(.*?)```", text, re.DOTALL)
    spoken = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    spoken = re.sub(r"```.*\Z", "", spoken, flags=re.DOTALL)
    spoken = re.sub(r"`([^`]+)`", r"\1", spoken)
    spoken = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", spoken)
    spoken = re.sub(r"https?://\S+", "", spoken)
    long_lines = [line for line in spoken.splitlines() if len(line) > 160 and
                  re.match(r"\s*(?:pip |python |powershell |npm |docker |git )", line)]
    for line in long_lines:
        spoken = spoken.replace(line, "")
    code = "\n\n".join(block.strip() for block in blocks + long_lines)
    error = ""
    if code:
        try:
            if copier is None:
                import pyperclip
                copier = pyperclip.copy
            copier(code)
        except Exception as exc:
            error = str(exc)
            log.warning("Clipboard failed: %s", exc)
    spoken = re.sub(r"[*#_~]", "", spoken)
    spoken = re.sub(r"\s+", " ", spoken).strip()
    spoken = " ".join(re.split(r"(?<=[.!?。])\s+", spoken)[:3])
    if not spoken and code:
        spoken = "Mình đã để đoạn code trên màn hình." if error else "Mình đã chép đoạn code vào clipboard."
    return Reply(text, spoken, code, route, error)


class Router:
    def __init__(self, api, web, memory):
        self.api, self.web, self.memory = api, web, memory

    def answer(self, prompt, mode="auto", copier=None):
        prompt = prompt.strip()
        if not prompt:
            raise ValueError("Câu hỏi đang trống")
        if mode not in {"auto", "api", "web"}:
            raise ValueError("Unknown route mode")
        context = self.memory.context(prompt)
        deep = any(word in prompt.casefold() for word in ("dùng web", "suy nghĩ kỹ", "phân tích sâu"))
        route = "web" if mode == "web" or (mode == "auto" and deep) else "api"
        if route == "web":
            text = self.web.answer(prompt, context)
        else:
            try:
                text = self.api.answer(prompt, context)
            except APIUnavailable:
                if mode == "api":
                    raise
                route = "web"
                text = self.web.answer(prompt, context)
        self.memory.remember_turn(prompt, text)
        return postprocess(text, route, copier)
