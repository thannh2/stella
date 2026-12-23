# Nhật ký bàn giao Stella

Mỗi mục ghi thay đổi đã thực hiện. Kế hoạch nằm ở [ROADMAP.md](ROADMAP.md); trạng thái hiện tại ở [STATUS.md](STATUS.md).

## 2026-10-24 — STELLA-036: nhìn được ký ức truy xuất và kiểm tra qua restart

- `/memory recall` không gọi model; giới hạn ngữ cảnh 6.000 ký tự, không cắt nguồn/giá trị của từng mục.
- Script vòng đời trong sáu tiến trình với DB tạm. 278 tests đạt; chưa thử mới trả lời hồi tưởng qua API. [Cách thử](MEMORY_ACCEPTANCE.md).

## 2026-10-24 — STELLA-035: xác nhận app bằng giọng nói

- Ghi nhận người dùng nghiệm thu bước 1. Thêm --voice-confirm cho YouTube/Spotify, đọc thao tác/mã và thu chủ động tại câu hỏi đang chờ.
- Mã đúng mới submit request ID; quá hạn/không rõ/lỗi/hủy không chạy, không tự retry. Còn dùng bàn phím khi tắt TTS.
- 272 tests đạt; không thu âm hoặc gọi API thật. [Cách dùng và giới hạn](VOICE_CONFIRMATION.md).

## 2026-10-24 — STELLA-034: Spotify trên màn phụ và chặn xác nhận rời

- `/spotify`, `--secondary-apps` và adapter được đăng ký cho Spotify; ID/màn được duyệt trước mở và vị trí được kiểm tra sau chuyển.
- Đọc danh tính tiến trình khi cửa sổ không có AUMID riêng; không đoán theo tiêu đề/tên exe.
- Câu xác nhận rời không gọi AI hoặc replay tác vụ. 259 tests đạt, Spotify thật xác minh DISPLAY2; chưa phát nhạc. [Chi tiết](SECONDARY_APPS.md).

## 2026-10-24 — STELLA-033: chặn bản thu thiếu tiếng nói và chép lời thiếu tin cậy

- WebRTC VAD nhẹ + RMS/DC/crop trước STT; verbose_json và metadata gate sau STT, không bỏ qua lỗi bộ lọc.
- Hiện thiết bị thu, chặn nhãn loopback thông dụng; bản chép không xác nhận danh tính. Vẫn cần tai nghe/dừng tiếng nền và duyệt.
- 246 tests, không thu/API thật. [Chi tiết](VOICE_NOISE.md).

## 2026-10-24 — STELLA-032: giọng trả lời Windows

- --speak với WinRT/giọng vi-VN có sẵn; không API TTS hoặc model clone, không file audio.
- /tts on|off|test, /voices, Ctrl+C dừng worker khi đọc; chữ và quyền tác vụ giữ nguyên.
- 238 tests; render/phát mẫu Microsoft An thực tế hoàn thành, còn nghiệm thu nghe/giọng người dùng. [Hướng dẫn](SPOKEN_REPLIES.md).

## 2026-10-24 — STELLA-031: nhập giọng nói chủ động

- --voice, /voice, /microphones; thu mono PCM16 trong RAM, giới hạn 2–20 giây, Groq STT một request, duyệt transcript bằng bàn phím.
- Không nghe nền/TTS, không ghi audio ra file; không cấp quyền màn chính từ lệnh / nhận qua STT.
- Cài sounddevice 0.5.6; 228 tests và thiết bị/định dạng kiểm tra đạt, chưa thu/chuyển giọng thật. [Chi tiết](VOICE_INPUT.md).

## 2026-10-24 — STELLA-030: giới hạn mặc định vào màn phụ

- Chọn phụ cho YouTube mặc định, không rơi về chính hoặc persist primary qua /display.
- /main quyền một lượt ngoài LLM; chặn app chung/Notepad chưa có adapter màn phụ khi không có ngoại lệ.
- 216 kiểm thử ngoại tuyến, không thao tác thật hoặc đổi dữ liệu người dùng. [Giới hạn](DISPLAY_POLICY.md).

## 2026-10-24 — STELLA-029: dùng app YouTube đã cài

