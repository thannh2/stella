# STELLA-016 — Thay nhận diện mẫu câu bằng LLM có cấu trúc

Ngày: 23/10/2026, Asia/Saigon. Chưa có Git commit.

Người dùng chỉ ra Stella đang giống rule-based và yêu cầu tiếp tục theo hướng LLM hiểu ý định. Thay GroqAgentChat cũ bằng một yêu cầu JSON quyết định mỗi lượt; thêm AppDecision và AppTask, giữ executor và xác nhận ngoài model.

Bỏ explicit_open_target, explicit_find_target, CONTINUE_OPEN và các nhánh nhận diện câu ghép/tên lựa chọn. LLM quyết định hội thoại, tìm, mở, hỏi rõ, hủy, chưa hỗ trợ. Python giữ task/candidates, kiểm tra quyết định, tìm lại, hỏi xác nhận và báo trạng thái thực tế. Bộ lọc mẫu báo mở trong chat chỉ là lớp trình bày còn giữ, không phân loại ý định.

Thay các kiểm thử ràng buộc mẫu câu và vòng gọi cũ bằng kiểm thử hợp đồng/trạng thái, giữ kiểm thử AppToolSession và ConfirmationManager. 123 bài đạt; số lượng giảm không đồng nghĩa bỏ quyền kiểm tra. [Báo cáo](../reports/tests/2026-10-23-STELLA-016.md).

Thử 16 yêu cầu Groq trên quyết định với tác vụ giả; không mở app hoặc đọc danh mục Windows thật. Lần thứ hai đạt 6/7; hai câu kiểm tra sau đó có một câu Cốc Cốc đúng và một câu nhắc nghe nhạc vẫn bị hiểu nhầm. Không đổi model hay thêm luật riêng cho câu lỗi. [ADR](../decisions/0002-llm-controller.md).

Phần controller đã bàn giao; chất lượng NLU còn cần đo rộng hơn, và việc quan sát cửa sổ vẫn chưa triển khai.
