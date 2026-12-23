# Kiến trúc Stella

Ngày cập nhật: 24/10/2026. Phạm vi: mô tả mã hiện có; phân biệt luồng đã thử với kiến trúc đích chưa hoàn thiện.

STELLA-025: trước nhánh local/model, terminal xử lý /memory khi bật --memory. [MemoryStore](../core_brain/memory_store.py) lưu graph thuộc tính trong SQLite; read context → adapter gửi dữ liệu ở request hiện tại; set/forget → clear RAM/cancel task cũ. Không nối bộ nhớ vào quyền executor. [Thiết kế và giới hạn](MEMORY.md), [ADR-0004](decisions/0004-personal-memory.md).

## 1. Mục tiêu

STELLA-036: MemoryStore.context đóng gói tối đa 6.000 ký tự JSON bằng cách chọn nguyên mục; `/memory recall` dùng cùng hàm để preview không API. `tools_setup/check_memory.py` kiểm tra lưu/sửa/quên qua tiến trình riêng và SQLite tạm; không tải bộ nhớ thật hoặc phục hồi quyền tác vụ. [Hướng dẫn](MEMORY_ACCEPTANCE.md).

STELLA-035 thêm adapter VoiceConfirmation ngoài LLM, chỉ nối vào InstalledYouTubeTool/InstalledSpotifyTool khi opt-in. Tool tạo request gắn app/màn → đọc thao tác/mã → người dùng nhập /voice → thu/VAD/STT → khớp mã → submit đúng request → kiểm tra task → executor. TTS đồng bộ kết thúc trước mic, kiểm tra hết hạn ở các ranh giới; lỗi không retry. Mã không xác thực danh tính người nói. [Chi tiết](VOICE_CONFIRMATION.md).

STELLA-034: `--secondary-apps` (alias `--youtube-tools`) đăng ký thêm Spotify. Sau LLM và tra danh mục, controller chuyển đúng ID sang adapter; task cũ đóng trước task `managed_app` chỉ có `open_managed_app`. Bộ nhận diện chung lấy AUMID từ cửa sổ, hoặc tiến trình nếu cửa sổ không có; chuyển/đo màn bằng Win32. Câu xác nhận rời bị chặn ở terminal và controller. [Phạm vi, bằng chứng và giới hạn](SECONDARY_APPS.md).

STELLA-032: output adapter đọc riêng câu trả lời Stella khi --speak bật. WindowsSpeaker → JSON stdin → helper PowerShell ẩn WinRT → WAV RAM → PlaySync. Không nội suy text vào shell/SSML, không tạo lệnh từ audio. Worker đồng bộ giới hạn 45 giây, Ctrl+C ngắt; lỗi đọc không lặp lại hành động. [Thiết kế](SPOKEN_REPLIES.md).

STELLA-031 nối /voice (opt-in --voice, Groq): WindowsRecorder RawInputStream → WAV RAM → GroqTranscriber → duyệt transcript có hạn → đường xử lý chữ hiện tại. Không nhận lệnh / từ STT, không đổi quyền theo nguồn audio. Không chạy audio legacy main.py hoặc TTS. [Hướng dẫn](VOICE_INPUT.md).

STELLA-029: startup --youtube-tools dùng InstalledYouTubeTool thay backend Edge. AppsFolder mở đúng Start Menu ID, cửa sổ được nhận diện qua AppUserModelID và snapshot/foreground, rồi Win32 chuyển màn. Không DOM/CDP; không báo trang đã tải. [Hướng dẫn](INSTALLED_YOUTUBE.md). Mô tả Edge STELLA-027 bên dưới là đường cũ còn trong mã.

STELLA-027 thêm displays.py (Win32) và youtube_tool.py (Edge CDP). --youtube-tools cho chọn màn và router open_youtube. Task lập quyết định đóng trước khi chuyển sang task youtube chỉ có open_youtube; xác nhận gắn URL/màn. Backend chỉ điều hướng trang chủ, đặt cửa sổ thuộc PID riêng và đọc DOM cố định. [Thiết kế](YOUTUBE_DISPLAY.md).

