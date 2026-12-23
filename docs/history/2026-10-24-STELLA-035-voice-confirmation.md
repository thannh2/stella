# STELLA-035 — từ nghiệm thu mở app sang xác nhận bằng lời

Người dùng thông báo bước 1 đã nghiệm thu và yêu cầu tiếp tục. Phạm vi tiếp theo là xác nhận bằng giọng nói cho hai adapter YouTube/Spotify đã có, không mở rộng quyền ứng dụng.

Thêm VoiceConfirmation: đọc thao tác và mã ngẫu nhiên, thu chủ động khi nhập `/voice`, VAD/STT hiện có rồi so khớp mã và submit đúng request ID. Không gọi LLM để quyết định đồng ý. Kiểm tra thời hạn trước thu/upload và sau nhận kết quả; lỗi/hủy/không rõ không chạy. Cho phép bàn phím như trước; --voice-confirm bật riêng, cần --secondary-apps --voice --speak.

[272 kiểm thử](../reports/tests/2026-10-24-STELLA-035.md) đạt. Không thu âm/API thật hoặc thêm dependencies. Cần nghiệm thu xác nhận thật, thời gian 30 giây và ảnh hưởng tiếng nền; chưa xác thực người nói/rảnh tay hoàn toàn. Chưa commit Git.
