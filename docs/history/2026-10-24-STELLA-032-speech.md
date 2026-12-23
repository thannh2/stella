# STELLA-032 — TTS Windows cơ bản

24/10/2026, Asia/Saigon. Commit chưa có.

Thêm windows_speech.py/.ps1, --speak, --tts-voice, /tts on|off|test, /voices. WinRT chọn vi-VN đã cài (Microsoft An), dữ liệu JSON stdin, WAV RAM; helper ẩn, giới hạn, ngắt Ctrl+C. Đọc đồng bộ, không thu microphone đồng thời. Không thay .env/registry/Windows default voice hoặc cài phụ thuộc.

238 tests và render/phát mẫu thật hoàn thành. Không coi đây là custom voice, voice confirmation hoặc nghiệm thu toàn luồng giọng nói. [Hướng dẫn](../SPOKEN_REPLIES.md), [báo cáo](../reports/tests/2026-10-24-STELLA-032.md).
