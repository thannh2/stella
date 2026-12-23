# Xác nhận mở app bằng giọng nói

STELLA-035, 24/10/2026. Bước 1 (giọng nói → mở app màn phụ) được người dùng thông báo đã nghiệm thu. Bước này thêm xác nhận bằng lời cho **app YouTube/Spotify**, tùy chọn bật riêng.

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --secondary-apps --voice --speak --voice-confirm
```

## Cách thử

1. Nhập `/spotify` hoặc `/youtube`, hay yêu cầu mở app bằng câu tự nhiên. `/voice` ở dòng `Bạn:` vẫn thu yêu cầu và duyệt bản chép bằng bàn phím như trước.
2. Stella đọc tên app, màn chính/phụ và mã xác nhận ngẫu nhiên ba chữ số, ví dụ “đồng ý mã 4 2 7”. Câu hỏi chữ vẫn hiện app ID và đúng tên màn.
3. Tại câu hỏi xác nhận, nhập `/voice` để bắt đầu thu, rồi nói **“đồng ý mã 4 2 7”** hoặc **“hủy”**. Mã ở đây chỉ là ví dụ; dùng mã Stella vừa đọc.
4. Câu đúng mã, trong hạn 30 giây, mới được duyệt. Stella mở và kiểm tra cửa sổ như trước. Bạn vẫn có thể nhập `y/n` tại câu hỏi thay cho `/voice`.

Mã phát âm từng chữ số; STT có thể trả chữ số liền, tách rời hoặc chữ tiếng Việt “bốn hai bảy”. Câu có phủ định, thiếu/sai mã, có thêm yêu cầu hoặc không rõ đều không duyệt. Không dùng LLM để diễn giải quyền, không tự thử lại. Không có thêm request LLM; mỗi lần thu xác nhận hợp lệ thêm tối đa một request STT.

## Phạm vi và giới hạn

- Thu chỉ bắt đầu khi bạn nhập `/voice` ở câu hỏi đang chờ. Chưa chế độ nghe liên tục hoặc giao tiếp hoàn toàn rảnh tay.
- TTS hoàn tất trước thu. Mã ngẫu nhiên gắn trong adapter của request hiện tại; ID, app/màn, task và thời hạn vẫn được kiểm tra ngoài model.
- Hạn 30 giây tính từ lúc tạo câu hỏi, gồm đọc, thời gian nhập, thu và chờ API. Hết hạn thì không mở; chương trình không tự gia hạn. Đừng chờ lâu trước khi nhập `/voice`.
- Khi `/tts off`, dùng xác nhận bàn phím. Lỗi TTS/STT/VAD trong nhánh voice sẽ hủy; không chuyển sang tự đồng ý. Esc/Ctrl+C hủy và không thực hiện thao tác.
- Câu `y` hoặc “đồng ý” rời ở dòng `Bạn:` không duyệt hay tạo tác vụ mới. Voice confirmation chỉ nối vào hai adapter app, chưa áp dụng cho ghi/quên bộ nhớ hoặc các app khác.
- **Chưa nhận diện người nói hoặc chống giả mạo giọng.** VAD không phân biệt chủ nhân với video; mã giảm rủi ro tiếng nền vô tình đồng ý, không phải xác thực bảo mật. Dùng tai nghe hoặc dừng âm thanh nền. Không dùng nhánh này cho hành động nhạy cảm.
- Không đổi quyền màn chính, không thêm phát nhạc/UI tùy ý. Ảnh hưởng focus khi app khởi động vẫn theo [giới hạn quản lý màn](SECONDARY_APPS.md).

[Báo cáo kiểm thử](reports/tests/2026-10-24-STELLA-035.md): 272 tests đạt, gồm luồng xác nhận → launcher → kiểm chứng màn với audio/STT/Windows giả lập. Chưa thu giọng hoặc gọi API thật trong bước này; cần người dùng nghiệm thu câu xác nhận thật.