STELLA-026 thêm MemoryExtractor trước request chat khi bật --extract-memory cho Groq. Luồng: lời người dùng → JSON đề xuất → Python kiểm tra → duyệt có hạn → MemoryStore schema 2. none/temporary tiếp tục chat với câu gốc, không lưu. Ghi nhớ và thao tác app không chạy cùng lượt. [Hợp đồng và giới hạn](MEMORY_EXTRACTION.md).

Trợ lý cá nhân hiểu yêu cầu tiếng Việt, dùng công cụ trên Windows và báo kết quả dựa trên trạng thái thực thi. AI chọn cách làm; Python kiểm tra tham số, quản lý quyền của lượt và thực hiện thao tác.

Đường chạy phát triển hiện tại là [chat_terminal.py](../chat_terminal.py). Chưa coi [main.py](../main.py) và luồng âm thanh/giao diện là sản phẩm đã nghiệm thu.

Kiến trúc đích đã cập nhật ở [DEVELOPMENT_DIRECTION.md](DEVELOPMENT_DIRECTION.md), [ADR-0003](decisions/0003-voice-visual-task-agent.md). Các sơ đồ/thành phần hiện tại dưới đây vẫn mô tả mã đã có, không hàm ý đã tích hợp giọng nói, thị giác hoặc graph kỹ năng.

## 2. Sơ đồ đường chạy chính

```mermaid
flowchart TD
    U["Người dùng nhập trong terminal"] --> T["chat_terminal.py"]
    T --> L{"Lệnh Notepad cố định?"}
    L -->|Có| NT["TaskManager: local_notepad"]
    NT --> N["local_commands.py: gọi notepad.exe"]
    L -->|Không| P{"Chế độ đang chọn"}
    P -->|Gemini| G["TextChat"]
    P -->|Groq thường| Q["GroqTextChat"]
    P -->|Groq + app-tools| A["GroqAgentChat"]
    G --> API["Dịch vụ AI đã chọn"]
    Q --> API
    A --> API
    API -->|JSON app-tools| D["AppDecision + AppTask validation"]
    D --> GATE["TaskManager: scope / deadline / budget"]
    GATE --> S["AppToolSession"]
    S --> F["AppCatalog: tìm tên và ID"]
    S --> R["AppLauncher: tra lại ID"]
    R --> C{"Người dùng xác nhận?"}
    C -->|Không| X["cancelled"]
    C -->|Có| LIVE["TaskManager: approved target / active"]
    LIVE --> W["Windows Explorer / AppsFolder"]
    W --> O["launch_requested; chưa kiểm tra cửa sổ"]
    F --> TASK["AppTask for next user turn"]
    X --> RESULT["Python factual reply"]
    O --> RESULT
```

Lệnh Notepad cố định đi trước AI, không tiêu hao API và chưa được đưa vào lịch sử của model; nay phải qua policy local_notepad của TaskManager. Groq app-tools tạo ExecutionTask, kiểm tra hạn/số lượt và target được xác nhận; launcher nhận callback kiểm tra hiệu lực sau tra danh mục, ngay trước Popen. [Cổng quyền terminal](TASK_MANAGER.md). Chỉ chế độ Groq có --app-tools mới có vòng tìm/mở ứng dụng qua model.

## 3. Thành phần và trách nhiệm

