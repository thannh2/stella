# STELLA-013 — Xác nhận ngoài prompt và hạn mức API

Ngày: 23/10/2026, Asia/Saigon. Chưa có Git commit.

Log người dùng cho thấy YouTube đã đến xác nhận và gửi yêu cầu sau khi đồng ý. Tuy nhiên, nhập y ở dòng Bạn: sau lần từ chối lại dẫn tới đề nghị mở; câu “mở youtube và mở nhạc” tìm Windows Media Player; sau đó 429 do input tokens/minute (7.000). Chưa quan sát cửa sổ thực tế.

Sửa trong GroqAgentChat: xử lý cục bộ xác nhận rời và mẫu lệnh mở ghép thêm hành động, xóa ngữ cảnh tiếp nối, không gọi AI ở hai nhánh này. Sau một lần đề nghị mở, trả kết quả công cụ ngay thay vì gọi AI diễn đạt. Lịch sử gửi API chỉ lấy câu người dùng và câu trả lời cuối của mỗi lượt cũ; dấu vết đầy đủ vẫn nằm trong RAM, kết quả tìm hiện tại vẫn phục vụ bước tiếp.

Không thêm công cụ phát nhạc/mở URL, không tự retry 429, không chuyển nhà cung cấp. Đây chưa phải bộ phân tích câu ghép hay bộ giới hạn token đầy đủ.

[104 kiểm thử ngoại tuyến đạt](../reports/tests/2026-10-23-STELLA-013.md). Không gọi thêm API hay mở app trong bước này để tránh tiêu hao hạn mức. Các báo cáo API trước giữ nguyên, không coi là thử bản sửa mới.
