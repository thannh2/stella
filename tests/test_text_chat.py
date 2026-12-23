"""Offline tests with a fake client; no network, real keys, or conversation files."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.text_chat import TextChat
from chat_terminal import run_session
from google.genai.errors import ServerError


class TextChatTests(unittest.TestCase):
    def setUp(self):
        self.client = MagicMock()
        self.client.models.generate_content.return_value = SimpleNamespace(text="Answer")
        self.chat = TextChat(self.client, "fake-model")

    def test_followup_includes_previous_question_and_answer(self):
        self.chat.send("My project is Stella.")
        self.chat.send("What is my project called?")
        contents = self.client.models.generate_content.call_args.kwargs["contents"]
        self.assertEqual([item.role for item in contents], ["user", "model", "user"])
        self.assertEqual(contents[0].parts[0].text, "My project is Stella.")
        self.assertEqual(contents[1].parts[0].text, "Answer")
        self.assertEqual(contents[2].parts[0].text, "What is my project called?")

    def test_failed_request_does_not_pollute_followup(self):
        self.chat.send("First")
        self.client.models.generate_content.side_effect = RuntimeError("simulated outage")
        with self.assertRaises(RuntimeError):
            self.chat.send("Failed question")
        self.client.models.generate_content.side_effect = None
        self.chat.send("Next")
        contents = self.client.models.generate_content.call_args.kwargs["contents"]
        self.assertEqual([item.parts[0].text for item in contents], ["First", "Answer", "Next"])

    def test_empty_response_does_not_commit_a_turn(self):
        self.client.models.generate_content.return_value = SimpleNamespace(text=" ")
        with self.assertRaises(ValueError):
            self.chat.send("Question")
        self.assertEqual(self.chat.history, [])

    def test_blank_question_does_not_call_api(self):
        with self.assertRaises(ValueError):
            self.chat.send(" ")
        self.client.models.generate_content.assert_not_called()

    def test_history_keeps_complete_recent_pairs(self):
        for index in range(12):
            self.chat.send(str(index))
        self.assertEqual(len(self.chat.history), 20)
        self.assertEqual(self.chat.history[0].parts[0].text, "2")
        self.assertEqual(self.chat.history[-2].parts[0].text, "11")
        self.assertEqual([item.role for item in self.chat.history], ["user", "model"] * 10)

    def test_new_session_does_not_inherit_history(self):
        self.chat.send("Private session fact")
        other = TextChat(self.client, "fake-model")
        self.assertEqual(other.history, [])


class TerminalTests(unittest.TestCase):
    def test_blank_input_and_quit_do_not_send_requests(self):
        chat = MagicMock()
        inputs = iter([" ", "/quit"])
        outputs = []
        self.assertEqual(run_session(chat, "fake-key", lambda prompt: next(inputs), outputs.append), 0)
        chat.send.assert_not_called()

    def test_error_is_redacted_and_next_question_still_works(self):
        chat = MagicMock()
        chat.send.side_effect = [
            ServerError(503, {"error": {"code": 503, "message": "Busy fake-key"}}),
            "4",
        ]
        inputs = iter(["First", "Second", "/quit"])
        outputs = []
        run_session(chat, "fake-key", lambda prompt: next(inputs), outputs.append)
        text = "\n".join(outputs)
        self.assertIn("503", text)
        self.assertIn("Stella: 4", text)
        self.assertNotIn("fake-key", text)

    def test_end_of_input_exits_without_api_call(self):
        chat = MagicMock()
        def eof(prompt):
            raise EOFError()
        self.assertEqual(run_session(chat, "", eof, lambda message: None), 0)
        chat.send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
