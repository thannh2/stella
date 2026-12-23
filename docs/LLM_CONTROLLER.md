# Bộ điều phối LLM và trạng thái tác vụ

Ngày: 23/10/2026. Phiên bản đầu STELLA-016, thay lớp nhận diện câu cố định.

## Phân chia trách nhiệm

LLM phân loại ý định, chọn truy vấn, hiểu cách nói tiếp và hỏi rõ. Python sở hữu danh sách app, trạng thái tác vụ, kiểm tra tham số/ID và quyền xác nhận. Một quyết định hợp lệ chưa phải bằng chứng hiểu đúng ý hoặc được người dùng duyệt.

```mermaid
flowchart TD
    U[Người dùng và ngữ cảnh] --> M[LLM: một JSON quyết định]
    M --> V[Python: kiểm tra hợp đồng]
    V --> C[Hội thoại / hỏi rõ / hủy / chưa hỗ trợ]
    V --> F[Tìm app bằng AppToolSession]
    F --> T[Nhiều kết quả: AppTask do Python giữ]
    T --> U
    F --> R[Một kết quả và ý định mở]
    R --> H[Xác nhận ngoài model]
    H --> O[Đồng ý: gửi yêu cầu mở]
```

Từ STELLA-024, qwen/qwen3.8-27b dùng Structured Outputs JSON Schema strict, đủ 5 trường và không thêm khóa. Model khác dùng JSON Object Mode. Kiểm tra AppDecision, trạng thái tác vụ và xác nhận vẫn bắt buộc; schema không chứng minh hiểu ý đúng. [Nguồn Groq](https://console.groq.com/docs/structured-outputs).

## Hợp đồng

AppDecision có intent, query, candidate_id, task_id, message. Các trường không dùng là null; được bỏ trường tùy chọn và chuẩn hóa thành null. Không chấp nhận khóa lạ, khóa trùng, sai kiểu, chuỗi trống hoặc quá dài.

| intent | Dữ liệu hợp lệ | Kết quả |
|---|---|---|
| chat | message | Hội thoại; đóng task cũ |
| find_app | query | Tìm và lưu kết quả; không mở |
| open_app | query HOẶC candidate_id + task_id | Tìm lại, kiểm tra, xác nhận rồi mở nếu duyệt |
| clarify | message | Hỏi rõ; giữ task |
| cancel | Không có trường khác | Đóng task |
| unsupported | message | Giải thích khả năng chưa hỗ trợ; đóng task |

open_app không được có message hoặc approved. LLM không truyền lệnh shell, không có schema gọi công cụ. AppToolSession tiếp tục kiểm tra và chỉ mở sau callback True.

## Trạng thái

AppTask bất biến có ID do Python tạo, goal, query và tuple ứng viên từ danh mục thật. Dữ liệu gửi model chỉ gồm ID/tên liên quan, không có Windows AppID gốc. Lựa chọn phải thuộc cả task_id và candidate_id hiện tại.

Python tra lại tên được chọn. Nếu ID đổi, mục biến mất hoặc nhiều mục trùng tên thì không tự thay thế/đoán. AppTask không chứa quyền đã duyệt. ConfirmationManager vẫn quản lý yêu cầu xác nhận riêng, hạn 30 giây và dùng một lần.

## Ngân sách và lỗi

Một yêu cầu model mỗi lượt, không tự retry. Sau quyết định, Python tự hoàn tất tìm/đề nghị mở hoặc hỏi lại; không cần vòng AI thứ hai cho kết quả tìm. Khi có nhiều app, lượt tiếp theo dùng task để LLM chọn.

Sai hợp đồng trả thông báo chưa thao tác, không sửa bằng suy đoán hay lấy câu chữ làm lệnh. 429/transport error không thực thi. Task và lịch sử được giữ khi chưa có quyết định hợp lệ. Lượt hoàn tất chỉ giữ cặp hỏi/đáp, tối đa 10 trong RAM.

Văn bản hội thoại vẫn là nội dung sinh bởi model. Bộ lọc mẫu báo đã mở cũ chỉ còn là bảo vệ trình bày, không phân loại ý định; nó chưa bao phủ mọi cách diễn đạt. Trạng thái của luồng hành động lấy trực tiếp từ công cụ.

## Cổng quyền bổ sung STELLA-023

TaskManager giữ ExecutionTask của lượt nhập, tách khỏi AppTask giữ ứng viên. Hạn 120 giây và bộ đếm một AI/tìm/mở; target chỉ được cấp sau callback xác nhận True. Hủy/hết hạn/lỗi đóng quyền. AppTask có thể giữ dữ liệu sau lỗi API hoặc khi hỏi tiếp, nhưng không giữ grant. /stop bỏ ngữ cảnh và hủy quyền không qua model. [Chi tiết](TASK_MANAGER.md).

## Đánh giá và giới hạn

Kiểm thử mô phỏng chứng minh tính đúng của bộ điều phối và ranh giới quyền; không chứng minh model hiểu ngôn ngữ. check_agent.py đo riêng quyết định trên câu chưa nằm trong prompt, không gọi tìm/mở app.

Đã thấy khả năng chọn theo mô tả/thứ tự, nhưng câu nhắc nghe nhạc dù chỉ yêu cầu mở app vẫn có thể bị hiểu nhầm. Chưa đổi model, chưa thêm luật cho từng câu lỗi. Cần tập đánh giá rộng hơn trước khi kết luận về chất lượng hoặc tự bỏ xác nhận.

[Quyết định kiến trúc](decisions/0002-llm-controller.md), [bằng chứng](reports/tests/2026-10-23-STELLA-016.md).
