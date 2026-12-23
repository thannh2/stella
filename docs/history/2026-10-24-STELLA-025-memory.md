# STELLA-025 — Bộ nhớ quan hệ tối thiểu

Ngày: 24/10/2026, Asia/Saigon. Commit: chưa có.

Người dùng thống nhất phát triển sản phẩm tự do, API-first, bộ nhớ có quan hệ, màn phụ mặc định và tác vụ mở YouTube. Đợt này hoàn tất thiết kế và bộ nhớ chủ động, chưa thêm thao tác YouTube/màn hình/giọng nói.

Thêm memory_store.py, memory_cli.py, tích hợp tùy chọn --memory vào ba adapter terminal, kiểm thử và tài liệu. Không sửa .env, không nhập dữ liệu cá nhân thật, không tự di trú JSON/Chroma hoặc cài phụ thuộc mới. Nguồn ghi là explicit_user_command; không có tự trích xuất LLM. Xem [thiết kế](../MEMORY.md), [quyết định](../decisions/0004-personal-memory.md), [kiểm thử](../reports/tests/2026-10-24-STELLA-025.md).

Giới hạn: graph một người dùng/thuộc tính; FTS từ khóa, chưa embedding; chỉ xóa RAM của phiên đang nhận lệnh; chưa thực nghiệm chất lượng model thật hoặc đo CPU/RAM toàn luồng.
