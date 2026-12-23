# STELLA-026 — LLM đề xuất ký ức

Ngày: 24/10/2026, Asia/Saigon. Đây là phần đầu trích xuất KG có schema, không phải graph tự do.

## Chạy

```bat
cd /d D:\Project\stella
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --app-tools --extract-memory
```

--extract-memory tự bật --memory, hiện chỉ hỗ trợ Groq. --memory đơn thuần giữ hành vi ghi chủ động STELLA-025. Không thêm phụ thuộc/model local; không thay .env.

Mỗi lượt bình thường thêm tối đa một request trích xuất; nếu không có đề xuất cần xử lý thì tiếp tục request hội thoại/công cụ, tổng tối đa hai request Groq cho lượt đó. Lệnh /memory, /stop, /task, /quit và Notepad local không đi qua extractor. Không tự retry hoặc fallback. Bộ đếm TaskManager hiện chỉ đếm request điều phối, chưa tính request extractor; chưa có ngân sách token toàn phiên.

## Ví dụ

- “Hãy nhớ tôi thích nghe nhạc lofi”: đề xuất user → preference/music → lofi.
- “Từ giờ dùng màn phụ làm màn hình mặc định”: đề xuất config/display.default, chỉ là mô tả văn bản, chưa định danh màn hay thao tác cửa sổ.
- “Lần này tôi muốn nghe jazz”: không ghi dài hạn, chuyển câu gốc tới hội thoại hiện tại; không mặc nhiên phát nhạc.
- “Hãy quên sở thích âm nhạc của tôi”: xem mục cũ, xác nhận rồi xóa mọi phiên bản của đúng khóa.
- “Nếu tôi thích rock thì sao?”: không nên ghi; prompt phân biệt giả định, nhưng cần thử nhiều câu hơn.

Mọi upsert/forget đều hiện quan hệ, phạm vi, câu nguồn và giá trị cũ/mới trước khi hỏi đồng ý. Từ chối, không rõ, quá 30 giây, Ctrl+C/EOF không ghi. Sau khi ghi/quên thành công mới thông báo và xóa RAM/cancel task cũ. Một lượt đã xử lý đề xuất bộ nhớ không đồng thời mở app; câu gộp lưu và hành động chưa phải workflow nhiều bước.

## Hợp đồng và nguồn

Extractor không có tools, chỉ trả JSON với action, kind, key, value, scope, evidence. Các action: upsert, forget, temporary, none, clarify. Upsert/forget chỉ cho preference/music hoặc config/display.default, scope long_term; temporary chỉ this_turn. Không cho grant/script hay quan hệ tùy ý.

Trong request model, evidence chỉ nhận marker current_user_message hoặc null; chương trình thay marker bằng đầu vào người dùng hiện tại. Không nhờ model sao chép câu nguồn. Marker xác định nguồn, không chứng minh giá trị suy ra là đúng. Python kiểm tra trường thừa/trùng, kiểu, giới hạn, quan hệ, scope và bằng chứng; người dùng kiểm tra nghĩa qua màn hình duyệt.

Trước khi ghi, kiểm tra lại mục nhớ chưa thay đổi trong lúc chờ; nếu khác thì hủy đề xuất. Chưa bảo đảm phối hợp nhiều phiên ghi đồng thời, tiếp tục khuyến nghị một phiên. SQLite schema 2 thêm facts.evidence, tự nâng từ schema 1, giữ dữ liệu cũ; nguồn ghi mới confirmed_llm_extraction. Phiên bản không hỗ trợ bị từ chối. Dữ liệu cũ giữ evidence null thay vì bịa nguồn. Quên xóa luôn evidence của mục đó; không thu hồi dữ liệu đã gửi API.

## Giới hạn

Chưa biểu diễn điều kiện “lofi khi lập trình”, nhiều thay đổi một câu hoặc quan hệ tùy ý; prompt yêu cầu clarify thay vì làm mất điều kiện. Chưa có bộ nhớ tạm riêng cho lựa chọn màn trong executor, chưa có embedding hoặc entity resolution nhiều bước. Không nhận thông tin từ web/câu trả lời AI làm nguồn ghi. Không tự suy ra quyền thao tác từ ký ức.

Đã kiểm thử hợp đồng và thử 5 câu thực tế, chưa đủ đánh giá độ chính xác tổng quát. Cần dùng thử câu đổi ý, điều kiện và tiếng Việt đa dạng trước khi bỏ bước duyệt.

## Probe có chi phí API

```bat
.venv\Scripts\python.exe -B tools_setup\check_memory_extraction.py --suite
```

Tối đa 5 request, không ghi bộ nhớ hoặc mở ứng dụng. Không chạy liên tục khi hết quota. [Báo cáo](reports/tests/2026-10-24-STELLA-026.md).