- --youtube-tools mở app Start Menu, không khởi chạy Edge riêng; xác nhận app/màn, không fallback browser.
- Kiểm tra AUMID, chọn cửa sổ mới/đang kích hoạt và chuyển màn; chưa xác minh trang/video.
- 208 tests và GUI thật trên DISPLAY2 đạt. [Hướng dẫn](INSTALLED_YOUTUBE.md), [bằng chứng](reports/tests/2026-10-24-STELLA-029.md).

## 2026-10-24 — STELLA-028: sửa tìm cửa sổ và chuyển màn

- Lấy PID browser từ CDP; theo dõi đúng target ID và tìm HWND theo PID/title token. Không tiếp quản tab khác khi target đóng.
- Tắt extension trong profile Stella, truyền vị trí lúc khởi chạy; không giả định launcher còn sống hoặc browser chỉ có một tab.
- 199 tests; cùng cửa sổ thật đạt màn chính rồi phụ. [Bằng chứng](reports/tests/2026-10-24-STELLA-028.md), [lịch sử](history/2026-10-24-STELLA-028-window.md).

## 2026-10-24 — STELLA-027: YouTube trên màn đã chọn

- Đọc/chọn màn theo ID, lưu default; chọn một lượt không ghi đè, mất màn không fallback.
- --youtube-tools: Edge riêng, xác nhận có hạn, URL cố định, kiểm tra DOM/cửa sổ; chưa phát nhạc.
- 196 tests; GUI thật đạt trên màn phụ; 3/3 router API thử riêng. [Báo cáo](reports/tests/2026-10-24-STELLA-027.md), [hướng dẫn](YOUTUBE_DISPLAY.md).

## 2026-10-24 — STELLA-026: LLM đề xuất trích xuất KG

- --extract-memory cho Groq, tối đa một đề xuất về music/display.default; Python gắn nguồn, kiểm tra và hỏi duyệt trước ghi/quên.
- Migration SQLite schema 2 lưu evidence. Scope tạm không cập nhật mặc định; chưa điều khiển màn hình.
- 179 kiểm thử ngoại tuyến; API đầu 2/5, sau sửa marker nguồn 5/5. [Báo cáo](reports/tests/2026-10-24-STELLA-026.md), [hướng dẫn](MEMORY_EXTRACTION.md).

## 2026-10-24 — STELLA-025: bộ nhớ quan hệ SQLite

- Thêm lưu/xem/sửa/quên và tìm FTS5, nguồn/thời gian và phiên bản hiệu lực; không tải model hoặc cài phụ thuộc.
- CLI ngoại tuyến và --memory cho ba adapter terminal; lệnh bộ nhớ không gọi API. Mục truy xuất được gửi provider khi hội thoại, không tự trích xuất lời nói.
- Ghi quyết định API-first, màn phụ/YouTube, phát triển tự do và nguồn nghiên cứu. Chưa có thao tác màn phụ/YouTube hoặc giọng nói.
- [164 kiểm thử](reports/tests/2026-10-24-STELLA-025.md), [lịch sử](history/2026-10-24-STELLA-025-memory.md), [hướng dẫn](MEMORY.md).

## 2026-10-23 — STELLA-024: sửa lỗi OKE và sinh quyết định

- Nhận ok/oke/okay/ô kê ở xác nhận, vẫn so khớp toàn câu và chặn phủ định/câu ghép.
- Qwen hiện tại dùng JSON Schema strict, kiểm tra Python vẫn giữ; không chạy failed_generation hoặc tự retry lỗi 400/429.
- Làm rõ mở khác tìm và yêu cầu app mới thay ngữ cảnh cũ; không thêm mẫu câu Python cho tên app.
- 147 kiểm thử; 9 yêu cầu API, launcher giả. Vòng cuối Edge/Zalo đúng và nhận OKE. Chưa mở app thật hoặc hỗ trợ phát nhạc.

Bằng chứng: [lịch sử](history/2026-10-23-STELLA-024-usability.md), [kiểm thử](reports/tests/2026-10-23-STELLA-024.md).

## 2026-10-23 — STELLA-023: cổng quyền terminal

