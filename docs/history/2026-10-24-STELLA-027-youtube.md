# STELLA-027 — Mở YouTube trên màn phụ

Ngày 24/10/2026, Asia/Saigon. Commit chưa có.

Thêm Win32 monitor identity/DPI/window placement, Edge CDP cố định YouTube, task youtube và selector màn; nối Groq open_youtube và terminal --youtube-tools. Không cài Playwright hoặc sửa .env; websockets đã có nay khai báo trực tiếp. Chưa phát nhạc/voice.

196 kiểm thử ngoại tuyến đạt. GUI smoke được cho phép mở thật, xác minh DOM YouTube và cửa sổ trên DISPLAY2 (màn phụ dọc bên trái). Dùng SQLite tạm, không lưu mặc định vào dữ liệu thật. 3 request Groq chỉ lập quyết định đạt 3/3, không mở thêm cửa sổ. GUI và router thử riêng, chưa nghiệm thu cùng một câu tự nhiên toàn luồng. [Báo cáo](../reports/tests/2026-10-24-STELLA-027.md), [hướng dẫn](../YOUTUBE_DISPLAY.md).
