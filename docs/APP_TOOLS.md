# Stella — Tìm và mở app với bộ điều phối LLM

Cập nhật: 23/10/2026, STELLA-016.

## Chạy

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --app-tools
```

Lệnh chạy tại D:\Project\stella>, không nhập vào dòng Bạn:. Thoát bằng /quit. Không đổi .env hoặc model trong bước này.

## Cách hoạt động hiện tại

LLM hiểu ý định và trả JSON; Python kiểm tra rồi thực hiện. Không còn mẫu câu Python cho “mở…”, “…đi”, tên app hay thứ tự lựa chọn. Hệ thống có sáu loại quyết định: chat, find_app, open_app, clarify, cancel, unsupported.

Bạn có thể yêu cầu mở ứng dụng hoặc tìm xem máy có ứng dụng đó không. Nếu nhiều kết quả, Python lưu danh sách tác vụ trong RAM. Khi bạn chọn bằng tên, mô tả hoặc thứ tự, LLM dùng task_id/candidate_id từ danh sách hiện tại; Python kiểm tra rồi tìm lại. Sau mở/hủy, tác vụ đóng; ID cũ không có quyền mở.

Ví dụ luồng cần thử: yêu cầu mở Cốc Cốc → nhận Cốc Cốc/Cốc Cốc Search → chọn “bản không có chữ Search” → kiểm tra tên ở câu hỏi xác nhận → nhập “đồng ý” hoặc “hủy”. Thử thật với tác vụ giả đã cho thấy model chọn đúng theo mô tả và thứ tự; chưa nghiệm thu toàn luồng mở Cốc Cốc thật trong phiên bản này.

Một kết quả tìm duy nhất không tự cấp quyền: mở vẫn cần callback xác nhận boolean True. [Cơ chế xác nhận](CONFIRMATION.md) nhận chữ tự nhiên, hạn 30 giây, dùng một lần. Chưa nối microphone. Lệnh Notepad cố định vẫn chạy local trước AI như trước.

## Giới hạn thực thi

- Một lượt tối đa một yêu cầu AI, một truy vấn danh mục và một lần đề nghị mở; không tự retry hoặc chuyển dịch vụ.
- JSON chỉ nhận trường đã biết. Trường tùy chọn bị bỏ được coi là null; thiếu tham số hành động, trường approved/command hoặc nhiều hành động bị chặn.
- Model không được gọi công cụ thực thi trực tiếp. Python chỉ dùng AppToolSession tìm/mở app, không nhận mã shell hoặc đường dẫn thực thi từ model.
- Chỉ lựa chọn thuộc tác vụ hiện tại được dùng. Python tìm lại đúng tên, kiểm tra ID còn nguyên; không thay mục biến mất bằng app tên gần giống. Trùng tên vẫn hỏi lại.
- Câu hỏi thông thường không đọc danh mục. Quyết định chỉ tìm không được hỏi mở hoặc khởi chạy.
- Kết quả mở/hủy/lỗi do Python tạo từ công cụ; không gọi AI thêm để diễn đạt. launch_requested chưa phải đã quan sát cửa sổ.
- Sai JSON/429 không thực thi, không ghi lượt lỗi vào lịch sử và giữ trạng thái để thử lại; 429 không tự thử lại. Sai JSON có thông báo riêng.
- LLM có thể hiểu sai ý định hoặc chọn nhầm tên; cần kiểm tra tên app trước khi duyệt. Kiểm tra cấu trúc không chứng minh model hiểu đúng ý người dùng.

## Ngữ cảnh và hạn mức

Giữ tối đa 10 cặp hỏi/đáp trong RAM và một AppTask chứa mục tiêu, truy vấn, danh sách tên/ID tối đa 5 kết quả. Chỉ gửi danh sách liên quan, không gửi toàn bộ Start Menu. Lịch sử và task giúp hiểu “nó”, “cái đầu tiên”… nhưng không trao quyền xác nhận.

Clarify giữ tác vụ để hỏi tiếp. Chat, cancel hoặc unsupported đóng tác vụ cũ. Truy vấn mới thay tác vụ cũ. Lựa chọn sai task/ID không chạy. Không khôi phục khi thoát phiên; chưa có nhật ký tác vụ lưu bền hay ngân sách token toàn phiên.

## Cổng quyền terminal (STELLA-023)

Mỗi lượt có ExecutionTask riêng ngoài LLM, hạn 120 giây, một lần AI/tìm/mở. Mở cần đúng ID được xác nhận, kiểm tra lại quyền ngay trước Popen. Quyền đóng sau xử lý; ngữ cảnh AppTask để chọn tiếp không có grant. /task xem trạng thái, /stop hủy và xóa ngữ cảnh không cần model. [Hướng dẫn và giới hạn](TASK_MANAGER.md).

145 kiểm thử ngoại tuyến đạt cho bản tích hợp, chưa gọi API hoặc mở app thật với cổng mới. Notepad local cũng qua policy riêng một đích cố định.

## Sửa lỗi dùng thực tế STELLA-024

Xác nhận nhận OKE/ok/okay/ô kê. Với qwen/qwen3.8-27b, quyết định dùng JSON Schema strict của Groq, sau đó vẫn qua AppDecision và cổng quyền Python. Model khác giữ JSON Object Mode. Không retry hoặc thực thi nội dung failed_generation nếu API sinh JSON lỗi.

Đã thử chuỗi lofi → Edge → Zalo với API/danh mục thật, launcher giả; vòng cuối tìm đúng Edge/Zalo và nhận OKE. Chưa mở app thật, chưa có công cụ phát nhạc. [Báo cáo](reports/tests/2026-10-23-STELLA-024.md).

## Mức đã kiểm chứng

[STELLA-016](reports/tests/2026-10-23-STELLA-016.md): 123 kiểm thử ngoại tuyến đạt. Lần đánh giá Groq thứ hai đạt 6/7 câu; sau đó kiểm tra riêng thêm hai câu: một câu mở Cốc Cốc đúng, một câu nhắc mục đích nghe nhạc vẫn bị từ chối nhầm. Tổng 16 yêu cầu API, không mở app thật.

Những câu đánh giá không được chép vào prompt. Kết quả còn hẹp, không bảo đảm mọi cách nói hoặc lỗi chính tả được hiểu đúng. [Kiến trúc điều phối](LLM_CONTROLLER.md).

Kiểm tra ngoại tuyến không tiêu hao API:

```bat
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Đánh giá NLU thật (tối đa 7 yêu cầu API, không thực thi công cụ):

```bat
.venv\Scripts\python.exe -B tools_setup\check_agent.py
```
