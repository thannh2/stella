# Task Manager và cổng quyền terminal — STELLA-023

STELLA-030: terminal bật restrict_displays, task chép main_allowed từ ngoại lệ /main của đúng lượt. consume chặn open_app/open_notepad nếu không có quyền main vì chúng chưa có adapter màn phụ; YouTube có chọn màn và xác nhận riêng. Không khôi phục quyền từ SQLite. [Chính sách](DISPLAY_POLICY.md).

STELLA-027 thêm kind youtube, chỉ action open_youtube một lần, cần duyệt URL/màn. Task điều phối Groq đóng trước khi tạo task youtube. Backend kiểm tra hạn/màn trước khởi chạy, chuyển cửa sổ, điều hướng và mỗi lượt quan sát. Không mở rộng quyền apps thành browser tùy ý. [Chi tiết](YOUTUBE_DISPLAY.md).

Ngày: 23/10/2026. Đây là phần đầu của STELLA-003, chưa phải hệ quyền tổng quát hay sandbox hệ điều hành.

## Dùng trong terminal

Chạy chat_terminal.py như trước, không cần đổi .env hoặc cài thư viện.

- /task: xem tác vụ gần nhất, trạng thái và số lượt AI/tìm/mở.
- /stop: hủy quyền hiện tại và xóa ngữ cảnh chọn app, không gọi AI.
- /quit, EOF hoặc Ctrl+C: đóng quyền đang hoạt động và kết thúc phiên.

Lệnh /stop được đọc tại dấu nhắc Bạn:, chưa phải hotkey chạy nền có thể ngắt ngay một HTTP request. Ctrl+C là kênh ngắt hiện tại. TaskManager.stop() có thể được adapter gọi độc lập; quyền được kiểm tra lại sau model, sau xác nhận và sau tra danh mục ngay trước Popen. Bước đã được nhận vào thực thi có thể đã diễn ra; dừng không hoàn tác hoặc đóng app đã mở.

## Hai loại trạng thái khác nhau

AppTask giữ ngữ cảnh tên/ứng viên để model hiểu lựa chọn ở lượt sau. Nó không có quyền mở.

ExecutionTask do TaskManager tạo từ lượt người dùng qua adapter terminal. Nó giữ request/source/kind, nhóm thao tác, hạn monotonic, mục tiêu được duyệt và các bộ đếm. LLM không nhận ExecutionTask/grant trong schema và không được gọi begin/approve.

Mỗi lượt controller có một ExecutionTask mới. Nếu cần người dùng chọn tiếp, trạng thái waiting_input đóng toàn bộ quyền của lượt cũ; AppTask chỉ giữ dữ liệu. Lượt tiếp tạo quyền mới và tìm lại.

## Chính sách hiện có

| Chính sách | Quyền | Giới hạn |
|---|---|---|
| apps | Một lần gọi model, một truy vấn find_apps, đề nghị mở app đã tìm | Hạn 120 giây; mở một lần, đúng ID đã xác nhận trực tiếp; callback phải là boolean True |
| local_notepad | Chỉ mở notepad.exe từ câu lệnh local rõ ràng | Hạn 120 giây, một lần; đích cố định do mã cấu hình, không nhận đường dẫn từ model |

Notepad vẫn không gọi API hoặc hỏi xác nhận riêng như trước, nhưng nay đi qua policy local_notepad và đóng task sau thao tác. Nó cũng xóa ngữ cảnh chọn app cũ khi chạy qua terminal.

Bộ đếm tìm là truy vấn tìm logic; launcher vẫn tra lại ID trong Windows như trước. Ngân sách này chưa giới hạn token/chi phí, chưa phải ngân sách toàn phiên.

## Ràng buộc thực thi

Không có manager/task_id hợp lệ thì AppToolSession từ chối trước khi đọc danh mục. Trước mở: kiểm tra ID từ kết quả hiện tại → chuyển awaiting_confirmation → hỏi người dùng → duyệt đúng target → tiêu thụ quyền một lần → tra lại danh mục → kiểm tra task còn hiệu lực ngay trước Popen.

Hủy, hết hạn, thay yêu cầu, sai mục tiêu, vượt số lượt hoặc task đã đóng đều chặn thao tác tiếp. Snapshot task bất biến; khóa đồng bộ bảo vệ cập nhật bộ đếm/trạng thái.

Trạng thái: planning, running, awaiting_confirmation; trạng thái đóng: completed, waiting_input, cancelled, failed, expired. completed chỉ nói lượt xử lý đã kết thúc; chưa phải bằng chứng cửa sổ xuất hiện.

Lỗi HTTP/JSON đóng ExecutionTask, không cấp quyền mở. Ngữ cảnh AppTask có thể giữ để người dùng thử lại sau lỗi API, nhưng không giữ grant. Dữ liệu chỉ ở RAM, không có nhật ký bền ở bước này.

## Phạm vi bảo vệ

Đã nối Groq app-tools và Notepad trong chat_terminal.py. Đây là ranh giới trong chương trình tin cậy; chưa ngăn mã Python tùy ý tự gọi hệ điều hành. main.py/SystemTools cũ và công cụ chẩn đoán chạy trực tiếp vẫn cần rà soát riêng trước khi cho agent dùng. Launcher có callback before_launch cho đường được quản lý; API launcher trực tiếp không tự trở thành sandbox.

Quyền gắn ID do người dùng xác nhận, nhưng không chứng minh LLM hiểu đúng toàn bộ mục tiêu. Chưa có grant file/domain, nhiều bước, nút dừng toàn cục, nhật ký tác vụ bền hoặc quan sát màn hình. Những phần còn lại nằm ở STELLA-003/004 và các mốc sau.

[Kiểm thử](reports/tests/2026-10-23-STELLA-023.md), [lịch sử](history/2026-10-23-STELLA-023-task-gate.md).
