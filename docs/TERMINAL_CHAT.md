# Stella — hội thoại bằng chữ với Gemini hoặc Groq

Bước này giữ hội thoại trong RAM. Đã hỗ trợ mở Notepad trực tiếp trên Windows. Có chế độ [Groq app-tools](APP_TOOLS.md) để tìm/mở app với xác nhận. Bật `--memory` để dùng [bộ nhớ SQLite](MEMORY.md) lưu chủ động qua phiên. Chưa nối Web, microphone hoặc giọng nói vào terminal.

## Chọn dịch vụ trong CMD

YouTube/màn phụ: `--provider groq --youtube-tools`, /displays → /display <số> → “mở YouTube”. Cờ tự bật app-tools và bộ nhớ, chưa tự bật extractor. [Hướng dẫn](YOUTUBE_DISPLAY.md).

Chạy tại D:\Project\stella:

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider groq
```

Hoặc dùng Gemini:

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider gemini
```

Tham số --provider được ưu tiên hơn CHAT_PROVIDER trong .env. Nếu không chỉ định cả hai, chương trình dùng Gemini như trước.

Các cấu hình tương ứng trong .env:

```dotenv
CHAT_PROVIDER=groq
GROQ_API_KEY=điền_key_Groq_đầy_đủ
GROQ_MODEL=qwen/qwen3.8-27b
GEMINI_API_KEY=điền_key_Gemini_nếu_dùng
GEMINI_MODEL=gemini-3.5-flash
```

Đây là mẫu, không ghi đè .env hiện có. Chỉ cần key của dịch vụ đang chọn. Qwen 3.8 27B trên Groq hiện là model Preview; khả năng cung cấp có thể thay đổi.

Biến môi trường đã đặt bằng set trong CMD được ưu tiên hơn .env. Muốn xóa giá trị ghi đè cho model Gemini:

```bat
set GEMINI_MODEL=
```

Chương trình in nhà cung cấp và model thực tế khi bắt đầu.

## Dùng hội thoại

Tại dòng Bạn:, nhập:
1. Tên dự án của tôi là Stella.
2. Tên dự án tôi vừa nói là gì?
3. /quit để thoát về CMD.

Chỉ chạy lệnh CMD khi thấy D:\Project\stella>, không nhập lệnh CMD vào dòng Bạn:.

Mỗi phiên giữ tối đa 10 cặp hỏi đáp thành công gần nhất. Lịch sử được gửi tới dịch vụ đang chọn làm ngữ cảnh. Mở lại chương trình bắt đầu phiên mới. Hai dịch vụ không tự chia sẻ hoặc chuyển lịch sử cho nhau.

Lượt lỗi hoặc câu trả lời rỗng không được thêm vào lịch sử. Gemini thử lại tối đa 3 lần gọi khi gặp 503; Groq không tự thử lại. Gặp 429 sẽ thông báo hạn mức, không tự thử lại hay tự đổi dịch vụ. Có thể gõ /quit để thoát và chủ động chọn dịch vụ khác.

Groq hiện giới hạn đầu ra mỗi lượt ở 512 token; câu trả lời dài có thể bị cắt. Mỗi yêu cầu có timeout 30 giây; Gemini có thử lại nên tổng thời gian chờ có thể dài hơn.

## Kiểm thử ngoại tuyến

```bat
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Các kiểm thử dùng phản hồi giả, không tiêu hao API.


## Điều khiển tác vụ

/task xem trạng thái và số lượt AI/tìm/mở gần nhất. /stop hủy quyền hiện tại và ngữ cảnh chọn app, không gọi model. Ctrl+C hoặc /quit đóng phiên. /stop được xử lý ở dòng Bạn:, chưa phải hotkey ngắt nền và không đóng app đã mở. [Task Manager](TASK_MANAGER.md).

## Lệnh mở Notepad trên máy

Ở dòng Bạn:, gõ mở notepad. Các cách viết mo notepad hoặc open notepad cũng được hỗ trợ, không phân biệt hoa thường hay khoảng trắng thừa.

Chương trình nhận diện đúng toàn bộ câu lệnh và gọi notepad.exe trực tiếp, không gửi câu lệnh đó tới Gemini/Groq và không dùng shell. Câu nhắc tới Notepad nhưng không khớp đúng lệnh vẫn là hội thoại thông thường.

Thông báo “Đã gửi yêu cầu mở Notepad” xác nhận yêu cầu khởi chạy đã được gửi; hãy kiểm tra cửa sổ ứng dụng. Nếu khởi chạy lỗi, terminal báo lỗi và không chuyển câu lệnh sang AI.

Lệnh local không được đưa vào lịch sử trò chuyện của model trong bước này. Khởi động terminal vẫn dùng cấu hình dịch vụ đã chọn như trước.

Sau khi cập nhật mã, gõ /quit trong phiên cũ rồi chạy lại chat_terminal.py để nhận thay đổi.


Xem tổng quan tại [README.md](README.md), [ARCHITECTURE.md](ARCHITECTURE.md) và tiến độ tại [PROJECT_MANAGEMENT.md](PROJECT_MANAGEMENT.md).
