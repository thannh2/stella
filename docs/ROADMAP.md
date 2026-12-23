# Kế hoạch phát triển Stella

Cập nhật: 23/10/2026. Hướng đi: [trợ lý Windows bằng giọng nói và quan sát có quyền theo tác vụ](DEVELOPMENT_DIRECTION.md). Trạng thái mã hiện tại xem [STATUS.md](STATUS.md). Bảng là kế hoạch, không phải lệnh triển khai toàn bộ hoặc cam kết thời gian.

## Thứ tự triển khai mới

1. Bộ nhớ chủ động có quan hệ (STELLA-025, đã bàn giao); sau đó LLM đề xuất trích xuất, phân biệt mặc định/lần này (STELLA-026).
2. Định danh màn phụ, lưu màn được chọn và mở YouTube có xác nhận/kiểm chứng (STELLA-027), phối hợp STELLA-003/004/002.
3. Nhấn để nói, phản hồi TTS, xác nhận bằng lời và thử giọng riêng: STELLA-008/009/021.
4. Nghiệm thu: nói chuyện → giọng riêng → nhớ sở thích sau khởi động lại → mở YouTube đúng màn và kiểm tra kết quả.
5. Graph kỹ năng/UI nhiều bước/script nháp phát triển sau; không đưa baseline hay Q1/Q2 thành điều kiện phát triển sản phẩm.

Có thể thử adapter quan sát/STT độc lập ở chế độ chỉ đọc, nhưng không nối thêm quyền thao tác trước cổng quyền tác vụ.

## Công việc chưa hoàn tất

| ID | Ưu tiên | Công việc | Trạng thái | Điều kiện hoàn thành / phụ thuộc |
|---|---|---|---|---|
| STELLA-026 | P1 | LLM đề xuất trích xuất/cập nhật/quên | Hoàn thành phần đầu | --extract-memory, hai quan hệ, scope, nguồn và duyệt; 179 tests và 5/5 API vòng cuối. Còn điều kiện/nhiều quan hệ/đánh giá mở rộng |
| STELLA-027 | P1 | Mở YouTube trên màn phụ | Hoàn thành bản đầu | 196 tests; GUI thật trên DISPLAY2 và 3/3 router API thử riêng. Còn người dùng chọn mặc định/thử toàn luồng; chưa phát nhạc |
| STELLA-003 | P1, đầu tiên | Task Manager, quyền, ngân sách và dừng | Đang làm | Đã có [cổng terminal STELLA-023](TASK_MANAGER.md); còn grant nhiều bước/file/domain, token budget và dừng toàn cục.  Lưu nguồn yêu cầu/mục tiêu/phạm vi/grant ngoài LLM; không có task/grant không thao tác; hết hạn/hủy/hoàn thành chặn bước tiếp; đưa cả Notepad local qua cổng chung; có dừng ngoài model |
| STELLA-004 | P1 | Nhật ký tác vụ tối thiểu | Chưa bắt đầu | Theo STELLA-003: ghi bước/quyền/bằng chứng/kết quả/lỗi, che bí mật; xem và xóa được; không tự lưu ảnh/âm thanh ngoài phạm vi |
| STELLA-002 | P1 | Quan sát cửa sổ | Chưa bắt đầu | Phân biệt launch_requested, đúng cửa sổ xuất hiện, timeout/lỗi; chỉ đọc, chưa có click tự do |
| STELLA-001 | P1 | Nghiệm thu mở app qua controller hiện tại | Chờ kiểm chứng thực tế | Sau STELLA-003/002: chọn đúng tên/ID, duyệt đúng tác vụ, cửa sổ thật xuất hiện; từ chối không mở |
| STELLA-018 | P2 | Danh mục và graph kỹ năng | Chưa bắt đầu | Sau STELLA-003: đăng ký kỹ năng hiện có với schema/quyền/điều kiện/kết quả/phiên bản; graph liên kết khả năng, không chứa mẫu câu hoặc tự cấp quyền |
| STELLA-019 | P2 | Quan sát UI/DOM/ảnh trong phạm vi tác vụ | Chưa bắt đầu | Sau STELLA-002/003: dữ liệu gắn cửa sổ/thời điểm, kiểm tra thông tin được gửi; đánh giá model thị giác riêng; nghiệm thu chỉ đọc trước thao tác |
| STELLA-006 | P2 | Một công cụ Windows tiếp theo | Chưa chọn công cụ | Sau nghiệm thu mở app và có metadata: chọn một công cụ, kiểm tra tham số/quyền và postcondition, nghiệm thu riêng |
| STELLA-020 | P2 | Vòng lập kế hoạch → thực hiện → quan sát | Chưa bắt đầu | Sau STELLA-003/004/018/019 và có công cụ đã kiểm chứng: mỗi bước qua policy, đối chiếu kết quả, chặn trạng thái cũ/lặp vô hạn, đóng task đúng và đo ngân sách |
| STELLA-008 | P3 | Thu âm/STT tiếng Việt | Có mã ban đầu, chưa nghiệm thu | Thử microphone, bản chép, chất lượng và độ trễ thật; adapter độc lập, không tự cấp quyền thao tác |
| STELLA-021 | P3 | Giọng nói giao việc/xác nhận/hủy | Có bản đầu STELLA-035 | Mã theo request cho YouTube/Spotify, thu chủ động, thời hạn/hủy; còn nghiệm thu voice thật, speaker verification/echo và dừng toàn cục |
| STELLA-009 | P3 | Phản hồi TTS, sau đó giọng cá nhân | Có mã ban đầu, chưa nghiệm thu | Đo nghe hiểu/độ trễ, không tự nhận tiếng Stella làm lệnh; thử giọng cơ bản trước cá nhân hóa |
| STELLA-022 | Sau | Đề xuất script nháp và tái sử dụng kỹ năng | Chưa bắt đầu | Sau STELLA-018/020: nháp không được chạy; rà soát/thử cách ly/duyệt phiên bản trước promote; giới hạn OS/file/mạng/tiến trình/bí mật, thu hồi được |
| STELLA-005 | Sau | Sở thích và mở rộng xử lý mơ hồ | Có phần chọn app ở STELLA-014/016 | Nghiệm thu nhiều cách nói/đổi ý; sở thích không cấp quyền, không đoán app khi thiếu bằng chứng |
| STELLA-007 | P1 | Bộ nhớ lưu bền | Hoàn thành phần đầu STELLA-025 | Đã tích hợp SQLite; còn trích xuất, sự kiện và truy xuất ngữ nghĩa. Không phục hồi grant đã hết hạn |
| STELLA-010 | Sau | GUI hoặc đường Web | Có mã ban đầu, chưa nghiệm thu | Chọn một đường sau lõi tác vụ; hiển thị task/phạm vi/nút dừng và nghiệm thu riêng |

