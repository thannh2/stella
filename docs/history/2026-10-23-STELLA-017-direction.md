# STELLA-017 — Cập nhật hướng phát triển

Ngày: 23/10/2026, Asia/Saigon. Chưa tạo Git commit trong bước này.

Người dùng yêu cầu cập nhật hướng đi và đánh giá tính khả thi: nhận lệnh bằng giọng nói, nhìn màn hình, làm theo mục tiêu, graph kỹ năng và tạo script khi thiếu khả năng, có kiểm soát.

Thêm DEVELOPMENT_DIRECTION và ADR-0003; cập nhật ROADMAP, ARCHITECTURE, PROJECT_MANAGEMENT, STATUS, README và CHANGELOG. Giữ rõ hiện trạng STELLA-016 và kiến trúc đích chưa triển khai. Ưu tiên mới là Task Manager/quyền/nhật ký/dừng trước mở rộng thao tác màn hình.

Đối chiếu tài liệu chính thức UI Automation, tài liệu nhận dạng giọng nói Windows và nghiên cứu UFO. Không chọn API STT Windows làm công nghệ triển khai; tài liệu đó có điều kiện đóng gói ứng dụng, chưa được thử với Python terminal và tiếng Việt. Cơ sở khả thi chính được liên kết trong tài liệu hướng đi, không coi là đo chất lượng Stella.

Chỉ thay tài liệu. Không sửa confirmation để thêm “oke”; yêu cầu đó trước đây đã được chuyển hướng sang thiết kế xác nhận tự nhiên. Không sửa mã, gọi API model, mở app, thu âm hoặc chụp màn hình. Không chạy lại bộ kiểm thử Python vì không đổi mã; kiểm tra liên kết tài liệu, tính nhất quán ID/trạng thái/phụ thuộc trước bàn giao. Báo cáo 123 kiểm thử STELLA-016 giữ nguyên, không phải phép đo mới.

[Báo cáo kiểm tra tài liệu](../reports/tests/2026-10-23-STELLA-017-docs.md).

Các tính năng mới đều ghi Chưa bắt đầu; không đánh dấu đã có nhìn màn hình/giọng nói/graph/script tự sinh.
