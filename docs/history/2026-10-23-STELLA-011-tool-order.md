# STELLA-011 — Sửa thứ tự tìm và mở ứng dụng

Ngày: 23/10/2026, Asia/Saigon.

Người dùng báo câu “mở spotify” bị chặn vì chưa tìm trong lượt hiện tại rồi hết giới hạn 4 yêu cầu model. Lượt sau có xác nhận y và gửi yêu cầu mở; chưa có bằng chứng cửa sổ xuất hiện.

AppToolSession cấp schema theo trạng thái: tìm → tìm và mở với enum ID → không cấp công cụ sau một lần đề nghị mở. GroqAgentChat kiểm tra công cụ theo tập đã cấp ở đầu yêu cầu, chặn việc tìm/mở trong cùng phản hồi đầu tiên. Giữ kiểm tra tham số, ID, boolean True từ xác nhận và giới hạn vòng lặp. Truy vấn mới thu hồi ID cũ; tìm thành công xóa lỗi phục hồi.

Đã kiểm thử 89 bài và hai câu với Groq thật, đều đến xác nhận đúng Spotify rồi từ chối trong callback. [Báo cáo](../reports/tests/2026-10-23-STELLA-011.md).

STELLA-001 vẫn chờ kiểm chứng app xuất hiện; STELLA-002 quan sát cửa sổ chưa triển khai. Chưa có Git commit cho thay đổi này.
