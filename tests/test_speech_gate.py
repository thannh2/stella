"""No microphone/network: silence rejection, cropping, metadata and speaker limits."""
from array import array
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_audio.speech_gate import filter_speech, validate_transcript_metadata, wav_bytes
from core_audio.terminal_voice import GroqTranscriber, WindowsRecorder


class SpeechGateTests(unittest.TestCase):
    def test_known_loopback_input_is_rejected_before_opening_stream(self):
        sd = MagicMock()
        sd.query_devices.return_value = {"name": "Stereo Mix (Realtek Audio)"}
        with patch.dict(sys.modules, {"sounddevice": sd}):
            with self.assertRaises(ValueError):
                WindowsRecorder().record(lambda _: None)
        sd.RawInputStream.assert_not_called()

    def test_real_vad_rejects_silence_dc_offset_and_single_peak_without_upload(self):
        samples = [array("h", [0] * 32000), array("h", [700] * 32000), array("h", [0] * 31999 + [2000])]
        for pcm in samples:
            client = MagicMock()
            with self.assertRaises(ValueError):
                GroqTranscriber(client).transcribe(wav_bytes(pcm.tobytes()))
            client.post.assert_not_called()

    def test_short_vad_burst_is_not_enough_to_upload(self):
        vad = MagicMock()
        vad.is_speech.side_effect = [True] * 3 + [False] * 47
        pcm = array("h", [500, -500] * (480 * 50 // 2))
        with self.assertRaises(ValueError):
            filter_speech(wav_bytes(pcm.tobytes()), vad)

    def test_voice_region_is_padded_and_silence_trimmed(self):
        vad = MagicMock()
        vad.is_speech.side_effect = [False] * 20 + [True] * 20 + [False] * 30
        pcm = array("h", [500, -500] * (480 * 70 // 2))
        cropped = filter_speech(wav_bytes(pcm.tobytes()), vad)
        with wave.open(io.BytesIO(cropped), "rb") as stream:
            self.assertEqual(stream.getnframes(), 34 * 480)
            self.assertEqual(stream.getframerate(), 16000)

    def test_vad_is_not_speaker_identity_and_detected_background_speech_still_needs_review(self):
        # The same speech-presence labels can describe a video or a human user.
        vad = MagicMock()
        vad.is_speech.return_value = True
        pcm = array("h", [500, -500] * 16000)
        self.assertTrue(filter_speech(wav_bytes(pcm.tobytes()), vad))

    def test_missing_or_suspicious_confidence_is_rejected(self):
        good = dict(no_speech_prob=.01, avg_logprob=-.1, compression_ratio=1)
        for segment in [None, {}, good | {"no_speech_prob": .9}, good | {"avg_logprob": -2},
                        good | {"compression_ratio": 3}, good | {"no_speech_prob": float("nan")},
                        good | {"avg_logprob": True}]:
            with self.assertRaises(ValueError):
                validate_transcript_metadata({"segments": [segment]})
        for payload in [{}, {"segments": []}]:
            with self.assertRaises(ValueError):
                validate_transcript_metadata(payload)

    def test_clear_confidence_is_accepted_without_claiming_speaker_identity(self):
        validate_transcript_metadata({"segments": [dict(no_speech_prob=.01, avg_logprob=-.1, compression_ratio=1)]})

    def test_suspicious_api_result_is_not_returned_as_a_command(self):
        client = MagicMock()
        client.post.return_value.json.return_value = {"text": "Subscribe", "segments": [
            {"no_speech_prob": .95, "avg_logprob": -2}]}
        pcm = array("h", [500, -500] * 16000)
        with self.assertRaises(ValueError):
            GroqTranscriber(client, speech_filter=lambda audio: audio).transcribe(wav_bytes(pcm.tobytes()))
        client.post.assert_called_once()


if __name__ == "__main__":
    unittest.main()
