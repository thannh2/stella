# Trạng thái hiện tại của Stella

Cập nhật: 24/10/2026, Asia/Saigon. Trạng thái hiện tại nằm ở đây; các bước cũ được giữ trong history/ và CHANGELOG.md.

## Mốc hiện tại

STELLA-036: `/memory recall` xem đúng dữ liệu sẽ gửi model mà không gọi API; ngữ cảnh tối đa 6.000 ký tự, giữ nguyên mục/nguồn. Script kiểm tra vòng đời sở thích qua sáu tiến trình với SQLite tạm. **278 tests đạt**, chưa thử mới hồi tưởng với API thật. [Nghiệm thu trí nhớ](MEMORY_ACCEPTANCE.md), [báo cáo](reports/tests/2026-10-24-STELLA-036.md). Xác nhận voice STELLA-035 vẫn chờ người dùng thử.

STELLA-035: người dùng đã thông báo nghiệm thu bước 1 (voice → mở app màn phụ). Thêm tùy chọn `--voice-confirm` cho YouTube/Spotify: đọc thao tác + mã, `/voice` tại câu hỏi để thu đồng ý đúng mã/hủy; ràng buộc request/thời hạn, không LLM duyệt. **272 tests đạt**, chưa thử voice confirmation thật. [Hướng dẫn](VOICE_CONFIRMATION.md), [báo cáo](reports/tests/2026-10-24-STELLA-035.md).

STELLA-034: thêm Spotify có xác nhận và kiểm chứng màn phụ, `/spotify`, alias `--secondary-apps`; câu `y/n/OKE/okela` rời ở dòng nhập không gọi model hoặc tạo thao tác. **259 tests đạt; Spotify thật đã xác minh trên DISPLAY2**. Chưa phát nhạc hoặc thử mới toàn luồng voice→Spotify. [Hướng dẫn](SECONDARY_APPS.md), [báo cáo](reports/tests/2026-10-24-STELLA-034.md).

STELLA-033: VAD WebRTC/RMS/DC trước upload, metadata STT kiểm tra sau upload, hiển thị mic và nhãn bản chép không xác thực người nói. 246 tests đạt; vẫn có thể thu tiếng người từ video, chưa speaker verification. [Giải thích và cách thử](VOICE_NOISE.md).

STELLA-032: --speak đọc trả lời bằng giọng Windows, mặc định vi-VN; /tts on|off|test, /voices và Ctrl+C ngắt đọc. 238 tests đạt, render/phát mẫu Microsoft An thực tế hoàn thành; chưa người dùng đánh giá nghe hoặc STT/voice→app toàn luồng. Chưa giọng mẫu/xác nhận voice. [Hướng dẫn](SPOKEN_REPLIES.md), [báo cáo](reports/tests/2026-10-24-STELLA-032.md).

STELLA-031: --voice cho Groq, /voice thu chủ động và /microphones liệt kê; WAV trong RAM → STT API → duyệt keyboard → router. 228 tests đạt, thiết bị/định dạng kiểm tra thật; chưa thu hoặc chép giọng thật. Chưa TTS/voice confirmation. [Hướng dẫn](VOICE_INPUT.md), [báo cáo](reports/tests/2026-10-24-STELLA-031.md).

STELLA-030: terminal mặc định phạm vi màn phụ; default chính không cấp quyền, thiếu phụ không fallback. /main cho phép riêng một lượt; generic app/Notepad chưa hỗ trợ đặt màn bị chặn nếu không có ngoại lệ. 216 tests đạt, chưa OS isolation. [Quy tắc](DISPLAY_POLICY.md), [bằng chứng](reports/tests/2026-10-24-STELLA-030.md).

STELLA-029: --youtube-tools nay mở **app YouTube đã cài**, xác nhận đúng app/màn và xác minh cửa sổ bằng AUMID/Win32. Không dùng Edge CDP riêng hoặc fallback. GUI thật đạt trên DISPLAY2, 208 tests đạt; chưa kiểm tra nội dung trang/phát nhạc. [Hướng dẫn](INSTALLED_YOUTUBE.md), [báo cáo](reports/tests/2026-10-24-STELLA-029.md). Các mục STELLA-027/028 dưới đây mô tả đường Edge cũ.

