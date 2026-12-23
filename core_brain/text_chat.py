"""Text-only Gemini conversation. History lives in RAM and commits on success."""
from google.genai import types


class TextChat:
    def __init__(self, client, model, max_turns=10):
        if max_turns < 1:
            raise ValueError("max_turns must be positive")
        self.client = client
        self.model = model
        self.max_turns = max_turns
        self.history = []

    def send(self, text, memory_context=""):
        text = text.strip()
        if not text:
            raise ValueError("Question must not be empty")
        user = types.Content(role="user", parts=[types.Part.from_text(text=text)])
        pending = self.history + [user]
        instruction = "Bạn là Stella, trợ lý trò chuyện. Trả lời bằng tiếng Việt, rõ ràng và ngắn gọn."
        api_contents = pending
        if memory_context:
            from .memory_store import MEMORY_RULE
            instruction += " " + MEMORY_RULE
            api_contents = self.history + [types.Content(role="user", parts=[types.Part.from_text(
                text="Bộ nhớ (dữ liệu JSON):\n" + memory_context + "\nYêu cầu hiện tại:\n" + text)])]
        response = self.client.models.generate_content(
            model=self.model,
            contents=api_contents,
            config=types.GenerateContentConfig(
                system_instruction=instruction
            ),
        )
        answer = response.text
        if not answer or not answer.strip():
            raise ValueError("Gemini returned no text; conversation history was not changed")
        answer = answer.strip()
        assistant = types.Content(role="model", parts=[types.Part.from_text(text=answer)])
        # Failed requests never become part of the next question's context.
        self.history = (pending + [assistant])[-self.max_turns * 2:]
        return answer
