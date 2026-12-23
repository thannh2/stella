# STELLA-033 — Im lặng, âm thanh nền và bản chép sai

24/10/2026, Asia/Saigon. Người dùng không nói nhưng nhận bản chép “Hãy subscribe...” và xác nhận có YouTube/nhạc/âm thanh khác đang phát. Chưa có file bản thu nên chưa thể phân biệt chắc chắn tiếng loa bị thu với STT hallucination. Người dùng chọn n nên không có lệnh/router/ghi nhớ từ bản chép này.

Đọc thiết bị hiện tại (không thu): mặc định index 1, Microphone (Realtek(R) Audio). Đây không phải tên Stereo Mix; vẫn có thể thu tiếng loa qua không khí. Thiết bị/mặc định có thể thay đổi theo phiên Windows.

## Bản sửa

- Hiện tên đầu vào trước thu; nhắc tai nghe/tạm dừng tiếng nền. Từ chối trước mở stream nếu tên chứa các nhãn loopback thông dụng Stereo Mix, What U Hear, loopback, Wave Out Mix. Kiểm tra tên chỉ là heuristic, không nhận diện mọi thiết bị ảo.
- Thêm WebRTC VAD mode 3, PCM16 mono 16 kHz, frame 30 ms; không cần NumPy/Torch/GPU. Bỏ DC offset ở input classifier, RMS tối thiểu 120; cần 15 frame có tiếng nói (450 ms) và một chuỗi ít nhất 5 frame (150 ms). Cắt phần đầu/cuối không tiếng nói, chừa khoảng 210 ms.
- VAD không đạt: không gọi STT. Thiếu thư viện hoặc lỗi bộ lọc không được bỏ qua để vẫn upload.
- Groq dùng verbose_json. Thiếu segments/chỉ số không hợp lệ, no_speech_prob >= 0.6, avg_logprob < -1.2 hoặc compression_ratio > 2.4: không dùng bản chép; đề nghị thu lại. Đây là ngưỡng kỹ thuật khởi đầu chưa hiệu chỉnh trên dữ liệu thực của người dùng.
- Giao diện đổi từ “Stella nghe” sang “Bản chép âm thanh (chưa xác định người nói)”. Duyệt keyboard và kiểm tra quyền màn hình giữ nguyên. Không blacklist câu subscribe vì người dùng có thể thật sự nói câu đó.

## Giới hạn và cách thử

VAD nhận có tiếng nói, không nhận danh tính người nói. Video có tiếng người rõ có thể qua VAD và có confidence STT cao; bản sửa không tự loại giọng video. Không có speaker verification, beamforming hoặc acoustic echo cancellation trong đường này. Không tự tắt/điều khiển app nhạc của người dùng.

1. Dùng tai nghe hoặc tạm dừng âm thanh nền.
2. /microphones để kiểm tra tên, chọn microphone thật bằng --mic-device nếu cần. Không dùng ID ví dụ khi danh sách đã đổi.
3. /voice rồi im lặng: kiểm tra thông báo không đủ tiếng nói. Sau đó nói rõ một câu ngắn và kiểm tra bản chép.
4. Nếu vẫn sai, hủy bản chép. Có thể cần điều chỉnh gain/vị trí microphone hoặc bộ lọc dựa trên bản thu thử được người dùng chủ động cung cấp.

Không mở microphone hoặc gửi audio thật trong STELLA-033. 246 tests đạt: có chạy WebRTC thật trên tín hiệu im lặng/DC/xung tổng hợp, phần speech/crop/metadata giả lập. Chưa chứng minh tỷ lệ chặn nhiễu trên môi trường thực. [Báo cáo](reports/tests/2026-10-24-STELLA-033.md).

[WebRTC VAD wrapper](https://github.com/daanzu/py-webrtcvad-wheels) mô tả phát hiện có tiếng nói; [Groq metadata](https://console.groq.com/docs/speech-to-text) mô tả no_speech_prob, avg_logprob và compression_ratio, không phải xác thực danh tính.