STELLA-028 sửa nhận diện PID/target/cửa sổ Edge và bỏ giả định chỉ có một tab. **199 kiểm thử đạt; GUI thật cùng cửa sổ đạt trên DISPLAY1 rồi DISPLAY2.** Vẫn cần người dùng chạy lại phiên terminal mới. [Báo cáo và giới hạn](reports/tests/2026-10-24-STELLA-028.md). /display chỉ dùng khi bật --youtube-tools, không phải --app-tools đơn thuần.

STELLA-027: --youtube-tools, /displays, /display <số>, /youtube; Groq open_youtube, xác nhận gắn màn, Edge riêng và kiểm tra DOM/vị trí. **196 tests; GUI thật đạt trên màn phụ DISPLAY2; router API 3/3 thử riêng**, chưa toàn luồng câu tự nhiên. Chưa lưu mặc định vào dữ liệu thật; chọn bằng /display. [Hướng dẫn](YOUTUBE_DISPLAY.md), [báo cáo](reports/tests/2026-10-24-STELLA-027.md).

STELLA-026 đã thêm [đề xuất trích xuất KG có duyệt](MEMORY_EXTRACTION.md), opt-in --extract-memory cho Groq: sở thích âm nhạc và màn mặc định; scope tạm thời không lưu dài hạn. Schema 2 giữ câu nguồn. **179 kiểm thử ngoại tuyến đạt; vòng API cuối 5/5 câu mẫu**, vòng đầu 2/5 và lỗi được ghi trong [báo cáo](reports/tests/2026-10-24-STELLA-026.md). Chưa KG tự do, giọng nói hoặc YouTube/màn phụ thật.

STELLA-025 có [bộ nhớ quan hệ SQLite](MEMORY.md) tùy chọn --memory trong terminal và CLI ngoại tuyến. Lưu/xem/sửa/quên, nguồn/thời gian, chỉ truy xuất giá trị đang hiệu lực. **164/164 kiểm thử ngoại tuyến đạt**; chưa thử chất lượng hồi tưởng với API thật. Graph mới là người dùng–thuộc tính–giá trị, chưa có tự trích xuất/embedding/sự kiện nhiều bước.

Groq app-tools dùng bộ điều phối LLM có JSON quyết định, thay lớp nhận diện câu cố định. Python giữ tác vụ, kiểm tra ID và xác nhận; đây là phiên bản đầu, chất lượng hiểu ý còn cần đánh giá.

| Khả năng | Bằng chứng | Giới hạn |
|---|---|---|
| Cấu hình và chọn provider | Kiểm thử đạt; Groq/Gemini từng gọi thật | Không tự fallback |
| Gemini hội thoại | Đã thử API | Từng có 503/504/429 |
| Groq hội thoại/JSON | Đã thử API | Chịu hạn mức token; không bảo đảm luôn khả dụng |
| Notepad local | Người dùng từng xác nhận mở | Đường local cũ đi trước LLM |
| Danh mục Windows | Từng đọc thật 178 mục | Chỉ nguồn Get-StartApps |
| Launcher theo ID | Từng gửi yêu cầu Windows thật | Chưa tự quan sát cửa sổ |
| LLM hiểu ý có cấu trúc (STELLA-016) | Thử 16 yêu cầu; vòng 2 đạt 6/7 | Có câu mục đích nghe nhạc bị hiểu sai; không coi là chất lượng tổng quát |
| AppTask và chọn ứng viên | Kiểm thử controller đạt; chọn mô tả/thứ tự đã thử model thật với task giả | Chưa nghiệm thu mở Cốc Cốc thật qua bộ điều phối mới |
| Cổng quyền terminal STELLA-023 | Kiểm thử đạt | Apps/Notepad, hạn 120 giây, một AI/tìm/mở, /task và /stop; chưa có quyền tổng quát hoặc OS sandbox |
| Xác nhận ngoài LLM | Kiểm thử đạt | Gắn yêu cầu, hạn 30 giây, dùng một lần; chưa nối microphone |
| Quan sát cửa sổ | Có cho Edge/YouTube STELLA-027 | Các app khác vẫn launch_requested, chưa observer tổng quát |
| Bộ nhớ terminal SQLite | STELLA-025, kiểm thử đọc qua tiến trình khác | Ghi chủ động, FTS; chưa trích xuất LLM hoặc hồi tưởng ngữ nghĩa |
| Âm thanh, GUI, Web | Có mã ban đầu | Chưa nghiệm thu toàn luồng |

## Bằng chứng mới nhất

- [STELLA-027](reports/tests/2026-10-24-STELLA-027.md): YouTube/màn phụ kiểm tra thật; chưa observer mọi ứng dụng, chưa phát nhạc/voice.

