# ADR-0004 — Bộ nhớ quan hệ lưu bằng SQLite

Ngày: 24/10/2026, Asia/Saigon. Trạng thái: chấp nhận cho bản đầu.

## Bối cảnh

Người dùng muốn Stella có trí nhớ, giao tiếp bằng giọng riêng và làm việc theo yêu cầu; ưu tiên ít tải phần cứng. Đã chốt màn phụ làm đích hiển thị mặc định, tác vụ mẫu mở YouTube. Chưa chọn màn vật lý cụ thể. Phát triển tự do phục vụ cá nhân trước; hướng nghiên cứu giữ mở, không lấy baseline hoặc Q1/Q2 làm điều kiện phát triển.

## Quyết định

- API-first cho LLM; chưa yêu cầu chạy LLM/STT/TTS local. Bộ nhớ và điều phối chạy trên máy.
- SQLite là nơi lưu, graph là mô hình quan hệ; không đối lập hai lựa chọn. STELLA-025 chỉ có person–attribute–literal, provenance và phiên bản hiệu lực.
- Ghi chủ động bằng lệnh trước, sau đó thêm LLM đề xuất trích xuất. Bộ nhớ không giữ quyền/xác nhận sống qua phiên.
- Truy xuất trực tiếp cấu hình và FTS5; mở rộng embedding/graph nhiều bước theo nhu cầu và bằng chứng.
- Một lần đổi màn không đổi mặc định; dữ liệu màn hình chỉ được nối executor sau khi định danh màn và kiểm tra kết quả.

## Hệ quả

Không thêm thư viện/model GPU hoặc dịch vụ server; dễ kiểm thử mở lại, sửa, xóa. Chưa có tự trích xuất, trải nghiệm giọng nói, hành vi màn phụ hay graph ký ức phong phú. Không tuyên bố tính mới khoa học chỉ vì dùng graph/SQLite; các bài trong [RESEARCH_REFERENCES.md](../RESEARCH_REFERENCES.md) là tham khảo, không là bản thiết kế bắt buộc.
