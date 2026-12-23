"""No real microphone or network; bounded capture, upload and transcript approval."""
from array import array
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
import wave
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_audio.terminal_voice import encode_wav, WindowsRecorder, GroqTranscriber, VoiceInput
from chat_terminal import run_session


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.audio = encode_wav(array("h", [500] * 16000).tobytes())
        self.client = MagicMock()
        self.client.post.return_value.json.return_value = {"text": "mở YouTube", "segments": [
            {"no_speech_prob": .01, "avg_logprob": -.1, "compression_ratio": 1}]}

    def test_transcription_uploads_one_wav_with_vietnamese_language(self):
        text = GroqTranscriber(self.client, speech_filter=lambda audio: audio).transcribe(self.audio)
        self.assertEqual(text, "mở YouTube")
        self.client.post.assert_called_once()
        args = self.client.post.call_args.kwargs
        self.assertEqual(args["data"]["language"], "vi")
        self.assertEqual(args["files"]["file"][1], self.audio)
        self.assertEqual(args["data"]["model"], "whisper-large-v3-turbo")

    def test_invalid_or_short_audio_is_not_uploaded(self):
        for audio in [b"broken", encode_wav(b"\0\0" * 100), b"x" * 700001]:
            with self.assertRaises(ValueError):
                GroqTranscriber(self.client, speech_filter=lambda audio: audio).transcribe(audio)
        self.client.post.assert_not_called()

    def test_empty_or_malformed_transcript_is_rejected(self):
        for text in [" ", None, 123, "a" * 2001]:
            self.client.post.return_value.json.return_value = {"text": text}
            with self.assertRaises(ValueError):
                GroqTranscriber(self.client, speech_filter=lambda audio: audio).transcribe(self.audio)

    def test_http_quota_is_not_retried(self):
        response = httpx.Response(429, request=httpx.Request("POST", "https://api.groq.com/"))
        self.client.post.return_value.raise_for_status.side_effect = httpx.HTTPStatusError("quota", request=response.request, response=response)
        with self.assertRaises(httpx.HTTPStatusError):
            GroqTranscriber(self.client, speech_filter=lambda audio: audio).transcribe(self.audio)
        self.client.post.assert_called_once()

    def make_voice(self, transcript="Xin chào"):
        recorder, transcriber = MagicMock(), MagicMock()
        recorder.record.return_value = self.audio
        transcriber.transcribe.return_value = transcript
        return VoiceInput(transcriber, recorder)

    def test_only_approved_transcript_becomes_request(self):
        voice = self.make_voice()
        self.assertEqual(voice.read(lambda _: "y", lambda _: None), "Xin chào")
        self.assertIsNone(voice.read(lambda _: "hủy", lambda _: None))

    def test_transcript_cannot_inject_control_command_or_main_grant(self):
        for text in ["/main mở notepad", "/youtube primary", "/memory set config display.default main"]:
            voice = self.make_voice(text)
            approve = MagicMock(return_value="y")
            self.assertIsNone(voice.read(approve, lambda _: None))
            approve.assert_not_called()

    def test_cancelled_recording_does_not_transcribe(self):
        voice = self.make_voice()
        voice.recorder.record.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            voice.read(lambda _: "y", lambda _: None)
        voice.transcriber.transcribe.assert_not_called()

    def test_terminal_rejected_transcript_never_calls_chat(self):
        chat, voice = MagicMock(), self.make_voice()
        inputs = iter(["/voice", "n", "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None, provider="groq", voice=voice)
        chat.send.assert_not_called()

    def test_terminal_approved_transcript_reaches_chat_once(self):
        chat, voice = MagicMock(), self.make_voice()
        inputs = iter(["/voice", "y", "/quit"])
        run_session(chat, "fake", lambda _: next(inputs), lambda _: None, provider="groq", voice=voice)
        chat.send.assert_called_once_with("Xin chào")

    def test_approved_voice_does_not_bypass_secondary_policy(self):
        chat, voice = MagicMock(), self.make_voice("mở notepad")
        inputs = iter(["/voice", "y", "/quit"])
        with patch("core_brain.local_commands.subprocess.Popen") as launch:
            run_session(chat, "fake", lambda _: next(inputs), lambda _: None,
                        provider="groq", voice=voice, restrict_displays=True)
            launch.assert_not_called()

    def test_capture_is_bounded_without_numpy_or_audio_file(self):
        sd, keyboard = MagicMock(), MagicMock()
        stream = sd.RawInputStream.return_value.__enter__.return_value
        stream.read.return_value = (array("h", [500] * 1600).tobytes(), False)
        keyboard.kbhit.return_value = False
        with patch.dict(sys.modules, {"sounddevice": sd, "msvcrt": keyboard}):
            audio = WindowsRecorder(seconds=2).record(lambda _: None)
        with wave.open(io.BytesIO(audio), "rb") as wav:
            self.assertEqual(wav.getnframes(), 32000)
            self.assertEqual(wav.getnchannels(), 1)
        self.assertEqual(stream.read.call_count, 20)
        sd.RawInputStream.return_value.__exit__.assert_called_once()

    def test_silence_overflow_and_escape_close_capture(self):
        for mode in ["silence", "overflow", "escape"]:
            sd, keyboard = MagicMock(), MagicMock()
            stream = sd.RawInputStream.return_value.__enter__.return_value
            stream.read.return_value = (array("h", [0 if mode == "silence" else 500] * 1600).tobytes(), mode == "overflow")
            keyboard.kbhit.return_value = mode == "escape"
            keyboard.getwch.return_value = "\x1b"
            with patch.dict(sys.modules, {"sounddevice": sd, "msvcrt": keyboard}):
                with self.assertRaises(KeyboardInterrupt if mode == "escape" else ValueError):
                    WindowsRecorder(seconds=2).record(lambda _: None)
            sd.RawInputStream.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
