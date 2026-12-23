# STELLA-026 — Trích xuất quan hệ từ lời người dùng

Ngày: 24/10/2026, Asia/Saigon. Commit: chưa có.

Triển khai GroqMemoryExtractor, MemoryProposal và bước người dùng duyệt; nối terminal qua --extract-memory. Nâng SQLite lên schema 2 để lưu câu nguồn. Không thay phần quyền app-tools, không phát nhạc/chuyển màn hình, không thêm dịch vụ local.

179 kiểm thử ngoại tuyến đạt. API thật qwen/qwen3.8-27b: vòng đầu 2/5, ghi/quên bị từ chối vì model bịa evidence; 2 request chẩn đoán; chuyển sang marker nguồn được Python gắn trực tiếp; vòng sau 5/5. Tổng 12 request API thành công vận chuyển (kể cả đề xuất không hợp lệ). Một lần thử trong sandbox lỗi kết nối trước đó; không tự retry trong mã. Không ghi sở thích mẫu vào database thật.

[Hướng dẫn và giới hạn](../MEMORY_EXTRACTION.md), [bằng chứng](../reports/tests/2026-10-24-STELLA-026.md). Đã hoàn thành phần đầu STELLA-026, chưa phải trích xuất KG mọi loại quan hệ hoặc trí nhớ tạm nhiều bước.
