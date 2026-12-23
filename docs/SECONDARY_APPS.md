# YouTube và Spotify trên màn phụ

STELLA-034, 24/10/2026. Mở app đã cài và xác minh vị trí cửa sổ; chưa phát nhạc hay chọn bài.

STELLA-035 bổ sung [xác nhận bằng giọng nói có mã](VOICE_CONFIRMATION.md) khi bật riêng `--voice-confirm`. Nếu không bật, hướng dẫn xác nhận bàn phím bên dưới vẫn áp dụng.

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --secondary-apps --voice --speak
```

`--secondary-apps` là tên thay thế cho `--youtube-tools`; cả hai bật app-tools và bộ nhớ. `--app-tools` riêng chưa bật hai adapter này.

- `/spotify`: mở Spotify trên màn phụ mặc định, không gọi LLM.
- `/youtube`: mở app YouTube đã cài trên màn phụ mặc định.
- `/displays`, `/display 2`: xem màn và lưu màn phụ; không lưu màn chính làm mặc định.
- `/main /spotify`: cho phép mở trên màn chính trong lượt này. Lượt sau trở lại màn phụ.
- `/voice`: nói “mở Spotify”, duyệt bản chép rồi duyệt đúng app/màn. Chưa xác nhận thao tác bằng giọng nói.

Câu tự nhiên được LLM phân loại; Python tra danh mục Windows và chọn adapter có sẵn. Tên Spotify không phải mẫu câu giao lệnh: bạn có thể diễn đạt khác, nhưng chất lượng hiểu ý phụ thuộc model. Không hỗ trợ tự tạo công cụ/script hoặc app tùy ý trên màn phụ.

Xác nhận gắn với app ID, màn và tác vụ có hạn. `y`, `n`, `OKE` hoặc `okela` rời tại dòng `Bạn:` không gọi LLM và không tạo tác vụ; hãy nhập yêu cầu mới. Quy tắc này cũng áp dụng cho bản chép giọng nói đã duyệt. Ở câu hỏi xác nhận đang chờ, vẫn dùng tập câu đồng ý/hủy hiện có; chưa diễn giải lời xác nhận tự do.

## Nhận diện và kiểm chứng

1. Tìm duy nhất app đúng tên trong Start Menu; kiểm tra lại ID từ lượt tìm của controller.
2. Chọn màn phụ, hỏi xác nhận đúng mục tiêu. Thiếu màn phụ hoặc app mơ hồ thì dừng.
3. Mở qua AppsFolder; lấy cửa sổ có AppUserModelID khớp chính xác. Ưu tiên danh tính trên cửa sổ; nếu không có, đọc danh tính tiến trình với quyền query-only qua [GetApplicationUserModelId](https://learn.microsoft.com/en-us/windows/win32/api/appmodel/nf-appmodel-getapplicationusermodelid). Không đoán theo tên tiến trình hoặc tiêu đề cửa sổ.
4. Kiểm tra lại tác vụ, màn và cửa sổ trước khi chuyển; đo vị trí sau khi chuyển. Không xác định được thì báo chưa xác minh và không tự mở lại.

Đây là quản lý cửa sổ trong phiên desktop chung. App có thể xuất hiện hoặc giành focus trên màn chính trước khi Stella chuyển sang màn phụ; chưa có cách ly bàn phím/chuột giữa hai màn. Không có bằng chứng trang tải xong, tài khoản đã đăng nhập hoặc âm nhạc đang phát.

## Bằng chứng

[Báo cáo STELLA-034](reports/tests/2026-10-24-STELLA-034.md): 259 kiểm thử ngoại tuyến đạt; thử Spotify thật trên DISPLAY2 thành công sau khi bổ sung danh tính tiến trình. Chưa thử mới toàn luồng mic → STT → LLM → Spotify trong bản này.
