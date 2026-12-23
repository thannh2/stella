# ADR-0003 — Trợ lý Windows bằng giọng nói và quan sát có quyền theo tác vụ

Ngày: 23/10/2026. Trạng thái: chấp nhận làm định hướng; chưa triển khai kiến trúc đích.

## Bối cảnh

Người dùng muốn Stella linh hoạt nhận lệnh tự nhiên, nhìn màn hình, làm nhiều bước và mở rộng kỹ năng; không tự khởi động công việc hoặc mất kiểm soát. Controller STELLA-016 mới hiểu ý và tìm/mở app; chưa có quyền tác vụ tổng quát, quan sát màn hình hay microphone tích hợp.

## Quyết định

Xây Task Manager và cổng quyền ngoài LLM trước khi mở rộng hành động. LLM lập kế hoạch theo ngữ cảnh; executor chỉ thực hiện bước nằm trong mục tiêu/phạm vi/grant còn hiệu lực. Vòng thực hiện phải quan sát và kiểm chứng kết quả.

Giọng nói là kênh giao việc/xác nhận/hủy, không tự cấp quyền. Graph mô tả kỹ năng, điều kiện và kết quả, không thay thế policy. Script sinh mới đi qua bản nháp, thử cách ly và duyệt phiên bản trước khi được dùng.

Ưu tiên quyền/nhật ký/dừng → quan sát cửa sổ → registry/graph và quan sát UI/ảnh → vòng nhiều bước → tích hợp giọng nói → tạo kỹ năng nháp. Giữ cách phát triển từng mốc; cập nhật tài liệu này không cho phép triển khai toàn bộ backlog.

## Hệ quả

Khả thi trong phạm vi tác vụ được nghiệm thu; chưa cam kết mức tổng quát như con người hoặc an toàn tuyệt đối. Cần đo tiếng Việt, thị giác, giao diện, chi phí và độ trễ thực tế. Dừng không mặc nhiên hoàn tác.

ADR-0001 về ranh giới thực thi và ADR-0002 về phân chia LLM/Python vẫn còn hiệu lực cho mã hiện tại. Giới hạn một quyết định/một thao tác ở runtime hiện tại chỉ thay khi mốc vòng tác vụ có giới hạn và kiểm thử riêng được hoàn thành. Đường Notepad cũ cần được đưa qua cổng quyền chung.

Chi tiết: [định hướng](../DEVELOPMENT_DIRECTION.md), [roadmap](../ROADMAP.md), [hiện trạng](../STATUS.md).
