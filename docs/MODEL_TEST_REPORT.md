# Danh mục báo cáo thử model

Báo cáo được giữ theo từng đợt trong reports/models/, không ghi đè lần thử trước.

| Đợt | Báo cáo | Ghi chú |
|---|---|---|
| Đợt đo ban đầu, started_utc ngày 22/10/2026 | [Báo cáo gốc](reports/models/2026-10-22-initial-model-probe.md) | Giữ nguyên nội dung; 4 model, 3 câu/model; không kết luận độ ổn định dài hạn |

Các đợt mới do tools_setup/probe_models.py tạo tên riêng theo thời gian Asia/Saigon và mã lượt chạy. Mở thư mục reports/models/ để xem thêm; khi chọn dùng kết quả của một đợt, thêm liên kết vào bảng và [STATUS.md](STATUS.md).

JSON của các đợt mới nằm trong data/runtime/model_probes/, không đưa vào Git theo .gitignore hiện tại. Tệp JSON cũ data/runtime/model_probe.json được giữ nguyên nếu còn tồn tại.

Có thể chỉ định --report và --json bằng đường dẫn mới. Script từ chối tệp đầu ra có sẵn khi bắt đầu, để tránh mất bằng chứng; mỗi lần cập nhật trong cùng một lượt chạy vẫn ghi tiến độ vào chính các tệp đã chọn cho lượt đó.

Các báo cáo do model sinh có thể chứa dữ liệu từ prompt. Kiểm tra trước khi chia sẻ hoặc commit. Không đặt key vào nội dung câu hỏi thử.