- Thêm TaskManager/ExecutionTask, scope apps/local_notepad, hạn 120 giây và bộ đếm một AI/tìm/mở.
- Nối controller, AppToolSession, kiểm tra trước Popen và đường Notepad; quyền đóng khi xử lý xong/hủy/hết hạn/lỗi.
- Thêm /task và /stop, không gọi AI. Chưa phải dừng nền hay quyền tác vụ tổng quát; STELLA-003 còn Đang làm.
- 145 kiểm thử đạt, không gọi API hoặc mở app thật.

Bằng chứng: [hướng dẫn](TASK_MANAGER.md), [lịch sử](history/2026-10-23-STELLA-023-task-gate.md), [kiểm thử](reports/tests/2026-10-23-STELLA-023.md).

## 2026-10-23 — STELLA-017: cập nhật hướng phát triển

- Ghi hướng trợ lý Windows nhận lệnh bằng giọng nói, quan sát và thực hiện trong quyền tác vụ.
- Tách kiến trúc hiện tại với đích; đánh giá khả thi có nguồn và giới hạn, không cam kết năng lực như người hoặc không bao giờ sai.
- Ưu tiên Task Manager/quyền/nhật ký/dừng, rồi quan sát, graph kỹ năng, vòng thực hiện, giọng nói và quy trình script nháp.
- Chỉ thay tài liệu; không đổi mã, không gọi API model, không thử âm thanh/màn hình hoặc triển khai các mốc tương lai.

Bằng chứng: [định hướng](DEVELOPMENT_DIRECTION.md), [lịch sử](history/2026-10-23-STELLA-017-direction.md), [ADR-0003](decisions/0003-voice-visual-task-agent.md), [kiểm tra tài liệu](reports/tests/2026-10-23-STELLA-017-docs.md).

## 2026-10-23 — STELLA-016: LLM hiểu ý, Python giữ trạng thái

- Thay nhận diện câu cố định và vòng tool calling bằng một AppDecision JSON mỗi lượt.
- Thêm AppTask do Python giữ; lựa chọn bằng mô tả/thứ tự qua task/candidate ID, tìm lại và xác nhận trước mở.
- Giữ executor và xác nhận; không thêm shell, phát nhạc, microphone hay tự duyệt.
- 123 kiểm thử đạt. Hai vòng 7 câu và 2 kiểm tra riêng dùng 16 yêu cầu API; vòng 2 đạt 6/7, còn hiểu nhầm câu nhắc mục đích nghe nhạc. Không mở app thật.

Bằng chứng: [lịch sử](history/2026-10-23-STELLA-016-llm-controller.md), [kiểm thử/NLU](reports/tests/2026-10-23-STELLA-016.md), [ADR-0002](decisions/0002-llm-controller.md).

## 2026-10-23 — STELLA-015: xác nhận độc lập với kênh nhập

- Thêm ConfirmationManager với yêu cầu gắn action/tên/ID mục tiêu, mã riêng, hạn 30 giây, chỉ dùng một lần.
- Terminal chỉ là adapter nhập; nhận y/đồng ý/mở đi/hủy. Không rõ, hết hạn hoặc ngắt nhập thì không duyệt.
- Các câu xác nhận/hủy rời ngoài prompt không gọi AI; “mở đi” có ngữ cảnh vẫn tạo bước xác nhận mới.
- 132 kiểm thử đạt; không gọi API/mở app thật và chưa nối microphone.

Bằng chứng: [lịch sử](history/2026-10-23-STELLA-015-confirmation.md), [kiểm thử](reports/tests/2026-10-23-STELLA-015.md), [hướng dẫn](CONFIRMATION.md).

## 2026-10-23 — STELLA-014: lựa chọn app và trạng thái thực tế

- Giữ danh sách nhiều tên cho lượt kế tiếp; nhận tên không phân biệt dấu/hoa/thường, hỗ trợ “cốc cốc đi”.
- Tìm lại và lọc đúng tên đã chọn trước khi cấp quyền ID; trùng tên hoặc mục biến mất không được tự chọn khác.
- Lệnh mở/lựa chọn nhận diện lấy trạng thái từ session, không dùng lời model báo thành công thiếu công cụ. Thêm bộ lọc một số mẫu báo mở trong chat tự do.
- 113 kiểm thử đạt; đọc Windows thật có hai mục Cốc Cốc. Không gọi API hay mở app thật.

