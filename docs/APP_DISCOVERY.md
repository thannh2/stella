# Stella — khám phá ứng dụng Windows, bước đầu

CLI trong tài liệu này chỉ đọc danh mục, không mở app và không gọi AI. Module khám phá cũng đã được dùng trong chế độ [Groq app-tools](APP_TOOLS.md).

Nguồn danh mục: Get-StartApps của Windows, lấy tên và AppID của ứng dụng trong Start Menu của tài khoản đang chạy. Tài liệu Microsoft: https://learn.microsoft.com/en-us/powershell/module/startlayout/get-startapps

## Chạy trong CMD tại D:\Project\stella

```bat
.venv\Scripts\python.exe -B tools_setup\find_apps.py spotify
.venv\Scripts\python.exe -B tools_setup\find_apps.py notepad
.venv\Scripts\python.exe -B tools_setup\find_apps.py --list --limit 10
```

Nếu đang ở dòng Bạn: của chatbot, gõ /quit để trở về CMD trước.

Chương trình hiển thị tên cùng ID nội bộ ổn định dựa trên Windows AppID. Có nhiều kết quả thì hiển thị để bạn xem, chưa tự chọn. Không tìm thấy thì báo không có kết quả trong nguồn danh mục này.

Từ tìm kiếm chỉ được so khớp trong Python, không ghép vào lệnh PowerShell. Lệnh PowerShell là chuỗi cố định dùng để đọc danh mục. Không thực thi ứng dụng, không quét nội dung tệp cá nhân và không lưu danh mục xuống ổ đĩa.

## Giới hạn

- Kết quả tùy tài khoản Windows chạy công cụ.
- Ứng dụng portable hoặc không có mục Start Menu có thể không xuất hiện. Không tìm thấy chưa chứng minh app chưa cài.
- Tìm theo tên và một phần tên, có bỏ dấu; chưa có AI suy luận tên gọi như “ứng dụng nghe nhạc”.
- Tối đa 20 kết quả mỗi lần hiển thị.
- Khả năng tìm thấy app không tự cấp quyền khởi chạy; ID được tra lại bởi [công cụ mở app](APP_LAUNCH.md).
- Terminal thường có lệnh Notepad cố định; muốn AI tìm/mở app khác cần bật --app-tools theo [hướng dẫn](APP_TOOLS.md).

## Nghiệm thu

1. Tìm một ứng dụng biết chắc có trên máy và kiểm tra tên trả về.
2. Tìm tên rộng để kiểm tra nhiều kết quả.
3. Tìm một tên không tồn tại để kiểm tra thông báo.
4. Xác nhận không có app nào được mở khi chạy công cụ.

Chạy kiểm thử ngoại tuyến:

```bat
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```
