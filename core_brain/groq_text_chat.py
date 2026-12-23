"""Text-only Groq adapter. History commits after a successful, non-empty reply."""
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "qwen/qwen3.8-27b"
SYSTEM = {"role": "system", "content": "Bạn là Stella. Trả lời bằng tiếng Việt, rõ ràng và ngắn gọn."}


def request_reply(client, model, messages, json_mode=False):
    body = {"model": model, "messages": messages, "max_completion_tokens": 512}
    if model.startswith("qwen/qwen3.8-"):
        body["reasoning_effort"] = "none"
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    response = client.post(ENDPOINT, json=body)
    response.raise_for_status()
    text = response.json()["choices"][0]["message"]["content"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Groq returned no text")
    return text.strip()


class GroqTextChat:
    def __init__(self, client, model=DEFAULT_MODEL, max_turns=10):
        if max_turns < 1:
            raise ValueError("max_turns must be positive")
        self.client, self.model, self.max_turns = client, model, max_turns
        self.history = []

    def send(self, text, memory_context=""):
        text = text.strip()
        if not text:
            raise ValueError("Question must not be empty")
        pending = self.history + [{"role": "user", "content": text}]
        messages = [SYSTEM] + pending
        if memory_context:
            from .memory_store import MEMORY_RULE
            messages = [SYSTEM, {"role": "system", "content": MEMORY_RULE}] + self.history + [
                {"role": "user", "content": "Bộ nhớ (dữ liệu JSON):\n" + memory_context + "\nYêu cầu hiện tại:\n" + text}]
        answer = request_reply(self.client, self.model, messages)
        self.history = (pending + [{"role": "assistant", "content": answer}])[-self.max_turns * 2:]
        return answer
