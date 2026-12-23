# STELLA-031 — Đầu vào giọng nói chủ động

STELLA-033 bổ sung [VAD, lọc nhiễu và kiểm tra metadata STT](VOICE_NOISE.md). Tiếng người từ YouTube có thể vẫn được nhận; dùng tai nghe/tạm dừng âm thanh nền, kiểm tra thiết bị và duyệt bản chép. Nhãn mới không khẳng định người nói là bạn. Hợp đồng STT nay dùng verbose_json thay json.

Ngày 24/10/2026, Asia/Saigon. STELLA-031 nhập giọng nói; STELLA-032 đã bổ sung [TTS Windows cơ bản](SPOKEN_REPLIES.md) với --speak. Chưa giọng mẫu hoặc xác nhận thao tác bằng giọng nói.

## Dùng thử

Thoát phiên cũ rồi chạy:

```bat
cd /d D:\Project\stella
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --youtube-tools --voice
```

```text
/microphones
/voice
```

/voice bắt đầu thu ngay từ đầu vào Windows mặc định. Nói “mở YouTube”, nhấn Enter để kết thúc thu; tối đa 10 giây. Esc/Ctrl+C hủy bản thu. Chờ bản chép “Stella nghe: ...”; nhập y hoặc đồng ý để dùng câu này, hủy để bỏ. Sau đó nếu là yêu cầu mở app, Stella vẫn hỏi xác nhận app/màn như trước bằng bàn phím. Xác nhận transcript không thay thế xác nhận thao tác.

Không mở microphone ở startup, không luôn nghe hoặc chạy wake word. Không có /voice thì hội thoại chữ như cũ. Không chạy TTS hoặc model STT local.

## Thiết bị và thời lượng

/microphones liệt kê chỉ số đầu vào PortAudio của phiên hiện tại; không thu âm. Các host API có thể liệt kê cùng thiết bị nhiều lần. Để chọn rõ, khởi động lại với:

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --youtube-tools --voice --mic-device 1 --voice-seconds 10
```

ID 1 chỉ là ví dụ; dùng ID từ /microphones. Cho phép 2–20 giây. Chọn microphone thật, không chọn stereo mix/loopback nếu không muốn chép tiếng đang phát. Windows cần cho phép ứng dụng desktop truy cập microphone. Nếu thiết bị không hỗ trợ mono PCM16 16 kHz hoặc mất mẫu thì báo lỗi, không tự đổi thiết bị hay model.

## Dữ liệu và API

RawInputStream đọc buffer, không cần NumPy. WAV mono PCM16 16 kHz được tạo trong RAM; không ghi file âm thanh/profile giọng. Sau thu, gửi một request tới Groq audio/transcriptions, model whisper-large-v3-turbo, language vi. Dùng GROQ_API_KEY đang có, không key mới. Audio dưới khoảng 641 KB ở 20 giây. Bản thu quá ngắn/gần im lặng/mất mẫu không gửi; ngưỡng biên độ đơn giản không phải nhận dạng tiếng nói.

Chép lời tiêu hạn mức STT riêng; không bảo đảm API miễn phí/luôn sẵn. Không retry hoặc fallback. Một request STT trước các request chat/extraction bình thường. Chưa đưa STT vào ngân sách token/chi phí toàn phiên. Việc xóa RAM không thu hồi dữ liệu đã gửi provider.

Transcript được hiển thị bằng JSON để ký tự điều khiển không được in thẳng. Cần duyệt trong 30 giây trước khi đưa vào router hoặc extractor. Không biến transcript bắt đầu bằng / thành lệnh terminal, đặc biệt /main và /memory. Chính sách màn phụ vẫn giữ; yêu cầu YouTube màn chính phải qua selector/xác nhận hiện có. Không có quyền mới chỉ vì đầu vào là giọng nói.

## Nghiệm thu còn cần người dùng

1. /voice, nói một câu, kiểm tra bản chép đúng tiếng Việt; hủy thì không hành động.
2. Nói mở YouTube; duyệt câu chép và duyệt app; kiểm tra cửa sổ trên màn phụ.
3. Thử im lặng, Esc, nghe sai, lỗi quota/kết nối; không được tự mở app hoặc ghi nhớ.
4. Khi bật --extract-memory, thử câu nhớ sở thích rồi duyệt cả transcript và đề xuất nhớ.

228 tests giả lập đã đạt; đã đọc thiết bị và kiểm tra hỗ trợ định dạng, chưa thu/gửi giọng người dùng hoặc đo chất lượng/độ trễ thật. Chưa chống echo bằng mô hình, chưa tự nhận người nói; duyệt bàn phím vẫn cần thiết. Đây là thu chủ động bằng lệnh rồi Enter kết thúc, chưa phím giữ để nói toàn hệ thống.

## Nguồn

- [Groq Speech to Text](https://console.groq.com/docs/speech-to-text): endpoint, model đa ngôn ngữ, WAV và language.
- [sounddevice Raw Streams](https://python-sounddevice.readthedocs.io/en/latest/api/raw-streams.html): buffer thu âm không cần NumPy.

[Báo cáo](reports/tests/2026-10-24-STELLA-031.md).
