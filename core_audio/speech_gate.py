"""Conservative speech presence gate; not speaker identity or echo cancellation."""
from array import array
import io
import math
import wave

RATE = 16000
FRAME_BYTES = 960  # 30 ms, PCM16 mono


def wav_bytes(pcm):
    target = io.BytesIO()
    with wave.open(target, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(pcm)
    return target.getvalue()


def filter_speech(audio, vad=None):
    if vad is None:
        import webrtcvad
        vad = webrtcvad.Vad(3)
    with wave.open(io.BytesIO(audio), "rb") as stream:
        if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (1, 2, RATE):
            raise ValueError("Cần WAV mono PCM16 16 kHz cho bộ lọc tiếng nói.")
        pcm = stream.readframes(stream.getnframes())
    frames = [pcm[i:i+FRAME_BYTES] for i in range(0, len(pcm)-FRAME_BYTES+1, FRAME_BYTES)]
    voiced, run, longest = [], 0, 0
    for index, frame in enumerate(frames):
        samples = array("h", frame)
        mean = sum(samples) / len(samples)
        rms = math.sqrt(sum((sample-mean)**2 for sample in samples) / len(samples))
        # Remove DC offset from the classifier input; keep original audio for STT.
        centered = array("h", (max(-32768, min(32767, round(sample-mean))) for sample in samples))
        speech = rms >= 120 and vad.is_speech(centered.tobytes(), RATE)
        run = run+1 if speech else 0
        longest = max(longest, run)
        if speech:
            voiced.append(index)
    if len(voiced) < 15 or longest < 5:
        raise ValueError("Chưa phát hiện đủ tiếng nói trong bản thu; không gửi STT. Hãy kiểm tra microphone và nói lại.")
    start = max(0, voiced[0]-7) * FRAME_BYTES
    end = min(len(pcm), (voiced[-1]+8) * FRAME_BYTES)
    return wav_bytes(pcm[start:end])


def validate_transcript_metadata(payload):
    segments = payload.get("segments")
    if not isinstance(segments, list) or not segments:
        raise ValueError("STT chưa có đủ metadata tiếng nói; hãy thu lại, chưa dùng bản chép.")
    for segment in segments:
        if not isinstance(segment, dict):
            raise ValueError("Metadata STT không hợp lệ.")
        silence, confidence = segment.get("no_speech_prob"), segment.get("avg_logprob")
        if (isinstance(silence, bool) or not isinstance(silence, (int, float)) or not math.isfinite(silence)
                or not 0 <= silence <= 1 or isinstance(confidence, bool)
                or not isinstance(confidence, (int, float)) or not math.isfinite(confidence)):
            raise ValueError("STT thiếu chỉ số tin cậy; chưa dùng bản chép.")
        ratio = segment.get("compression_ratio", 1)
        if isinstance(ratio, bool) or not isinstance(ratio, (int, float)) or not math.isfinite(ratio) or ratio <= 0:
            raise ValueError("Metadata STT không hợp lệ.")
        if silence >= .6 or confidence < -1.2 or ratio > 2.4:
            raise ValueError("Bản chép có dấu hiệu im lặng/nhiễu hoặc độ tin cậy thấp; chưa dùng làm lệnh. Hãy thu lại.")