- [STELLA-026](reports/tests/2026-10-24-STELLA-026.md): nguồn do Python gắn, mọi ghi/quên tự nhiên cần duyệt; không ghi sở thích giả vào dữ liệu thật.

- [STELLA-025: 164 kiểm thử](reports/tests/2026-10-24-STELLA-025.md), không gọi API/mở app thật. [Quyết định bộ nhớ và trải nghiệm](decisions/0004-personal-memory.md).

- STELLA-017 chỉ cập nhật tài liệu định hướng/roadmap; không đổi mã hoặc chạy lại kiểm thử Python. [Kiểm tra tài liệu](reports/tests/2026-10-23-STELLA-017-docs.md).

- **147/147 kiểm thử ngoại tuyến đạt**, Python 3.10.11. [Báo cáo STELLA-024](reports/tests/2026-10-23-STELLA-024.md).
- STELLA-024: OKE được nhận; qwen dùng JSON Schema strict. 9 yêu cầu API trong 3 vòng lofi/Edge/Zalo với danh mục thật và launcher giả. Vòng cuối đúng Edge/Zalo và xác nhận OKE; chưa mở app thật. Hai vòng đầu còn sai ý/ngữ cảnh, không coi JSON đúng là hiểu đúng.
- Phát nhạc lofi vẫn chưa hỗ trợ; bản sửa này chưa thêm kỹ năng phát nhạc.
- Thay các bài buộc mẫu câu/vòng gọi cũ bằng kiểm thử hợp đồng/trạng thái; số bài giảm từ 132 không được hiểu là mất quyền kiểm tra executor/xác nhận.
- Hai vòng model (7 + 7 yêu cầu) và hai kiểm tra riêng, tổng 16. Vòng 2 đạt 6/7; parser sau đó được cho phép bỏ trường tùy chọn. Không mở app hoặc đọc danh mục Windows thật trong bước STELLA-016.
- Các phép thử launcher/danh mục và log người dùng trước đây thuộc những phiên bản được ghi riêng; không coi là nghiệm thu bộ điều phối mới.

## Hướng đi và việc tiếp theo

Đã cập nhật [định hướng](DEVELOPMENT_DIRECTION.md): trợ lý Windows nhận lệnh bằng giọng nói, quan sát màn hình, thực hiện theo tác vụ và mở rộng qua graph kỹ năng. Đây là kiến trúc đích, chưa được tích hợp.

Ưu tiên hiện tại: người dùng chọn màn mặc định và thử toàn luồng YouTube → giọng nói và trí nhớ qua khởi động lại. Bộ nhớ/extractor và YouTube đã có bản đầu. Giữ cổng quyền, hoàn thiện quyền/nhật ký theo phạm vi mở rộng. Graph kỹ năng/script sau. [Thứ tự và phụ thuộc](ROADMAP.md).

Đã có ExecutionTask/TaskManager tách khỏi AppTask giữ ứng viên. Groq app-tools và Notepad terminal đi qua cổng quyền; STELLA-003 mới hoàn thành phần đầu [STELLA-023](TASK_MANAGER.md), còn quyền nhiều bước/tài nguyên, token budget và dừng toàn cục. Microphone/TTS đã tích hợp tùy chọn; chưa nhìn màn hình tùy ý, graph kỹ năng hoặc tạo/chạy script mới.

## Giới hạn đang áp dụng

Một yêu cầu điều phối/lượt trong Groq app-tools, thêm tối đa một request trích xuất nếu bật --extract-memory. Model không tự xác nhận. Mở tối đa một app/lượt; ID phải thuộc task hiện tại và hỏi xác nhận. --secondary-apps/--youtube-tools bật adapter YouTube và Spotify đã cài, chọn màn và kiểm chứng cửa sổ. Chưa shell/phát nhạc hoặc URL tùy ý.

Không tự retry HTTP hoặc đổi dịch vụ. Lịch sử tối đa 10 cặp hỏi/đáp và task nằm trong RAM. Chưa có ngân sách token toàn phiên, nhật ký tác vụ bền hoặc quyền tác vụ tổng quát. Bộ lọc mẫu báo mở trong hội thoại không chứng minh mọi lời model đều đúng.

Chi tiết: [kiến trúc](ARCHITECTURE.md), [điều phối LLM](LLM_CONTROLLER.md), [roadmap](ROADMAP.md), [changelog](CHANGELOG.md).
