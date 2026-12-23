"""Provider selection and Groq history/error tests. All requests are mocked."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chat_terminal
from core_brain.groq_text_chat import GroqTextChat


class GroqHistoryTests(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self.status = 200
        self.answer = "Đã nhận."
        def respond(request):
            self.sent.append(json.loads(request.content))
            payload = ({"choices": [{"message": {"content": self.answer}}]} if self.status == 200
                       else {"error": {"message": "Quota exceeded for fake-secret"}})
            return httpx.Response(self.status, json=payload)
        self.client = httpx.Client(transport=httpx.MockTransport(respond))
        self.addCleanup(self.client.close)
        self.chat = GroqTextChat(self.client)

    def test_followup_receives_prior_question_and_answer(self):
        self.chat.send("Project Stella")
        self.chat.send("What project?")
        messages = self.sent[-1]["messages"]
        self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant", "user"])
        self.assertEqual(messages[1]["content"], "Project Stella")
        self.assertEqual(messages[2]["content"], "Đã nhận.")

    def test_failed_turn_is_excluded_from_next_request(self):
        self.chat.send("First")
        self.status = 429
        with self.assertRaises(httpx.HTTPStatusError):
            self.chat.send("Failed")
        self.status = 200
        self.chat.send("Next")
        self.assertEqual([m["content"] for m in self.sent[-1]["messages"][1:]],
                         ["First", "Đã nhận.", "Next"])

    def test_empty_reply_does_not_change_history(self):
        self.answer = " "
        with self.assertRaises(ValueError):
            self.chat.send("Question")
        self.assertEqual(self.chat.history, [])

    def test_history_is_limited_to_ten_complete_pairs(self):
        for index in range(12):
            self.chat.send(str(index))
        self.assertEqual(len(self.chat.history), 20)
        self.assertEqual(self.chat.history[0]["content"], "2")
        self.assertEqual(self.chat.history[-2]["content"], "11")

    def test_terminal_reports_groq_quota_and_redacts_key(self):
        self.status = 429
        inputs = iter(["Question", "/quit"])
        outputs = []
        chat_terminal.run_session(self.chat, "fake-secret",
                                  lambda prompt: next(inputs), outputs.append, provider="groq")
        output = "\n".join(outputs)
        self.assertIn("Groq (HTTP 429)", output)
        self.assertNotIn("fake-secret", output)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.chat.history, [])


class ProviderSelectionTests(unittest.TestCase):
    def test_default_remains_gemini(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(chat_terminal.select_provider(), "gemini")

    def test_cli_selection_overrides_environment(self):
        with patch.dict(os.environ, {"CHAT_PROVIDER": "gemini"}, clear=True):
            self.assertEqual(chat_terminal.select_provider("groq"), "groq")

    def test_environment_provider_is_normalized(self):
        with patch.dict(os.environ, {"CHAT_PROVIDER": " GROQ "}, clear=True):
            self.assertEqual(chat_terminal.select_provider(), "groq")

    def test_invalid_provider_is_rejected(self):
        with patch.dict(os.environ, {"CHAT_PROVIDER": "typo"}, clear=True):
            with self.assertRaises(ValueError):
                chat_terminal.select_provider()

    def test_groq_can_start_without_gemini_key(self):
        settings = SimpleNamespace(api_key="", model="unused")
        with patch.object(chat_terminal, "load_settings", return_value=settings), \
             patch.dict(os.environ, {"GROQ_API_KEY": "fake-secret"}, clear=True), \
             patch.object(sys, "argv", ["chat_terminal.py", "--provider", "groq"]), \
             patch("httpx.Client"), patch.object(chat_terminal, "run_session", return_value=0) as run, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(chat_terminal.main(), 0)
        self.assertEqual(run.call_args.kwargs["provider"], "groq")

    def test_missing_groq_key_does_not_call_client(self):
        settings = SimpleNamespace(api_key="unused", model="unused")
        with patch.object(chat_terminal, "load_settings", return_value=settings), \
             patch.dict(os.environ, {}, clear=True), \
             patch.object(sys, "argv", ["chat_terminal.py", "--provider", "groq"]), \
             patch("httpx.Client") as client, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(chat_terminal.main(), 1)
            client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
