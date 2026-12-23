# STELLA-023 — Cổng quyền và tác vụ terminal

Ngày: 23/10/2026, Asia/Saigon. Chưa tạo Git commit trong bước này.

Thực hiện phần đầu STELLA-003 theo hướng đi đã cập nhật: TaskManager/ExecutionTask độc lập với LLM, chính sách cố định apps/local_notepad, thời hạn và bộ đếm, xác nhận gắn đúng ID, thu hồi quyền sau đóng tác vụ.

Nối GroqAgentChat, AppToolSession, launcher callback kiểm tra ngay trước Popen, Notepad local và terminal /task /stop. Không thêm luật hiểu câu cho LLM. /stop không gọi API; chưa phải nút dừng toàn cục chạy nền hoặc cơ chế hoàn tác.

[145 kiểm thử đạt](../reports/tests/2026-10-23-STELLA-023.md), thêm 22 bài và cập nhật fixture tích hợp cũ để có task hợp lệ. Không gọi API model hoặc mở app thật. Kiểm thử launch, HTTP và danh mục đều mô phỏng; clock được tiêm.

STELLA-003 tiếp tục Đang làm: chưa có quyền nhiều bước/file/domain, ngân sách token hoặc hotkey dừng toàn cục. STELLA-004 nhật ký bền chưa triển khai. Quan sát cửa sổ, giọng nói và graph vẫn chưa bắt đầu.

[Hướng dẫn](../TASK_MANAGER.md), [roadmap](../ROADMAP.md).
