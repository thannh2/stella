"""Check local routing without opening apps or calling any API."""
from pathlib import Path
import sys
import unicodedata
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.local_commands import handle_local_command
from chat_terminal import run_session


class LocalCommandTests(unittest.TestCase):
    def test_explicit_aliases_launch_only_notepad(self):
        aliases = ["mở notepad", "MO NOTEPAD", " open   NOTEPAD ",
                   unicodedata.normalize("NFD", "mở notepad")]
        for text in aliases:
            with self.subTest(text=text), patch("core_brain.local_commands.subprocess.Popen") as launch:
                self.assertIn("Notepad", handle_local_command(text))
                launch.assert_called_once_with(["notepad.exe"], shell=False)

    def test_mentions_negations_and_extra_commands_do_not_launch(self):
        for text in ("đừng mở notepad", "cách mở notepad", "mở notepad và xóa file",
                     "mở notepad.exe & calc", "notepad", "mở calculator"):
            with self.subTest(text=text), patch("core_brain.local_commands.subprocess.Popen") as launch:
                self.assertIsNone(handle_local_command(text))
                launch.assert_not_called()

    def test_launch_error_does_not_report_success(self):
        with patch("core_brain.local_commands.subprocess.Popen", side_effect=FileNotFoundError()):
            result = handle_local_command("mở notepad")
        self.assertIn("Không mở được", result)
        self.assertNotIn("Đã gửi", result)

    def test_local_command_never_calls_chat(self):
        chat = MagicMock()
        inputs = iter(["mở notepad", "/quit"])
        outputs = []
        with patch("core_brain.local_commands.subprocess.Popen") as launch:
            run_session(chat, "fake-key", lambda prompt: next(inputs), outputs.append, provider="groq")
        launch.assert_called_once()
        chat.send.assert_not_called()
        self.assertIn("Đã gửi yêu cầu mở Notepad.", "\n".join(outputs))

    def test_launch_failure_is_not_sent_to_ai(self):
        chat = MagicMock()
        inputs = iter(["mở notepad", "/quit"])
        outputs = []
        with patch("core_brain.local_commands.subprocess.Popen", side_effect=PermissionError()):
            run_session(chat, "fake-key", lambda prompt: next(inputs), outputs.append)
        chat.send.assert_not_called()
        self.assertIn("Không mở được Notepad", "\n".join(outputs))

    def test_normal_chat_still_reaches_provider(self):
        chat = MagicMock()
        chat.send.return_value = "4"
        inputs = iter(["2 + 2?", "/quit"])
        with patch("core_brain.local_commands.subprocess.Popen") as launch:
            run_session(chat, "fake-key", lambda prompt: next(inputs), lambda text: None)
        chat.send.assert_called_once_with("2 + 2?")
        launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
