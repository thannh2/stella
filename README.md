# Stella — Task-Scoped Windows AI Assistant

**Stella** là trợ lý AI cá nhân trên Windows hỗ trợ hội thoại tiếng Việt bằng chữ và giọng nói, điều phối mở ứng dụng trên màn hình làm việc với cơ chế kiểm soát quyền thực thi độc lập ngoài LLM và bộ nhớ quan hệ cục bộ trên SQLite.

## Điểm nhấn kiến trúc

- **Tách biệt hiểu ý định và quyền thực thi (`core_brain/`):**
  - LLM chỉ trả quyết định JSON có cấu trúc (`AppDecision`); không trực tiếp gọi công cụ thực thi.
  - `TaskManager` quản lý vòng đời tác vụ (`ExecutionTask`), phạm vi màn hình (ưu tiên màn hình phụ mặc định), thời hạn và ngân sách bước mỗi lượt.
  - `ConfirmationManager` quản lý yêu cầu xác nhận dùng một lần có thời hạn (30 giây), chống kích hoạt từ câu đồng ý rời ngoài ngữ cảnh.
- **Xác minh cửa sổ ứng dụng thực tế trên Windows (`installed_youtube.py`, `displays.py`):**
  - Mở ứng dụng đã cài (YouTube, Spotify) từ Start Menu (`AppsFolder`), đối chiếu chính xác danh tính cửa sổ/tiến trình qua Windows **AppUserModelID (AUMID)** và điều phối vị trí cửa sổ trên màn hình bằng Win32 API (DPI-aware).
- **Bộ nhớ cá nhân quan hệ có truy vết nguồn (`memory_store.py`, `memory_extraction.py`):**
  - Lưu trữ cục bộ trên **SQLite + FTS5** theo mô hình đồ thị thuộc tính có lịch sử hiệu lực (`superseded_at`) và bằng chứng câu nguồn (`evidence`).
  - Hỗ trợ đề xuất trích xuất/cập nhật/quên bằng LLM có bước người dùng duyệt trước khi ghi, phân biệt nhu cầu tạm thời trong lượt (`this_turn`) với sở thích lâu dài (`long_term`).
- **Tích hợp âm thanh tùy chọn (`core_audio/`):**
  - Thu âm chủ động trong RAM, lọc tiếng nói bằng WebRTC VAD + RMS/DC gate, chuyển văn bản qua Whisper API có kiểm tra chỉ số tin cậy segment.
  - Phản hồi giọng đọc tiếng Việt cài sẵn trên Windows (`vi-VN`) và xác nhận thao tác bằng giọng nói kèm mã thách thức theo từng yêu cầu (`VoiceConfirmation`).

## Cấu trúc thư mục

```text
stella/
├── chat_terminal.py       # Điểm chạy chính của luồng trợ lý terminal đang phát triển
├── config.py              # Cấu hình môi trường (.env) và tham số hệ thống
├── core_brain/            # Điều phối LLM, TaskManager, Confirmation, Memory SQLite, Win32/AUMID
├── core_audio/            # Thu âm VAD, STT adapter, Windows TTS, xác nhận giọng nói
├── tools_setup/           # CLI kiểm tra kết nối API, danh mục ứng dụng, bộ nhớ và model probe
├── tests/                 # Bộ 278 bài kiểm thử tự động (chạy ngoại tuyến, không tốn quota API)
└── docs/                  # Tài liệu kiến trúc, ADR, trạng thái hiện tại, lịch sử và báo cáo test
```

## Cài đặt & Chạy nhanh

1. Tạo môi trường ảo Python (khuyến nghị Python 3.10/3.11 trên Windows) và cài đặt thư viện:

```bat
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt
```

2. Tạo tệp `.env` từ `.env.example` và điền `GROQ_API_KEY` hoặc `GEMINI_API_KEY`:

```bat
copy .env.example .env
```

3. Khởi động phiên hội thoại:

```bat
:: Hội thoại cơ bản với Gemini hoặc Groq
.venv\Scripts\python.exe -B chat_terminal.py --provider groq

:: Bật điều phối ứng dụng màn hình phụ, bộ nhớ SQLite và giọng nói tùy chọn
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --secondary-apps --extract-memory --voice --speak
```

## Kiểm thử tự động

Toàn bộ bộ kiểm thử đơn vị và hợp đồng trạng thái chạy ngoại tuyến (mock HTTP/OS boundary):

```bat
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

## Tài liệu chi tiết

- [Tổng quan tài liệu dự án](docs/README.md)
- [Trạng thái & bằng chứng nghiệm thu hiện tại](docs/STATUS.md)
- [Kiến trúc hệ thống & ranh giới quyền](docs/ARCHITECTURE.md)
- [Định hướng phát triển](docs/DEVELOPMENT_DIRECTION.md)
- [Lộ trình công việc](docs/ROADMAP.md)