Bằng chứng: [lịch sử](history/2026-10-23-STELLA-014-app-choice.md), [kiểm thử](reports/tests/2026-10-23-STELLA-014.md).

## 2026-10-23 — STELLA-013: xác nhận đúng chỗ và giảm token

- Nhập y/yes/có hoặc n/no tại dòng Bạn: chỉ nhận hướng dẫn, không gọi AI hay đề nghị mở lại.
- Câu mở ghép thêm hành động theo mẫu yêu cầu tách lệnh, tránh tự chuyển sang app khác.
- Trả kết quả ngay sau một lần đề nghị mở; bỏ lượt AI diễn đạt. Chỉ gửi câu hỏi/trả lời cuối của các lượt cũ, vẫn giữ dấu vết đầy đủ trong RAM.
- 104 kiểm thử đạt; không gọi API hoặc mở ứng dụng thật trong bước này. 429 không tự retry.

Bằng chứng: [lịch sử](history/2026-10-23-STELLA-013-confirmation-quota.md), [kiểm thử](reports/tests/2026-10-23-STELLA-013.md).

## 2026-10-23 — STELLA-012: tiếp tục từ tìm sang mở

- Câu mở rõ ràng dùng tool_choice để tìm rồi đề nghị mở; câu tìm rõ ràng bắt buộc tìm bằng công cụ và không được mở.
- “Mở đi” dùng tên app từ kết quả duy nhất của lượt trước; tìm lại trong session mới, vẫn xác nhận trực tiếp.
- Ngữ cảnh chỉ dùng cho lượt kế tiếp; từ chối/đề nghị mở không tạo quyền tiếp nối.
- 99 kiểm thử đạt. Thử Groq thật vòng cuối: ba câu YouTube đúng luồng, 8 yêu cầu HTTP, không mở app.

Bằng chứng: [lịch sử](history/2026-10-23-STELLA-012-open-context.md), [kiểm thử](reports/tests/2026-10-23-STELLA-012.md).

## 2026-10-23 — STELLA-011: cấp công cụ theo trạng thái

- Sửa trường hợp model đề nghị mở trước khi tìm trong lượt hiện tại.
- Cấp open_app sau kết quả duy nhất, giới hạn ID bằng enum và kiểm tra Python. Vẫn xác nhận trực tiếp qua terminal.
- Truy vấn mới thu hồi ID cũ; tìm thành công xóa lỗi có thể phục hồi.
- 89 kiểm thử đạt; hai câu qua API thật đến xác nhận, tổng 6 yêu cầu HTTP, không mở app.

Bằng chứng: [lịch sử](history/2026-10-23-STELLA-011-tool-order.md), [kiểm thử](reports/tests/2026-10-23-STELLA-011.md).

## 2026-10-23 — Thiết lập theo dõi phát triển

- Thêm STATUS, ROADMAP và nhật ký bàn giao.
- Thêm baseline tổng hợp quá trình phát triển, quyết định kiến trúc và báo cáo kiểm thử.
- Lưu báo cáo model trước đây trong reports/models/ theo thời điểm; giữ MODEL_TEST_REPORT.md làm trang dẫn.
- Đổi báo cáo model mới sang tên riêng theo từng lượt chạy cho cả Markdown và JSON; không tự ghi đè tệp có sẵn lúc bắt đầu.
- Xác nhận 84 kiểm thử ngoại tuyến đạt; không gọi API hay mở app trong bước này.

Bằng chứng: [bản ghi phát triển](history/2026-10-23-baseline.md), [kiểm thử](reports/tests/2026-10-23-baseline.md).

Các bước trước được tổng hợp trong baseline, không tạo các mục lịch sử có ngày hoặc commit chưa được xác minh.

## Cách ghi mục tiếp theo

Đặt mục mới phía trên, gồm ngày Asia/Saigon, ID công việc, hành vi thay đổi, cách kiểm tra, giới hạn và liên kết bằng chứng. Không đưa key hoặc hội thoại cá nhân vào đây.
