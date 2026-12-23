# STELLA-014 — Chọn đúng ứng dụng sau kết quả mơ hồ

Ngày: 23/10/2026, Asia/Saigon. Chưa có Git commit.

Người dùng báo tìm được Cốc Cốc và Cốc Cốc Search, nhưng các câu chọn tên không đi tới xác nhận. Sau đó model trả “Đã gửi yêu cầu mở Cốc Cốc” mà không có bước xác nhận hay cửa sổ. Code chỉ giữ ngữ cảnh kết quả duy nhất; văn bản model được trả nguyên khi chưa dùng công cụ. Đây không phải bằng chứng đã khởi chạy.

Thêm danh sách tên chờ chọn cho đúng lượt kế tiếp. Tên nhận diện bằng normalize, hỗ trợ đuôi “đi”, rồi tạo session mới với selected_name do Python xác định từ tên người dùng chọn. Sau tìm lại, lọc kết quả đúng tên trước khi cấp ID; mục biến mất không được thay bằng Cốc Cốc Search, trùng tên vẫn mơ hồ. Vẫn hỏi xác nhận và tra lại ID khi mở.

Với lệnh mở/lựa chọn được nhận diện, lời model không gọi công cụ được thay bằng trạng thái session. Thêm bộ lọc các mẫu báo mở thường gặp trong chat tự do; bộ lọc chưa chứng minh bao phủ mọi câu báo thao tác trong ngôn ngữ tự nhiên.

[113 kiểm thử đạt](../reports/tests/2026-10-23-STELLA-014.md). Danh mục Windows thật có 178 mục và đúng hai mục Cốc Cốc. Không gọi API hoặc mở ứng dụng thật. STELLA-001/002 vẫn chưa có xác nhận cửa sổ thực tế.
