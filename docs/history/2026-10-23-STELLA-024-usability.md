# STELLA-024 — Sửa lỗi sử dụng thực tế

Ngày: 23/10/2026, Asia/Saigon. Chưa tạo commit.

Người dùng báo OKE bị hủy và mở Zalo gặp HTTP 400 Failed to generate JSON; phản ánh chưa thấy tiến triển. Lần này tập trung hai lỗi, không triển khai tính năng khác.

Thêm câu xác nhận ok/oke/okay/ô kê vào mô-đun xác nhận riêng, giữ so khớp toàn câu, hạn và một lần. Đổi Qwen hiện tại từ JSON Object Mode sang JSON Schema strict theo tài liệu Groq; vẫn kiểm tra AppDecision và TaskManager. Lỗi sinh JSON còn xảy ra thì báo chưa thao tác, không retry hay lấy failed_generation để thực thi.

Thử thật phát hiện thêm model nhầm mở Edge thành tìm và dùng ngữ cảnh Edge khi người dùng đổi sang Zalo. Làm rõ hợp đồng intent và ngữ cảnh trong SYSTEM, không thêm luật tên app. Vòng cuối đúng hai app nhưng chưa bảo đảm mọi cách nói.

[147 kiểm thử đạt và 9 yêu cầu API](../reports/tests/2026-10-23-STELLA-024.md). Launcher được mô phỏng, không mở app thật. Lofi vẫn chưa có công cụ; không coi trả lời từ chối là hoàn thành yêu cầu nghe nhạc.