| Thành phần | Trách nhiệm hiện tại |
|---|---|
| [config.py](../config.py) | Đọc .env và cấu hình toàn cục; kiểm tra FORCE_CPU, CPU_AFFINITY |
| [chat_terminal.py](../chat_terminal.py) | Chọn nhà cung cấp, nhận câu nhập, bắt lỗi, hỏi xác nhận và kết thúc phiên |
| [text_chat.py](../core_brain/text_chat.py) | Hội thoại Gemini, chỉ ghi lịch sử khi nhận được văn bản |
| [groq_text_chat.py](../core_brain/groq_text_chat.py) | Yêu cầu HTTP Groq và lịch sử hội thoại thông thường |
| [groq_agent_chat.py](../core_brain/groq_agent_chat.py) | Một quyết định LLM/lượt; Python điều phối tìm/mở, giữ task và trả trạng thái từ executor |
| [task_manager.py](../core_brain/task_manager.py) | ExecutionTask và cổng quyền terminal: source/scope/target, hạn/bộ đếm, đóng quyền và /stop |
| [app_decision.py](../core_brain/app_decision.py) | Kiểm tra AppDecision và AppTask, không nhận diện mẫu câu |
| [confirmation.py](../core_brain/confirmation.py) | Yêu cầu xác nhận gắn action/target/ID, hạn 30 giây, dùng một lần; không phụ thuộc input hoặc STT |
| [app_tools.py](../core_brain/app_tools.py) | Schema công cụ, kiểm tra đối số, quyền ID trong lượt, giới hạn đề nghị mở |
| [app_catalog.py](../core_brain/app_catalog.py) | Đọc Get-StartApps, chuẩn hóa tìm kiếm, tạo ID nội bộ |
| [app_launcher.py](../core_brain/app_launcher.py) | Tra lại ID từ danh mục hiện tại và gửi yêu cầu mở qua Windows |
| [local_commands.py](../core_brain/local_commands.py) | Xử lý các câu Notepad cố định trước khi gọi AI |
| tools_setup/ | Các chương trình thử độc lập: kết nối API, tìm app, mở app và báo cáo model |
| tests/ | Kiểm thử ngoại tuyến với HTTP, danh mục và khởi chạy được mô phỏng |

## 4. Bộ điều phối LLM (STELLA-016)

Câu người dùng + AppTask hiện tại → một quyết định JSON từ LLM → kiểm tra AppDecision → Python tìm/hỏi rõ/xác nhận/mở.

LLM phân loại chat, find_app, open_app, clarify, cancel, unsupported. Python sở hữu ID tác vụ và danh sách ứng viên; lựa chọn phải thuộc đúng tác vụ. App được chọn phải được tìm lại và kiểm tra danh tính trước callback xác nhận. Quyết định hợp lệ không tự duyệt thực thi.

Không còn mẫu câu nhận diện ý định trong controller. Vòng tool calling nhiều yêu cầu trước đây được thay bằng một yêu cầu model/lượt, tối đa một truy vấn và một lần đề nghị mở. Không gọi model sau thao tác. Sai JSON hoặc lỗi HTTP không thực thi. Chi tiết hợp đồng và giới hạn: [LLM_CONTROLLER.md](LLM_CONTROLLER.md), [ADR-0002](decisions/0002-llm-controller.md).

## 5. Dữ liệu và cấu hình

- .env: key và lựa chọn dịch vụ/model. Không đưa key vào mã, tài liệu, lịch sử chat hoặc đầu ra lỗi.
- Biến môi trường hệ điều hành ưu tiên hơn .env; --provider ưu tiên hơn CHAT_PROVIDER.
- Chat và controller hiện giữ tối đa 10 cặp hỏi/đáp. Controller còn giữ một AppTask với ID/mục tiêu/truy vấn/ứng viên liên quan trong RAM; không lưu trace tool-calling cũ ở đường mới.
- Lịch sử terminal chỉ nằm trong RAM. Người dùng kết thúc phiên thì lần chạy mới không khôi phục lịch sử đó.
- AppCatalog đọc Start Menu theo tài khoản Windows đang chạy; ID nội bộ được tạo từ Windows AppID. Danh mục không được lưu xuống ổ đĩa trong luồng hiện tại.
- Controller gửi AppTask hiện tại (chỉ ID/tên liên quan, tối đa 5) cùng lịch sử hỏi/đáp và câu mới đến Groq; không gửi Windows AppID gốc hoặc toàn bộ danh mục. Kết quả tìm mới được Python lưu để diễn giải ở lượt kế tiếp.
- Mọi câu không phải lệnh terminal/local được đưa LLM diễn giải. Không còn nhận diện ý định qua mẫu câu trong controller. Quyền xác nhận vẫn thuộc ConfirmationManager/adapter, không thuộc quyết định LLM.
- Báo cáo Markdown mới của probe_models.py có tên riêng theo từng lượt ở docs/reports/models/; JSON tương ứng ở data/runtime/model_probes/. MODEL_TEST_REPORT.md là trang dẫn đến báo cáo. Tệp đầu ra đã tồn tại bị từ chối khi bắt đầu lượt mới.
- MemoryManager có JSON/Chroma trong luồng main.py cũ, chưa được nối vào terminal đang nghiệm thu.

## 6. Ranh giới quyền

