# Stella — cấu hình

Cập nhật: 23/10/2026. Cấu hình hiện dùng cho terminal Gemini/Groq và các module dự kiến. Trạng thái tích hợp xem [ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Thứ tự ưu tiên

1. --provider trên dòng lệnh chọn dịch vụ cho phiên, ưu tiên hơn CHAT_PROVIDER.
2. Biến môi trường đã đặt trong CMD/Windows ưu tiên hơn cùng biến trong .env.
3. .env nằm cạnh config.py, không nằm trong docs/.
4. Nếu không có giá trị, dùng mặc định của mã.

load_settings() đọc .env nếu đã cài python-dotenv. Trong môi trường chạy hiện tại đã có thư viện này. Nếu thiếu nó, hàm chỉ dùng biến môi trường và mặc định.

## 2. Các biến terminal

| Biến/cờ | Ý nghĩa | Mặc định/ghi chú |
|---|---|---|
| CHAT_PROVIDER | gemini hoặc groq | Mặc định gemini; terminal đọc sau khi nạp .env |
| --provider | Chọn dịch vụ cho một phiên | Ưu tiên hơn CHAT_PROVIDER |
| --app-tools | Bật tìm/mở app qua model | Chỉ Groq; mặc định tắt |
| GEMINI_API_KEY | Key Gemini | Chỉ cần khi chọn Gemini |
| GEMINI_MODEL | Model Gemini | config.py còn fallback gemini-2.5-flash; mẫu .env.example dùng gemini-3.5-flash |
| GROQ_API_KEY | Key Groq đầy đủ | Không chỉ tiền tố gsk |
| GROQ_MODEL | Model Groq | qwen/qwen3.8-27b trong mã hiện tại; đã thử, không bảo đảm luôn khả dụng |

Các giá trị model trên mô tả mã và các lần thử của dự án, không phải cam kết chính sách nhà cung cấp. Nên điền model đã xác nhận trong .env; kiểm tra model thực tế ở dòng khởi động.

.env.example là mẫu không có bí mật. Không sao chép đè .env đang chứa key. Không gửi key vào chat hoặc đưa vào tài liệu.

Ví dụ chạy từ gốc dự án:

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --app-tools
```

Xóa một giá trị model đã đặt trong CMD để dùng lại .env:

```bat
set GEMINI_MODEL=
```

Thoát chatbot bằng /quit trước khi chạy các lệnh CMD này.

## 3. Phần cứng và âm thanh

| Biến | Ý nghĩa | Giá trị ban đầu |
|---|---|---|
| FORCE_CPU | 1: ép CPU; 0: cho phép chọn CPU/GPU theo guard | 1 |
| CPU_AFFINITY | ID bộ xử lý logic được phép dùng | Trống: Windows tự phân lịch |
| WAKE_MODEL | Đường dẫn model wake word ONNX tùy chọn | Trống: dùng nút nghe/Alt+Space trong luồng âm thanh |

FORCE_CPU chỉ chấp nhận 1 hoặc 0, có bỏ khoảng trắng hai đầu; giá trị sai báo lỗi. CPU_AFFINITY nhận số nguyên không âm, không trùng, ngăn cách bằng dấu phẩy. Không suy ra E-core từ số thứ tự nhân vật lý. Bộ đọc cấu hình không chứng minh CPU ID có sẵn hoặc là E-core; Windows kiểm tra khi áp dụng affinity.

Các biến này phục vụ mã phần cứng/âm thanh, không biến API cloud thành model chạy CPU trên máy và không phải giới hạn cứng toàn hệ thống. Luồng âm thanh chưa nghiệm thu.

Các tham số còn đặt trong config.py:
- Whisper base, CPU INT8, cấu hình 8 luồng.
- Thu âm 16 kHz; ngắt sau 0,8 giây im lặng; tối đa 30 giây/lượt.
- Chọn GPU khi VRAM trống ít nhất 2500 MB, VRAM đang dùng không quá 5500 MB, utilization không quá 75%.
- Kiểm tra trước STT/TTS: CPU hệ thống không quá 40%, RAM cây tiến trình dưới 3000 MB.
- TTS timeout 180 giây.
- Các ngưỡng này và cpu_threads hiện chưa đọc từ .env.

## 4. Web và Discord: cấu hình đã có nhưng chưa nghiệm thu

| Biến | Vai trò |
|---|---|
| WEB_URL | Trang model dùng cho WebBrain |
| WEB_INPUT_SELECTOR | CSS selector ô nhập |
| WEB_ANSWER_SELECTOR | CSS selector câu trả lời |
| WEB_STOP_SELECTOR | CSS selector nút dừng sinh |
| DISCORD_CHANNEL_URL | Kênh Discord nhận lệnh trong SystemTools |

CDP mặc định: http://127.0.0.1:9222. Không cần các biến này cho hội thoại terminal hoặc app-tools hiện tại. Selector phụ thuộc giao diện trang và có thể thay đổi.

## 5. Đường dẫn và kiểm tra

Dữ liệu: data/ bên cạnh config.py, không phụ thuộc thư mục chạy lệnh. .env và mã ở gốc; hướng dẫn Markdown ở docs/.

Chạy kiểm thử riêng cấu hình từ gốc:

```bat
.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_config.py -v
```

Kiểm thử cấu hình không gọi API, mở microphone, tải model hoặc khởi tạo GPU. Xem cách sử dụng ở [TERMINAL_CHAT.md](TERMINAL_CHAT.md) và [APP_TOOLS.md](APP_TOOLS.md).
