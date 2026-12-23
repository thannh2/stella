# ADR-0001 — Model đề xuất, chương trình kiểm soát mở ứng dụng

Trạng thái: Đang áp dụng. Ghi nhận: 23/10/2026. Loại: tổng hợp quyết định đã có trong mã, không xác định ngày quyết định ban đầu.

## Bối cảnh

Stella cần hiểu cách nói tự nhiên nhưng không được tự cấp quyền hoặc thực hiện thao tác ngoài phạm vi. Prompt đơn lẻ không kiểm soát được quyền của chương trình Windows.

## Quyết định

- Tách find_apps và open_app.
- Model nhận tên và ID từ danh mục; không truyền lệnh shell hoặc đường dẫn để thực thi.
- Chỉ ID tìm được trong lượt hiện tại, có kết quả duy nhất mới đủ điều kiện đề nghị mở.
- Terminal nhận sự đồng ý trực tiếp; callback phải trả đúng boolean True.
- Tối đa một lần đề nghị mở và 4 lượt gọi model trong một yêu cầu.
- Trả trạng thái thực tế từ công cụ; launch_requested chưa phải đã thấy cửa sổ.
- Lệnh Notepad cố định tiếp tục đi đường local đã có.
- Chưa cấp tool chạy shell tùy ý hoặc tự cài phần mềm.

## Hệ quả và giới hạn

Có thể dùng nhiều cách nói nhưng lần mở qua agent cần xem tên app và xác nhận. Cần bước tiếp theo cho quan sát cửa sổ, phân loại mục hệ thống và quyền theo tác vụ. Đây chưa phải sandbox hệ điều hành hoàn chỉnh.

Phương án chưa chọn: cho model tự sinh mọi lệnh PowerShell; tự coi tên app xuất hiện trong hội thoại là quyền mở.

## Bằng chứng

Mã: [app_tools.py](../../core_brain/app_tools.py), [groq_agent_chat.py](../../core_brain/groq_agent_chat.py), [app_launcher.py](../../core_brain/app_launcher.py).

Hướng dẫn: [APP_TOOLS.md](../APP_TOOLS.md). Kiểm thử: [baseline](../reports/tests/2026-10-23-baseline.md).

## Khi thay đổi quyết định

Tạo ADR mới có số tiếp theo, ghi quyết định cũ bị thay thế bởi ADR nào. Không xóa lịch sử quyết định cũ.
