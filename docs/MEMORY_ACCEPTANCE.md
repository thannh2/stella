# Kiểm tra trí nhớ qua khởi động lại

STELLA-036, 24/10/2026. Không thêm model local, embedding hoặc dịch vụ graph. Mục tiêu: bộ nhớ lưu bền, nhìn được dữ liệu truy xuất, thay đổi/quên không lấy lại phiên bản cũ.

## Tự kiểm tra không cần API

```bat
.venv\Scripts\python.exe -B tools_setup\check_memory.py
```

Script chạy sáu tiến trình độc lập: ghi lofi → khởi động tiến trình mới đọc lại → sửa jazz → tiến trình mới chỉ lấy jazz → quên → tiến trình mới không tìm thấy music/jazz/lofi. Cơ sở dữ liệu tạm tự dọn; không đọc/sửa bộ nhớ thật, không dùng API hoặc mở app. Đây là kiểm tra cơ sở dữ liệu/truy xuất, chưa chứng minh LLM nhớ và trả lời đúng.

## Thử trong Stella

`--secondary-apps` đã bật bộ nhớ. Khi dùng chat thường, thêm `--memory`.

```text
/memory set preference music lofi
/memory recall Tôi thích nghe nhạc gì?
/quit
```

Khởi động lại Stella với cùng tùy chọn rồi nhập:

```text
/memory get preference music
Tôi thích nghe nhạc gì?
/memory set preference music jazz
/memory recall Tôi thích nghe nhạc gì?
/memory forget preference music
/memory recall Tôi thích nghe nhạc gì?
```

`/memory recall` dùng đúng hàm chọn ngữ cảnh cho request hội thoại, không gọi AI và không ghi bộ nhớ. Nó hiện JSON nguồn/thời gian/giá trị hoặc báo không tìm thấy; đây không phải câu trả lời do model tạo. Sau quên music, nếu có cấu hình màn mặc định thì mục cấu hình đó vẫn có thể hiện vì được nạp mặc định.

Trong câu hỏi thật, dữ liệu được chọn sẽ gửi provider đang dùng. Ghi/sửa/quên qua command vẫn xóa lịch sử RAM của phiên để tránh câu trả lời cũ. Nhập câu tự nhiên để đề xuất ghi nhớ cần bật thêm `--extract-memory`, vẫn duyệt bằng bàn phím; xác nhận voice mới chỉ hỗ trợ mở YouTube/Spotify.

## Giới hạn truy xuất

Ngữ cảnh bộ nhớ tối đa **6.000 ký tự JSON**, giữ nguyên từng mục và nguồn, không cắt ngang giá trị/bằng chứng. Ưu tiên cấu hình màn mặc định rồi kết quả FTS/BM25 như trước; mục không vừa ngân sách bị bỏ qua trong request đó, vẫn còn trong bộ nhớ và xem được qua get/list. Giới hạn này không phải giới hạn token chính xác hay ngân sách toàn request.

Chưa có embedding hoặc hiểu mọi cách diễn đạt. Không khớp từ khóa thì có thể không nhớ lại được, dù dữ liệu còn trên đĩa. Câu trả lời model vẫn cần nghiệm thu riêng. Bộ nhớ không chứa hoặc cấp quyền thao tác; khởi động lại không phục hồi xác nhận cũ.

[Báo cáo kiểm thử](reports/tests/2026-10-24-STELLA-036.md).
