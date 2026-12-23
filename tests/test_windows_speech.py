"""No audible output; test voice choice, text-as-data, cancellation and terminal gating."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_audio.windows_speech import WindowsSpeaker, run_worker, spoken_text
from chat_terminal import run_session

VOICES = [{"name": "Microsoft David", "language": "en-US"}, {"name": "Microsoft An", "language": "vi-VN"}]


class WindowsSpeechTests(unittest.TestCase):
    def test_default_selects_vietnamese_without_english_fallback(self):
        with patch("core_audio.windows_speech.run_worker", return_value=VOICES):
            self.assertEqual(WindowsSpeaker().voice, "Microsoft An")
        with patch("core_audio.windows_speech.run_worker", return_value=VOICES[:1]):
            with self.assertRaises(ValueError):
                WindowsSpeaker()

    def test_explicit_voice_must_exist(self):
        with patch("core_audio.windows_speech.run_worker", return_value=VOICES):
            self.assertEqual(WindowsSpeaker("Microsoft David").voice, "Microsoft David")
            with self.assertRaises(ValueError):
                WindowsSpeaker("invented")

    def test_spoken_text_omits_code_and_bounds_length(self):
        self.assertEqual(spoken_text("**Xin chào** ```python\nprint('secret')\n```"), "Xin chào")
        self.assertEqual(len(spoken_text("a" * 1000)), 500)

    def test_user_text_is_json_stdin_not_powershell_code(self):
        child = MagicMock()
        child.returncode = 0
        child.poll.return_value = 0
        child.communicate.return_value = (b'{"bytes":100}', None)
        text = "hello; $(do-not-execute) `quotes`"
        with patch("core_audio.windows_speech.subprocess.Popen", return_value=child) as launch:
            run_worker({"action": "speak", "text": text, "voice": "Microsoft An"})
        command = launch.call_args.args[0]
        self.assertNotIn(text, " ".join(command))
        self.assertIn("Hidden", command)
        self.assertEqual(json.loads(child.communicate.call_args.args[0])["text"], text)

    def test_timeout_or_keyboard_interrupt_terminates_only_worker(self):
        for error in [subprocess.TimeoutExpired("worker", 45), KeyboardInterrupt()]:
            child = MagicMock()
            child.communicate.side_effect = error
            child.poll.return_value = None
            with patch("core_audio.windows_speech.subprocess.Popen", return_value=child):
                with self.assertRaises(type(error)):
                    run_worker({"action": "speak", "text": "test"})
            child.terminate.assert_called_once()
            child.wait.assert_called_once()

    def session(self, commands, speaker=None, voice=None):
        speaker = speaker if speaker is not None else MagicMock(voice="Microsoft An", voices=VOICES)
        chat = MagicMock()
        chat.send.return_value = "Xin chào"
        inputs = iter(commands + ["/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None,
                    provider="groq", speaker=speaker, voice=voice)
        return speaker, chat

    def test_text_reply_is_read_after_chat(self):
        speaker, chat = self.session(["hello"])
        speaker.speak.assert_called_once_with("Xin chào")
        chat.send.assert_called_once_with("hello")

    def test_off_on_and_test_commands_do_not_call_llm(self):
        speaker, chat = self.session(["/tts off", "/tts test", "/tts on", "/tts test", "/voices"])
        self.assertEqual(speaker.speak.call_count, 1)
        chat.send.assert_not_called()

    def test_tts_failure_keeps_text_chat_working(self):
        speaker = MagicMock(voice="Microsoft An", voices=VOICES)
        speaker.speak.side_effect = RuntimeError("failed")
        speaker, chat = self.session(["hello", "next"], speaker=speaker)
        self.assertEqual(chat.send.call_count, 2)
        speaker.speak.assert_called_once()

    def test_interrupting_tts_does_not_exit_chat_or_repeat_action(self):
        speaker = MagicMock(voice="Microsoft An", voices=VOICES)
        speaker.speak.side_effect = [KeyboardInterrupt(), None]
        speaker, chat = self.session(["hello", "next"], speaker=speaker)
        self.assertEqual(chat.send.call_count, 2)
        self.assertEqual(speaker.speak.call_count, 2)

    def test_prompt_and_transcript_preview_are_not_spoken(self):
        voice = MagicMock()
        voice.read.return_value = None
        speaker, chat = self.session(["/voice"], voice=voice)
        speaker.speak.assert_not_called()
        chat.send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
