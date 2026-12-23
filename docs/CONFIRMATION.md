# Xác nhận bằng chữ và điểm nối giọng nói

Ngày: 23/10/2026. Hiện terminal chỉ nhận chữ; chưa nối microphone/STT/TTS.

## Thử trong terminal

Chạy chat_terminal.py --provider groq --app-tools như trước. Khi Stella hỏi mở đúng app, có thể nhập:

- Đồng ý: y, yes, có, đồng ý, mở đi, mở ứng dụng đi, ok, oke, okay, ô kê. Nhận hoa/thường và dấu chấm/chấm than cuối câu; “oke nhưng đừng mở” không được duyệt.
- Hủy: n, no, không, hủy, hủy bỏ, thôi, không đồng ý hoặc Enter.
- Câu khác như “có lẽ”, “đồng ý nhưng đừng mở” hoặc t: không hiểu rõ, hủy lần này và hướng dẫn nhập lại yêu cầu.

Câu trả lời được so khớp toàn câu, không phân biệt dấu/hoa/thường, nhận dấu chấm/chấm than cuối câu. Không tìm từ “đồng ý” trong một câu dài để duyệt.

Mặc định 30 giây từ khi tạo yêu cầu. Terminal input() vẫn chờ người dùng nhập; khi trả lời quá hạn, chương trình từ chối. Chưa có tự đóng prompt theo bộ đếm thời gian.

Ở dòng Bạn:, LLM diễn giải câu trả lời theo AppTask. Dù model đề xuất mở tiếp, vẫn phải tìm lại và tạo yêu cầu xác nhận riêng; lời model không gọi được submit(). “Đồng ý” ngoài prompt không trực tiếp duyệt bất cứ yêu cầu xác nhận nào. Phần nhận diện ý định bằng bộ từ khóa cũ đã được thay ở STELLA-016.

## Mô-đun dùng chung

[confirmation.py](../core_brain/confirmation.py) không đọc input(), gọi API, thu âm hoặc mở app.

1. Adapter đáng tin cậy gọi begin(action, target_id, target_name).
2. Yêu cầu bất biến chứa mã riêng và hạn monotonic; yêu cầu mới thay thế yêu cầu cũ.
3. Adapter giữ mã đó khi nhận chữ hoặc bản chép STT, rồi gọi submit(request_id, text).
4. Chỉ approved mới cho callback trả boolean True. Mỗi phản hồi đúng mã đều tiêu thụ yêu cầu, kể cả từ chối, không rõ hoặc quá hạn.
5. Mã cũ không duyệt hay hủy yêu cầu mới. cancel(request_id) đóng đúng yêu cầu khi ngắt nhập. Khóa đồng bộ ngăn hai phản hồi trùng cùng được duyệt.

Kết quả có trạng thái approved, declined, unclear, expired, no_pending, mismatch. Cơ chế app-tools hiện trả cancelled khi callback không duyệt; terminal in lý do hết hạn/không rõ trước đó. Request ID không xuất hiện trong schema công cụ; model không có công cụ tự xác nhận.

## Nối giọng nói sau này

Adapter giọng nói sẽ đọc lại action/tên mục tiêu, giữ request_id tương ứng và gửi bản chép STT vào cùng submit(). Phải xử lý hết thời gian nghe, độ tin cậy thấp, ngắt lời và âm thanh Stella tự phát; phần này chưa triển khai. Mô-đun hiện không xác thực người nói hoặc chất lượng nhận dạng giọng nói.

Lệnh Notepad cố định vẫn không hỏi xác nhận riêng nhưng đã qua policy local_notepad của [Task Manager](TASK_MANAGER.md). Mở qua Groq có cả yêu cầu xác nhận 30 giây và task 120 giây; task hết hạn/hủy thì lời đồng ý không còn mở được app.