## Các bước đã bàn giao

| ID | Ưu tiên | Công việc | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| STELLA-036 | P1 | Kiểm tra trí nhớ qua restart và preview ngữ cảnh | Hoàn thành phần ngoại tuyến | [278 tests, vòng đời sáu tiến trình](reports/tests/2026-10-24-STELLA-036.md); còn nghiệm thu hồi tưởng API thật |
| STELLA-035 | P1 | Xác nhận voice cho YouTube/Spotify | Hoàn thành mã và kiểm thử giả lập | [272 tests](reports/tests/2026-10-24-STELLA-035.md); người dùng đã nghiệm thu bước 1, còn thử câu xác nhận thật |
| STELLA-034 | P1 | Spotify màn phụ và câu xác nhận rời | Hoàn thành bản đầu | [259 tests, Spotify thật DISPLAY2](reports/tests/2026-10-24-STELLA-034.md); còn nghiệm thu voice→Spotify, chưa phát nhạc |
| STELLA-032 | P1 | TTS Windows vi-VN cơ bản | Hoàn thành bản đầu | [238 tests và phát mẫu thật](reports/tests/2026-10-24-STELLA-032.md); còn nghiệm thu nghe, chưa giọng mẫu |
| STELLA-031 | P1 | Đầu vào giọng nói chủ động qua API | Hoàn thành mã/kiểm thử giả lập | [228 tests, thiết bị thật](reports/tests/2026-10-24-STELLA-031.md); còn nghiệm thu giọng thật, xác nhận voice và TTS |
| STELLA-029 | P1 | Mở app YouTube đã cài thay Edge riêng | Hoàn thành bản đầu | [208 tests, GUI thật trên DISPLAY2](reports/tests/2026-10-24-STELLA-029.md); xác minh cửa sổ, chưa nội dung trang |
| STELLA-025 | P1 | Bộ nhớ quan hệ chủ động SQLite | Hoàn thành phần đầu | [164 kiểm thử](reports/tests/2026-10-24-STELLA-025.md); chưa thử LLM thật/giọng nói/màn phụ |
| STELLA-024 | P1 | Sửa xác nhận OKE và lỗi quyết định khi mở app | Hoàn thành | [147 kiểm thử, API/danh mục thật và launcher giả](reports/tests/2026-10-23-STELLA-024.md); chưa nghiệm thu cửa sổ |
| STELLA-023 | P1 | Cổng quyền terminal, phần đầu STELLA-003 | Hoàn thành | [145 kiểm thử](reports/tests/2026-10-23-STELLA-023.md); chưa nghiệm thu Windows thật |
| STELLA-017 | P1 | Cập nhật hướng phát triển | Hoàn thành | [Định hướng và kiểm tra tài liệu](history/2026-10-23-STELLA-017-direction.md); không đổi mã |
| STELLA-016 | P1 | Bộ điều phối LLM có cấu trúc, bản đầu | Hoàn thành | 123 kiểm thử; 16 yêu cầu đo NLU với giới hạn đã ghi; [bằng chứng](history/2026-10-23-STELLA-016-llm-controller.md) |
| STELLA-015 | P1 | Tách xác nhận khỏi terminal, chuẩn bị adapter giọng nói | Hoàn thành phần chữ | 132 kiểm thử; hết hạn, ràng buộc yêu cầu, dùng một lần; [bằng chứng](history/2026-10-23-STELLA-015-confirmation.md) |
| STELLA-014 | P1 | Sửa chọn tên mơ hồ và báo mở thiếu công cụ | Hoàn thành | 113 kiểm thử; đọc danh mục thật đúng hai mục Cốc Cốc; [bằng chứng](history/2026-10-23-STELLA-014-app-choice.md) |
| STELLA-013 | P1 | Sửa xác nhận ngoài prompt, câu ghép và giảm API | Hoàn thành | 104 kiểm thử; không dùng thêm API trong bước này; [bằng chứng](history/2026-10-23-STELLA-013-confirmation-quota.md) |
| STELLA-012 | P1 | Sửa dừng sau tìm và hiểu “mở đi” | Hoàn thành | 99 kiểm thử; thử ba câu YouTube qua Groq thật; [bằng chứng](history/2026-10-23-STELLA-012-open-context.md) |
| STELLA-011 | P1 | Sửa thứ tự cấp công cụ | Hoàn thành | 89 kiểm thử đạt; hai câu qua API thật đến xác nhận; [bằng chứng](history/2026-10-23-STELLA-011-tool-order.md) |

Các mốc mới chưa được triển khai. Khi bàn giao: cập nhật STATUS, ROADMAP, CHANGELOG, history và báo cáo kiểm chứng; không dùng số đo cũ để chứng nhận tính năng tương lai.
