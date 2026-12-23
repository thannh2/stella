# Hướng phát triển Stella: trợ lý Windows nhận lệnh bằng giọng nói

Cập nhật: 24/10/2026, Asia/Saigon. Hiện trạng và bằng chứng nằm ở [STATUS.md](STATUS.md). Quyết định mới: API-first để giảm tải máy; graph ký ức lưu bằng SQLite ở bản đầu; màn phụ làm đích mặc định sau khi chọn màn cụ thể; tác vụ mẫu mở YouTube. Xem [ADR-0004](decisions/0004-personal-memory.md).

Ưu tiên trải nghiệm: giao tiếp → giọng riêng → nhớ sở thích qua khởi động lại → mở YouTube có xác nhận và kiểm tra kết quả. Đã có bộ nhớ STELLA-025/026 và [YouTube/màn hình STELLA-027](YOUTUBE_DISPLAY.md), chưa tích hợp giọng nói. Phát triển tự do phục vụ cá nhân; [nghiên cứu](RESEARCH_REFERENCES.md) là hướng mở, chưa cam kết tính mới/Q1/Q2.

## 1. Mục tiêu và đánh giá khả thi

Stella nhận yêu cầu tự nhiên bằng chữ hoặc giọng nói, quan sát ứng dụng/màn hình, lập kế hoạch và thực hiện các bước phục vụ mục tiêu được giao. Người dùng quyết định việc cần làm; Stella tự chọn cách làm trong phạm vi đã cấp.

Hướng này khả thi cho những nhóm tác vụ Windows được xác định và nghiệm thu dần. Windows UI Automation cung cấp khả năng đọc thuộc tính và tương tác với nhiều thành phần giao diện; đây là cơ sở kỹ thuật cho lớp quan sát/thực thi theo phần tử. [Microsoft UI Automation Overview](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-uiautomationoverview).

