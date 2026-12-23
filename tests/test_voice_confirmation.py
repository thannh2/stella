"""Spoken approval contract and terminal app flow; fake audio/STT/Windows only."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_audio.voice_confirmation import VoiceConfirmation, matches_approval
from core_brain.confirmation import ConfirmationManager
from core_brain.app_catalog import AppCatalog
from core_brain.displays import Display
from core_brain.installed_youtube import InstalledSpotifyTool
from core_brain.memory_store import MemoryStore
from core_brain.task_manager import TaskManager
from chat_terminal import run_session


class VoiceConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.manager = ConfirmationManager(clock=lambda: self.now)
        self.request = self.manager.begin("open_managed_app", "spotify|side", "Mở Spotify trên màn phụ")
        self.voice, self.speaker = MagicMock(), MagicMock()
        self.voice.transcriber.transcribe.return_value = "đồng ý mã 4 2 7"
        self.adapter = VoiceConfirmation(self.voice, self.speaker, lambda _: "/voice", lambda _: None, lambda: "427")

    def test_exact_code_and_digit_words_accepted_but_not_negated_or_extra_text(self):
        for text in ["Đồng ý mã 427.", "đồng ý 4 2 7", "đồng ý mã bốn hai bảy", "đồng ý mã ４２７"]:
            self.assertTrue(matches_approval(text, "427"))
        for text in ["đồng ý", "y", "không đồng ý mã 427", "đồng ý mã 428", "đồng ý mã 427 rồi mở app khác", "/main"]:
            self.assertFalse(matches_approval(text, "427"))

    def test_playback_finishes_before_capture_and_single_upload(self):
        order = []
        self.adapter.speak = lambda _: order.append("speak")
        self.voice.recorder.record.side_effect = lambda _: order.append("record") or b"wav"
        result = self.adapter.confirm(self.manager, self.request, "prompt")
        self.assertTrue(result.approved)
        self.assertEqual(order, ["speak", "record"])
        self.voice.transcriber.transcribe.assert_called_once_with(b"wav")
        self.assertFalse(self.manager.submit(self.request.id, "y").approved)

    def test_keyboard_reply_never_records(self):
        self.adapter.input_fn = lambda _: "y"
        self.assertTrue(self.adapter.confirm(self.manager, self.request, "prompt").approved)
        self.voice.recorder.record.assert_not_called()

    def test_wrong_code_decline_or_plain_yes_never_approve(self):
        for text in ["đồng ý mã 123", "đồng ý", "hủy", "không", "mở YouTube"]:
            request = self.manager.begin("open", "spotify|side", "Spotify")
            self.voice.transcriber.transcribe.return_value = text
            self.assertFalse(self.adapter.confirm(self.manager, request, "prompt").approved)

    def test_expiry_during_playback_does_not_open_microphone(self):
        self.adapter.speak = lambda _: setattr(self, "now", 31)
        self.assertFalse(self.adapter.confirm(self.manager, self.request, "prompt").approved)
        self.voice.recorder.record.assert_not_called()

    def test_expiry_during_recording_does_not_upload(self):
        self.voice.recorder.record.side_effect = lambda _: setattr(self, "now", 31) or b"wav"
        self.assertFalse(self.adapter.confirm(self.manager, self.request, "prompt").approved)
        self.voice.transcriber.transcribe.assert_not_called()

    def test_expiry_during_stt_never_approves(self):
        self.voice.transcriber.transcribe.side_effect = lambda _: setattr(self, "now", 31) or "đồng ý mã 427"
        self.assertFalse(self.adapter.confirm(self.manager, self.request, "prompt").approved)

    def test_replaced_request_cannot_be_approved_by_old_transcript(self):
        def replacement(_):
            self.manager.begin("open", "youtube|side", "YouTube")
            return "đồng ý mã 427"
        self.voice.transcriber.transcribe.side_effect = replacement
        self.assertFalse(self.adapter.confirm(self.manager, self.request, "prompt").approved)

    def test_recognition_error_or_no_speech_cancels_without_retry(self):
        self.voice.transcriber.transcribe.side_effect = ValueError("no speech")
        self.assertFalse(self.adapter.confirm(self.manager, self.request, "prompt").approved)
        self.voice.transcriber.transcribe.assert_called_once()
        self.assertFalse(self.manager.is_pending(self.request.id))

    def test_speaker_failure_does_not_start_microphone(self):
        self.adapter.speak = MagicMock(side_effect=RuntimeError("TTS failed"))
        self.assertFalse(self.adapter.confirm(self.manager, self.request, "prompt").approved)
        self.voice.recorder.record.assert_not_called()

    def test_interrupt_cancels_request(self):
        self.voice.recorder.record.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.adapter.confirm(self.manager, self.request, "prompt")
        self.assertFalse(self.manager.is_pending(self.request.id))

    def test_spoken_app_flow_launches_and_verifies_secondary_without_llm(self):
        with tempfile.TemporaryDirectory() as folder, MemoryStore(Path(folder)/"test.db") as store:
            task_manager = TaskManager()
            screen = Display("side", "DISPLAY2", False, (-1080, 0, 0, 1920), (-1080, 0, 0, 1920))
            tool = InstalledSpotifyTool(store, task_manager, displays=lambda: [screen])
            chat = MagicMock(task_manager=task_manager)
            speaker = MagicMock(voice="Microsoft An")
            commands = iter(["/spotify", "/voice", "/quit"])
            with patch("core_audio.voice_confirmation.secrets.randbelow", return_value=327), \
                 patch("core_brain.installed_youtube.AppCatalog.discover", return_value=AppCatalog([{"Name":"Spotify","AppID":"music"}])), \
                 patch("core_brain.installed_youtube.find_app_windows", return_value=([], None)), \
                 patch("core_brain.installed_youtube.open_app") as launch, \
                 patch("core_brain.installed_youtube.app_window", return_value=(12, 34)), \
                 patch("core_brain.installed_youtube.place_window") as move, \
                 patch("core_brain.installed_youtube.window_on_display", return_value=True):
                run_session(chat, "", provider="groq", spotify=tool, voice=self.voice, speaker=speaker,
                            voice_confirm=True, restrict_displays=True, input_fn=lambda _: next(commands), output=lambda _: None)
            launch.assert_called_once()
            move.assert_called_once_with(12, 34, screen)
            chat.send.assert_not_called()
            self.assertIn("Spotify", speaker.speak.call_args_list[0].args[0])

    def test_tts_off_uses_keyboard_confirmation(self):
        voice, speaker, spotify, chat = MagicMock(), MagicMock(), MagicMock(), MagicMock()
        chat.task_manager = TaskManager()
        manager = ConfirmationManager()
        request = manager.begin("open", "spotify|side", "Spotify")
        spotify.open.side_effect = lambda *args: str(spotify.confirm_request(manager, request, "prompt").approved)
        commands = iter(["/tts off", "/spotify", "y", "/quit"])
        run_session(chat, "", provider="groq", spotify=spotify, voice=voice, speaker=speaker,
                    voice_confirm=True, input_fn=lambda _: next(commands), output=lambda _: None)
        voice.recorder.record.assert_not_called()
        speaker.speak.assert_not_called()
