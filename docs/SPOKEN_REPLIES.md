# STELLA-032 — Stella trả lời thành tiếng

24/10/2026, Asia/Saigon. TTS cơ bản dùng giọng Windows đã cài, không API TTS/model clone hoặc tải giọng mới.

## Chạy

```bat
cd /d D:\Project\stella
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --youtube-tools --voice --speak
```

```text
/voices
/tts test
/voice
```

/tts test đọc một câu mẫu, không gọi LLM hoặc mở app. /voice thu như STELLA-031; sau khi bạn duyệt transcript và xác nhận thao tác, câu trả lời/kết quả có tiền tố Stella được đọc. Câu xác nhận và duyệt transcript hiện vẫn nhập bằng bàn phím, chưa được đọc/tự nhận bằng voice.

- /tts off: tắt đọc trong phiên, vẫn giữ chữ.
- /tts on: bật lại đọc.
- /voices: danh sách giọng Windows, không mở microphone.
- Ctrl+C **khi đang đọc**: ngắt worker giọng nói và trở lại dòng nhập. Không phát lại hoặc thực hiện lại tác vụ.

Đọc đồng bộ trong bản đầu, chưa nhập được lệnh /stop khi đang đọc; dùng Ctrl+C. /stop vẫn xử lý tác vụ tại prompt như trước. Ngắt giọng không hoàn tác ứng dụng đã mở hoặc bộ nhớ đã ghi.

## Giọng và tài nguyên

Mặc định chọn giọng vi-VN đã cài; máy thử có Microsoft An. Có thể chọn tên chính xác bằng --tts-voice "Microsoft An". Không tự lấy giọng tiếng Anh thay tiếng Việt nếu thiếu vi-VN. Khởi tạo TTS lỗi thì terminal báo và tiếp tục bằng chữ; lỗi lúc phát thì tắt TTS trong phiên, không chạy lại thao tác.

WindowsSpeaker dùng helper PowerShell ẩn với Windows.Media.SpeechSynthesis (WinRT). Nội dung là JSON qua stdin, không ghép vào câu lệnh PowerShell hoặc SSML. WAV được tổng hợp và phát trong RAM, không lưu file giọng, không đổi registry, giọng mặc định Windows hoặc cài thư viện mới. Giọng clone legacy tts_voice_clone.py chưa được nối.

Mỗi câu đọc tối đa 500 ký tự; bỏ code block, dấu Markdown đơn giản và thay URL bằng “đường dẫn”. Văn bản đầy đủ vẫn hiện terminal. Helper bị giới hạn 45 giây và dừng khi timeout/Ctrl+C. Chỉ dừng process helper của Stella; không đóng app người dùng.

Khởi động PowerShell mỗi câu có độ trễ/tải nhất định, chưa đo CPU/RAM toàn luồng. Không dùng GPU hoặc dịch vụ TTS mạng trong đường này; chat/STT vẫn gọi API như đã chọn. Dữ liệu câu trả lời không được gửi thêm cho một dịch vụ TTS.

## Thu và đọc

Microphone chỉ mở khi /voice; TTS hoàn tất/ngắt trước khi terminal nhận lệnh thu tiếp theo. Không nghe nền hoặc chạy TTS/thu cùng lúc. Đây là tránh thu tiếng của chính Stella theo vòng đời, không phải mô hình chống echo, nhận người nói hoặc bảo đảm không thu âm thanh từ app/loa khác.

## Nghiệm thu

238 tests ngoại tuyến đạt. WinRT thật liệt kê bốn giọng, gồm Microsoft An vi-VN; tổng hợp câu “Xin chào, mình là Stella.” được 88.846 byte trong RAM và phát SoundPlayer.PlaySync hoàn thành (exit 0). Chưa có người dùng đánh giá nghe rõ/tự nhiên hoặc thử Ctrl+C thật. STT của giọng người dùng và voice→app toàn luồng vẫn chờ nghiệm thu chủ động.

Bước tiếp: thử /tts test, /voice và kết quả YouTube trên màn phụ; sau đó mới xác nhận bằng lời và giọng mẫu. [Báo cáo](reports/tests/2026-10-24-STELLA-032.md).

[Microsoft SpeechSynthesizer](https://learn.microsoft.com/en-us/uwp/api/windows.media.speechsynthesis.speechsynthesizer) mô tả engine/giọng đã cài và tổng hợp stream từ văn bản.
