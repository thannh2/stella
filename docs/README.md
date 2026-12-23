# Tài liệu dự án Stella

Cập nhật: 24/10/2026. Thư mục dự án: D:\Project\stella.

Stella hiện có hội thoại terminal qua Gemini/Groq, bộ nhớ quan hệ SQLite và đề xuất trích xuất có duyệt, thu giọng chủ động qua Groq và giọng đọc Windows. YouTube/Spotify đã có adapter mở và kiểm tra cửa sổ trên màn phụ. Chưa nghiệm thu toàn luồng giọng nói, chưa giọng mẫu/phát nhạc/tương tác UI tùy ý. Trạng thái và bằng chứng xem [STATUS.md](STATUS.md).

- [Bộ nhớ và cách dùng](MEMORY.md)
- [Nghiệm thu trí nhớ qua khởi động lại](MEMORY_ACCEPTANCE.md)
- [Xác nhận mở app bằng giọng nói](VOICE_CONFIRMATION.md)
- [YouTube và Spotify trên màn phụ](SECONDARY_APPS.md)
- [Im lặng, tiếng nền và giới hạn nhận người nói](VOICE_NOISE.md)
- [Giọng trả lời Windows](SPOKEN_REPLIES.md)
- [Nhập giọng nói chủ động](VOICE_INPUT.md)
- [Màn phụ mặc định và ngoại lệ màn chính](DISPLAY_POLICY.md)
- [App YouTube đã cài — đường mặc định hiện tại](INSTALLED_YOUTUBE.md)
- [Mở YouTube trên màn đã chọn](YOUTUBE_DISPLAY.md)
- [Trích xuất KG bằng LLM có duyệt](MEMORY_EXTRACTION.md)
- [Quyết định SQLite/graph và trải nghiệm màn phụ](decisions/0004-personal-memory.md)
- [Bài báo tham khảo và hướng nghiên cứu mở](RESEARCH_REFERENCES.md)

Hướng đích: nhận lệnh bằng giọng nói, quan sát màn hình và thực hiện trong phạm vi tác vụ; graph kỹ năng và script nháp phát triển sau. [Định hướng và tính khả thi](DEVELOPMENT_DIRECTION.md). Đây là kế hoạch, chưa phải khả năng đã tích hợp.

## Theo dõi phát triển

- [STATUS.md](STATUS.md): dự án đang làm được gì và bằng chứng mới nhất.
- [ROADMAP.md](ROADMAP.md): việc tiếp theo, ưu tiên và điều kiện hoàn thành.
- [CHANGELOG.md](CHANGELOG.md): các lần bàn giao, ghi mục mới phía trên.
- [Nhật ký baseline](history/2026-10-23-baseline.md): tổng hợp quá trình đã biết và mẫu cho bản ghi tiếp theo.
- [ADR-0001](decisions/0001-app-tools-execution.md): quyết định quyền thực thi và lý do.
- [Báo cáo kiểm thử](reports/tests/2026-10-23-baseline.md): bằng chứng một lần chạy, không bị thay bởi trạng thái mới.

Cấu trúc:

```text
docs/
├── README.md
├── STATUS.md
├── ROADMAP.md
├── CHANGELOG.md
├── ARCHITECTURE.md
├── PROJECT_MANAGEMENT.md
├── CONFIGURATION.md và các hướng dẫn sử dụng
├── MODEL_TEST_REPORT.md
├── history/
│   └── YYYY-MM-DD-ID-mo-ta.md
├── decisions/
│   └── NNNN-mo-ta.md
└── reports/
    ├── tests/
    │   └── YYYY-MM-DD-ID.md
    └── models/
        └── thoi-diem-ma-luot-model-probe.md
```

STATUS mô tả hiện tại; history, decisions và reports giữ bằng chứng cũ. Không tạo nhiều bản STATUS có nội dung khác nhau. Git sẽ theo dõi thay đổi từng dòng mã khi được thiết lập; hiện chưa có repository/commit của Stella.

## Đọc theo nhu cầu

| Tài liệu | Nội dung |
|---|---|
| [Hướng phát triển](DEVELOPMENT_DIRECTION.md) | Mục tiêu giọng nói/màn hình, tính khả thi, ranh giới tự lập và các mốc nghiệm thu |
| [Kiến trúc](ARCHITECTURE.md) | Thành phần, đường chạy chính, ranh giới quyền và giới hạn kỹ thuật |
| [Quản lý dự án](PROJECT_MANAGEMENT.md) | Tiến độ đã xác nhận, công việc tiếp theo, kiểm thử và quản lý thay đổi |
| [Cấu hình](CONFIGURATION.md) | .env, tham số, thứ tự ưu tiên và các giá trị mặc định |
| [Hội thoại terminal](TERMINAL_CHAT.md) | Chọn Gemini/Groq, giữ ngữ cảnh và chạy lệnh Notepad |
| [Khám phá ứng dụng](APP_DISCOVERY.md) | Tìm ứng dụng theo tên trong Start Menu |
| [Mở app bằng ID](APP_LAUNCH.md) | Tra lại ID và gửi yêu cầu khởi chạy Windows |
| [Xác nhận chữ và giọng nói](CONFIRMATION.md) | Vòng đời yêu cầu, câu xác nhận, hết hạn và điểm nối STT sau này |
| [Task Manager](TASK_MANAGER.md) | Quyền terminal, hạn 120 giây, bộ đếm, /task và /stop |
| [Bộ điều phối LLM](LLM_CONTROLLER.md) | JSON ý định, trạng thái tác vụ và ranh giới thực thi |
| [Groq gọi công cụ](APP_TOOLS.md) | Tìm/mở ứng dụng theo cách nói tự nhiên, xác nhận và giới hạn số bước |
| [Báo cáo thử model](MODEL_TEST_REPORT.md) | Kết quả của một đợt thử đã chạy; không phải cam kết độ ổn định hiện tại |

## Chạy nhanh

Các lệnh dưới đây chạy từ thư mục gốc dự án, không phải từ docs:

```bat
cd /d D:\Project\stella
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --app-tools
```

Nhập “Bật Spotify giúp mình”. Kiểm tra tên app ở câu hỏi xác nhận, nhập y để đồng ý hoặc n/Enter để hủy. Gõ /quit để về CMD. Lệnh Notepad cố định vẫn chạy trực tiếp như trước.

Kiểm thử ngoại tuyến:

```bat
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Không cần gọi API để chạy bộ kiểm thử. Thử model thật là công việc riêng, tiêu hao hạn mức và cần có mục tiêu kiểm tra cụ thể.
