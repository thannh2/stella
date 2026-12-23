# Stella — mở ứng dụng bằng ID

Tài liệu này hướng dẫn CLI mở app bằng ID. Module mở app cũng được dùng bởi [Groq app-tools](APP_TOOLS.md), với kiểm tra ID và xác nhận riêng trong lượt.

## Chạy tại CMD: D:\Project\stella>

1. Tìm Spotify:

```bat
.venv\Scripts\python.exe -B tools_setup\find_apps.py spotify
```

2. Sao chép ID app_... được trả về rồi kiểm tra lại tên:

```bat
.venv\Scripts\python.exe -B tools_setup\open_app.py ID_VUA_TIM --check
```

Thay ID_VUA_TIM bằng ID thực tế, không gõ nguyên chữ này. --check chỉ tra danh mục, chưa mở app.

3. Khi tên đúng với ứng dụng bạn muốn mở, chạy lại không có --check:

```bat
.venv\Scripts\python.exe -B tools_setup\open_app.py ID_VUA_TIM
```

Nếu đang ở dòng Bạn: của chatbot, gõ /quit để về CMD trước.

## Cách hoạt động

Mỗi lần gọi, công cụ đọc lại danh mục Get-StartApps của tài khoản Windows đang chạy. Nó chỉ nhận ID nội bộ có định dạng app_... và khớp đúng một mục trong danh mục.

Windows AppID được lấy từ mục đã tra; không nhận đường dẫn, lệnh shell hay tham số chạy app từ đầu vào. Công cụ gửi yêu cầu khởi chạy qua Windows Explorer/AppsFolder bằng danh sách tham số với shell=False.

ID lạ hoặc app không còn trong danh mục sẽ bị từ chối. Lỗi đọc danh mục hay khởi chạy được báo rõ, không tự đoán đường dẫn hoặc tự cài app.

Kết quả launch_requested chỉ xác nhận đã gửi yêu cầu khởi chạy. Chưa kiểm tra cửa sổ, chưa xác nhận app sẵn sàng và chưa điều khiển nội dung bên trong. Một số mục Start Menu có thể không khởi chạy được theo cách này; cần kiểm tra trên máy thực tế.

## Phạm vi quyền

Bạn chủ động chạy công cụ với một ID cụ thể. Khả năng tìm hoặc mở ID trong bước này chưa phải cơ chế cấp quyền cho AI. Trong app-tools, chỉ ID tìm được ở lượt hiện tại và sự đồng ý trực tiếp mới cho phép mở. Cơ chế quyền tác vụ đầy đủ và phân loại mục hệ thống vẫn còn trong kế hoạch.

Chat thông thường giữ lệnh Notepad cố định. Để AI tìm và đề nghị mở Spotify theo cách nói tự nhiên, bật --provider groq --app-tools; xem [APP_TOOLS.md](APP_TOOLS.md).

## Kiểm thử

```bat
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Các kiểm thử dùng danh mục giả và chặn lời gọi khởi chạy. Kiểm tra cửa sổ Spotify thực tế cần thực hiện riêng.
