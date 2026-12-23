# STELLA-028 — Nhận diện đúng cửa sổ Edge

Ngày 24/10/2026, Asia/Saigon. Commit chưa có.

Người dùng báo chọn DISPLAY1/2 đều thấy cửa sổ ở màn chính, lỗi “Chưa xác định cửa sổ Edge của Stella”. Lựa chọn màn được lưu đúng; luồng dừng trước chuyển cửa sổ. Không coi smoke thành công STELLA-027 là bằng chứng mọi lần chạy đều đúng.

Thay PID launcher bằng PID browser lấy từ SystemInfo.getProcessInfo của phiên CDP riêng. Theo dõi target ID qua các lượt; gắn title token ngẫu nhiên vào tab sở hữu để tìm đúng cửa sổ thuộc PID browser; đưa tab lên trước rồi chuyển HWND và điều hướng. Tắt extension cho profile Stella, truyền vị trí/kích thước ngay khi khởi chạy. Không chọn cửa sổ dựa tên YouTube chung hoặc tiếp quản tab khác khi target cũ đóng.

Trong lần tái kiểm tra thật, extension tự mở nhiều tab welcome; lần đầu màn chính đạt nhưng lượt thứ hai bị chặn vì số tab. Sau sửa, cùng một cửa sổ đạt cả màn chính và màn phụ, PID launcher/browser bằng nhau ở lần thử đó. Chưa chứng minh launcher PID khác là nguyên nhân trong phiên người dùng; đó là sửa giả định thiếu chắc chắn, có kiểm thử riêng.

199 kiểm thử đạt, không gọi AI. Không đổi dữ liệu mặc định. [Bằng chứng](../reports/tests/2026-10-24-STELLA-028.md).