| Đầu vào/quyết định | Cách kiểm soát |
|---|---|
| Câu người dùng nói | AI hiểu ý; trường hợp mở qua agent còn cần người dùng kiểm tra tên app |
| Tên truy vấn | Chỉ so khớp trong Python; không chèn vào PowerShell |
| Lệnh khám phá Windows | Chuỗi PowerShell cố định; không nhận mã lệnh từ model |
| ID ứng dụng | Kiểm tra định dạng và tra danh mục hiện tại; không nhận đường dẫn hoặc lệnh thay thế |
| Công cụ được gọi | LLM trả quyết định đã kiểm tra; Python chỉ dùng find_apps/open_app, không nhận tool_calls từ model |
| Sự đồng ý | Được terminal nhận trực tiếp; model không tự cấp quyền |
| Kết quả thành công | launch_requested chỉ là đã gửi yêu cầu, không đồng nghĩa có cửa sổ; lệnh mở rõ hoặc lựa chọn đã nhận diện luôn lấy trạng thái từ session dù model chỉ trả chữ. Bộ lọc một số mẫu báo mở trong chat tự do là lớp bổ sung, chưa kiểm chứng mọi cách diễn đạt |
| API lỗi sau thao tác | Không che giấu thao tác đã diễn ra hoặc tự phát lại |

Cơ chế này chưa phải sandbox hệ điều hành hoàn chỉnh. Danh mục Start Menu có thể có tiện ích hệ thống; chưa có phân loại mức nhạy cảm từng ứng dụng. Vì vậy không bỏ xác nhận trước khi xây cơ chế quyền tác vụ đầy đủ hơn. App ID và prompt không tự chứng minh model đã chọn đúng mục tiêu.

Các giới hạn trên áp dụng cho đường terminal/app-tools, không mặc nhiên áp dụng cho SystemTools trong luồng main.py cũ. Luồng cũ có mã mở URL, Discord và công cụ khác, cần rà soát riêng trước khi đưa vào sử dụng.

## 7. Lỗi, tài nguyên và khả năng quan sát

- Gemini terminal: timeout 30 giây/yêu cầu, tối đa 3 lần gọi khi gặp 503. 429 không được tự retry.
- Groq: timeout 30 giây/yêu cầu, không tự retry. App-tools STELLA-016 dùng một lượt API cho mỗi câu người dùng rồi điều phối trong Python.
- Groq hiện giới hạn đầu ra ở 512 token/lượt gọi; câu dài có thể bị cắt.
- Chưa có kiểm tra cửa sổ tự động, nhật ký tác vụ lưu bền hoặc bộ giới hạn chi phí toàn phiên.
- HardwareGuard có mã kiểm tra CPU/RAM/GPU trong luồng âm thanh, chưa nghiệm thu trên phần cứng mục tiêu và không áp dụng như một giới hạn cứng toàn máy.
- Chưa có cam kết độ trễ, RAM, VRAM hay FPS.

## 8. Mã có sẵn nhưng chưa nghiệm thu toàn luồng

| Nhóm | Trạng thái |
|---|---|
| Whisper, wake word, VAD | Có mã, chưa xác nhận microphone thực tế |
| VieNeu TTS, HardwareGuard | Có mã, chưa có nghiệm thu giọng mẫu và tài nguyên |
| Playwright WebBrain | Có adapter CDP, chưa xác nhận luồng web đăng nhập/thực thi |
| JSON/Chroma, persona | Có mã và mẫu cấu hình; chưa nối/kiểm thử lưu nhớ trong terminal |
| PyQt6 và main.py | Có mã ghép nối ban đầu, chưa nghiệm thu end-to-end |
| Điều khiển nhạc/Discord | Có mã nháp trong SystemTools; chưa được cấp cho agent terminal |

Các bước phát triển tiếp theo và bằng chứng nghiệm thu được quản lý trong [PROJECT_MANAGEMENT.md](PROJECT_MANAGEMENT.md).


Trạng thái đang nghiệm thu: [STATUS.md](STATUS.md). Thứ tự công việc: [ROADMAP.md](ROADMAP.md). Quyết định và lịch sử: [ADR-0001](decisions/0001-app-tools-execution.md), [baseline](history/2026-10-23-baseline.md).