Nghiên cứu UFO đã kết hợp quan sát giao diện và thông tin control để thực hiện yêu cầu trên ứng dụng Windows, với thử nghiệm trên 9 ứng dụng. Đây là bằng chứng cho tính khả thi của hướng agent giao diện, không chứng minh hiệu năng, độ an toàn hoặc độ tương thích của Stella. [UFO, bản v5 năm 2024](https://arxiv.org/abs/2402.07939v5).

Khả năng linh hoạt như con người trên mọi ứng dụng, tự tạo mọi công cụ và không bao giờ sai chưa phải cam kết sản phẩm. Model có thể hiểu nhầm, nhìn sai hoặc thiếu khả năng; giao diện, quyền Windows, trạng thái đăng nhập, tiếng Việt và độ trễ phải được đo trên máy thực tế.

Chưa chọn mới model, thư viện UI automation hoặc dịch vụ STT/TTS. Bộ nhớ quan hệ ban đầu dùng SQLite/FTS5, chưa cần server graph. Chưa kiểm chứng model hiện tại nhận ảnh; cần đánh giá adapter thị giác riêng, không suy từ việc chat thành công rằng đã nhìn được màn hình.

## 2. Nguyên tắc sản phẩm

- Không có tác vụ do người dùng giao đang hoạt động thì không thực hiện thao tác Windows. Lịch chờ/nghe hoặc đọc ảnh nền không mặc nhiên được cấp cùng quyền thao tác.
- Trong tác vụ, LLM hiểu ý định và chọn bước; Python quản lý mục tiêu, phạm vi, quyền, ngân sách và trạng thái thực thi.
- Nội dung trang web, ảnh màn hình, tên app và kết quả công cụ là dữ liệu. Chúng không được tự tạo tác vụ, đổi mục tiêu hoặc cấp quyền.
- Có thể cấp quyền theo cả tác vụ cho nhóm thao tác đã xác định. Chỉ hỏi bổ sung khi vượt phạm vi, thay mục tiêu, cần quyền mới hoặc có thao tác nhạy cảm; không bắt người dùng duyệt mọi cú nhấp.
- Không đủ thông tin hoặc quan sát lệch kế hoạch thì hỏi rõ/dừng. Chỉ báo hoàn thành khi điều kiện kết quả được kiểm tra.
- Hoàn thành, hủy hoặc hết hạn phải đóng tác vụ và thu hồi quyền; không tự bắt đầu việc khác.
- Phát triển và kiểm chứng từng khả năng. Không dùng danh sách mẫu câu làm bộ hiểu ngôn ngữ; vẫn dùng kiểm tra xác định cho hợp đồng công cụ và quyền.

Cập nhật STELLA-023: Notepad terminal đã qua policy cố định của TaskManager. Cổng mới chỉ bao phủ terminal/app-tools; main.py/SystemTools và công cụ chẩn đoán trực tiếp còn cần rà soát, chưa thể tuyên bố toàn bộ chương trình là sandbox.

## 3. Kiến trúc đích

```mermaid
flowchart TD
    U[Người dùng: chữ hoặc giọng nói] --> I[Adapter đầu vào và nguồn yêu cầu]
    I --> T[Task Manager: mục tiêu / phạm vi / quyền / ngân sách]
    T --> P[LLM lập kế hoạch]
    K[Danh mục và graph kỹ năng đã duyệt] --> P
    O[Quan sát: cửa sổ / UI tree / DOM / ảnh] --> P
    P --> G[Python kiểm tra bước và quyền]
    G -->|Cần duyệt| C[Xác nhận gắn đúng yêu cầu]
    C --> G
    G -->|Được phép| E[Thực hiện một bước]
    E --> V[Kiểm chứng kết quả và ghi nhật ký]
    V --> O
    V -->|Đủ điều kiện| D[Đóng tác vụ và thu hồi quyền]
    V -->|Thiếu công cụ| M[Đề xuất kỹ năng hoặc script nháp]
    M --> Q[Kiểm tra / thử cách ly / duyệt phiên bản]
    Q --> K
    S[Dừng ngoài model] --> G
```

### Tác vụ và quyền

Task Manager giữ task_id, nguồn yêu cầu, mục tiêu, điều kiện hoàn thành, app/tài nguyên được phép, nhóm thao tác, thời hạn và ngân sách. Vòng đời dự kiến: idle → planning → running/awaiting_confirmation/verifying → completed/failed/cancelled/expired.

AppTask vẫn chỉ giữ truy vấn/ứng viên. STELLA-023 đã thêm ExecutionTask/TaskManager cho terminal, giới hạn thời gian và số lượt; đây mới là phần đầu, chưa có quyền nhiều bước/tài nguyên tổng quát. [Hiện trạng cổng quyền](TASK_MANAGER.md). ConfirmationManager hiện tại giữ yêu cầu xác nhận dùng một lần; nó không thay thế quyền tác vụ.

Mọi thao tác phải qua cổng kiểm tra độc lập với model. Không có grant phù hợp, tác vụ đã đóng hoặc hết ngân sách thì không chạy bước tiếp theo. Nút/phím dừng hoạt động ngoài đường suy luận LLM; câu “dừng” bằng giọng nói là một kênh bổ sung.

Dừng ngăn thao tác tiếp theo, không bảo đảm hoàn tác thao tác đã xảy ra. Mỗi công cụ cần ghi rõ khả năng hủy/hoàn tác và thời điểm tác động.

### Quan sát và thực hiện

Ưu tiên đọc trạng thái qua API/DOM/UI Automation khi có thông tin phù hợp; dùng ảnh màn hình khi cần hiểu bố cục hoặc thiếu phần tử có cấu trúc. Đây là lựa chọn thiết kế cần thử theo app, không giả định mọi giao diện đều đọc được.

Một bước phải có mục tiêu, tham số, điều kiện trước và điều kiện sau. Gắn quan sát với thời điểm/cửa sổ/phiên bản trạng thái; khi focus hoặc giao diện thay đổi thì quan sát lại trước thao tác có tọa độ. Giới hạn số lần phục hồi và không lặp vô hạn.

Mốc đầu chỉ quan sát cửa sổ. Việc đọc UI tree, gửi ảnh cho model, click/gõ và xác minh nội dung thuộc các mốc sau. Phải xác định phạm vi ảnh/dữ liệu được phép gửi và cách xử lý thông tin nhạy cảm trước khi bật adapter đó.

### Giọng nói và xác nhận

Adapter STT đưa bản chép và thông tin chất lượng vào cùng luồng tác vụ. LLM diễn giải ngôn ngữ trong ngữ cảnh; chương trình gắn quyết định xác nhận với request_id, thao tác/mục tiêu cụ thể, thời hạn và nguồn đầu vào đáng tin cậy.

Không nghe rõ, phản hồi cũ, mục tiêu đã đổi hoặc âm thanh không xác định nguồn thì không duyệt. Cần xử lý tiếng vọng, âm thanh từ video và giọng Stella tự phát; có kênh dừng vật lý khi nhận dạng giọng nói không hoạt động. Chưa giả định xác thực người nói bằng giọng đã có.

Mô-đun xác nhận hiện dùng tập câu ngắn và chưa nhận “oke”. Đây là giới hạn hiện trạng, không phải bộ hiểu ngôn ngữ đích. Việc diễn giải xác nhận tự nhiên qua LLM/STT cần được đo riêng; không biến lời model tự khẳng định thành bằng chứng người dùng đã duyệt.

### Graph kỹ năng và script mới

Mỗi kỹ năng cần có mục đích, schema đầu vào/đầu ra, quyền, tác động phụ, điều kiện trước/sau, cách kiểm chứng, phiên bản và bằng chứng thử. Graph liên kết mục tiêu → kỹ năng → điều kiện/kỹ năng phụ → kết quả.

Graph mô tả khả năng, không liệt kê từng câu tiếng Việt và không cấp quyền thực thi. Giai đoạn đầu đăng ký find/open hiện có và một số công cụ đã kiểm chứng; chưa cần quyết định dùng hệ quản trị graph chuyên biệt.

Nếu thiếu kỹ năng: đề xuất → script nháp → rà soát → thử cách ly → duyệt phiên bản → đưa vào danh mục sử dụng. Bản nháp không có quyền chạy và không được tự sửa chính sách/grant. Việc kiểm tra cú pháp hoặc nhờ một LLM khác đọc mã chưa đủ chứng minh an toàn.

Chạy mã sinh tự động có quyền Windows rộng là phần khó và làm sau. Cần ranh giới hệ điều hành phù hợp cùng giới hạn file, mạng, tiến trình, bí mật và thời gian; không coi blacklist từ khóa hoặc subprocess đơn thuần là sandbox.

## 4. Lộ trình và điều kiện nghiệm thu

| Mốc | Công việc | Điều kiện qua mốc |
|---|---|---|
| A | Task Manager, quyền, ngân sách, nhật ký cơ bản và dừng | Không có tác vụ không thao tác; grant không vượt mục tiêu; hoàn thành/hủy/hết hạn chặn bước tiếp; kiểm tra cả đường local |
| B | Quan sát cửa sổ và nghiệm thu mở app | Ghi bằng chứng đúng app/cửa sổ trước-sau; phân biệt launch_requested, observed, timeout, lỗi |
| C | Danh mục/graph kỹ năng, quan sát UI/ảnh chỉ đọc | Metadata có schema/quyền/postcondition; dữ liệu quan sát đủ cho các tình huống mẫu; chưa tự cấp quyền click |
| D | Vòng kế hoạch → thao tác → quan sát | Chạy một kỹ năng mỗi bước; lệch trạng thái thì quan sát lại/hỏi/dừng; giới hạn bước/thời gian/API |
| E | Giọng nói: giao việc, xác nhận, hủy và phản hồi | Thử tiếng Việt/microphone thật; không duyệt khi nghe không rõ, echo, âm thanh video, request cũ; có cách dừng ngoài model |
| F | Tạo và tái sử dụng kỹ năng | Thiếu công cụ tạo nháp, không chạy ngay; thử cách ly và bằng chứng phiên bản trước khi promote; thu hồi được |

STT/TTS có thể được thử độc lập khi đến lượt, nhưng không nối vào quyền thao tác trước mốc A. Graph và khả năng nhìn màn hình phải đi cùng giới hạn tác vụ, không đứng thay cho chúng.

Bài nghiệm thu mới: “Mở YouTube” → xác nhận đúng tác vụ/màn → mở trang trong cửa sổ trên màn phụ đã chọn → kiểm tra cửa sổ và trang → báo kết quả thật. Hai màn vẫn dùng chung phiên Windows/chuột/phím, chưa bảo đảm thao tác độc lập với màn chính. Tìm/phát nhạc là bước sau.

Bộ đánh giá cần có cách nói chưa nằm trong prompt, đổi ý, tên mơ hồ, app thiếu, focus đổi, API lỗi, người dùng hủy, yêu cầu vượt quyền và nội dung màn hình cố hướng dẫn thao tác khác. Đo tỷ lệ hoàn thành, chọn nhầm app, dừng đúng, tác động ngoài phạm vi, số bước, độ trễ và chi phí. Không suy kết luận từ một vài demo thành công.

Mã công việc, phụ thuộc và trạng thái theo [ROADMAP.md](ROADMAP.md). Ưu tiên: bộ nhớ STELLA-025/026 → YouTube/màn phụ STELLA-027 cùng quyền/quan sát tương ứng → giọng nói → mở rộng kỹ năng. Bảng A–F mô tả năng lực đích, không thay thứ tự bàn giao nhỏ này.

## 5. Phạm vi lần cập nhật này

Lần STELLA-017 chỉ cập nhật định hướng, kiến trúc đích, roadmap và tài liệu quản lý. Cổng quyền terminal triển khai sau đó được ghi riêng ở [STELLA-023](history/2026-10-23-STELLA-023-task-gate.md). Không thay mã, mở app, gọi API model, thu âm, chụp màn hình hoặc triển khai graph/script tự sinh trong lần này.

[ADR-0003](decisions/0003-voice-visual-task-agent.md) ghi quyết định; [lịch sử](history/2026-10-23-STELLA-017-direction.md) ghi lần bàn giao. Các báo cáo kiểm thử trước vẫn giữ nguyên giá trị lịch sử, không chứng nhận những mốc tương lai.
