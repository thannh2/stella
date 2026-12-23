# STELLA-029 — Đổi sang app YouTube đã cài

24/10/2026, Asia/Saigon; commit chưa có. Người dùng yêu cầu dùng app YouTube thay cửa sổ Edge riêng do lỗi ở đường cũ.

Thêm installed_youtube.py, xác nhận app/màn rồi AppsFolder launch; quan sát exact AUMID và chọn cửa sổ theo snapshot/foreground. Chuyển startup --youtube-tools sang InstalledYouTubeTool; giữ code Edge cũ nhưng không fallback. Không sửa .env, dữ liệu mặc định hoặc cài thư viện mới. [Hướng dẫn](../INSTALLED_YOUTUBE.md), [208 tests và thử thật](../reports/tests/2026-10-24-STELLA-029.md).
