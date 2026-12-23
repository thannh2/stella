# ADR-0002 — LLM hiểu ý định, Python điều phối tác vụ

Ngày: 23/10/2026. Trạng thái: áp dụng cho Groq app-tools, phiên bản đầu STELLA-016.

## Bối cảnh

Các bản sửa trước dùng mẫu câu, từ khóa và vòng tool calling để bù lỗi điều phối. Cách này khó mở rộng theo cách diễn đạt tự nhiên. Người dùng yêu cầu để LLM đảm nhiệm việc hiểu ngôn ngữ.

## Quyết định

Thay bộ nhận diện câu bằng AppDecision JSON được kiểm tra kiểu và cấu trúc tại Python. Giữ AppTask ngoài model để chọn theo ngữ cảnh. Một lượt dùng một yêu cầu AI, sau đó Python tự tìm/đề nghị mở hoặc hỏi lại. Không cho model tự gọi công cụ hay xác nhận.

Tái dùng AppToolSession, AppCatalog, AppLauncher và ConfirmationManager. Không thêm công cụ Windows, microphone hay provider fallback. Đường Notepad local vẫn là ngoại lệ cũ.

## Hệ quả

Không thêm mẫu Python cho từng cách nói. Giảm số lượt API, hỗ trợ tham chiếu tới ứng viên trong task. Đổi lại, mọi câu trong chế độ này đều cần một lượt LLM; có thể hiểu sai hoặc trả JSON không hợp lệ. Kiểm tra hợp đồng không bảo đảm ý định đúng; vẫn cần xác nhận tên trực tiếp và đánh giá NLU tách khỏi kiểm thử controller.

ADR-0001 về quyền thực thi vẫn được giữ. Các chi tiết runtime trước STELLA-016 trong báo cáo lịch sử không mô tả bộ điều phối mới.
