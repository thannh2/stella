# STELLA-012 — Điều phối mở ứng dụng và câu tiếp nối

Ngày: 23/10/2026, Asia/Saigon. Chưa có Git commit.

Người dùng báo “mở youtube” chỉ trả kết quả tìm; “mở đi” bị model nói không có công cụ mở. Spotify vẫn gửi được yêu cầu sau xác nhận.

Chỉ cấp schema theo trạng thái chưa đủ: tool_choice=auto vẫn cho model dừng sau tìm hoặc dùng dữ liệu trong lịch sử thay cho công cụ. Bổ sung mẫu nhận diện hẹp cho câu mở/tìm rõ ràng và dùng tool_choice theo tên hàm cho bước bắt buộc. Câu tìm chỉ cấp find_apps. Các cách diễn đạt ngoài mẫu vẫn do model xử lý; đây chưa phải cơ chế quyền tác vụ tổng quát.

Giữ tên app duy nhất chưa có đề nghị mở cho lượt kế tiếp. “Mở đi” dùng tên này làm dữ liệu, tìm lại trong session mới và hỏi xác nhận. Không khôi phục quyền ID cũ. Ngữ cảnh bị xóa khi có lượt mới rồi chỉ được đặt lại từ kết quả công cụ hợp lệ; từ chối/đề nghị mở không tạo ngữ cảnh.

Thử thật phát hiện lần tìm sau khi mở đã dùng lịch sử mà không tìm lại; đã sửa ép find_apps cho câu tìm rõ ràng. Vòng thử tiếp theo đạt ba câu mở/tìm/mở tiếp, luôn từ chối mở. Sau đó thêm bộ lọc chỉ tìm và hai kiểm thử; tổng 99 bài đạt. [Báo cáo](../reports/tests/2026-10-23-STELLA-012.md).

Chưa kiểm tra cửa sổ xuất hiện; STELLA-001 và STELLA-002 tiếp tục theo trạng thái trong roadmap.
