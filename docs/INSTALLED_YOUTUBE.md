# STELLA-029 — Dùng app YouTube đã cài

STELLA-030: màn phụ là phạm vi mặc định, /display không lưu màn chính. Chỉ yêu cầu chính cho từng lượt, không giữ quyền qua bộ nhớ. [Quy tắc và giới hạn Windows](DISPLAY_POLICY.md).

Ngày 24/10/2026, Asia/Saigon. Theo yêu cầu người dùng, --youtube-tools nay mặc định kích hoạt app YouTube từ Start Menu, không dùng Edge profile riêng/DevTools.

```bat
cd /d D:\Project\stella
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --youtube-tools
```

```text
/displays
/display 2
/youtube
```

Xem danh sách để chọn đúng màn. Có thể nói “mở YouTube” thay /youtube; lệnh tự nhiên gọi Groq như trước. /youtube primary/secondary hoặc số màn là lựa chọn một lượt. --youtube-tools tự bật app-tools và bộ nhớ, không tự bật extractor. Thoát phiên terminal cũ rồi chạy lại để nhận mã mới.

## Mở và kiểm tra

Đọc danh mục hiện tại, cần đúng một mục tên chính xác YouTube. Duyệt app ID và màn đích, hạn 30 giây. Launcher tra lại ID trước khi gọi Explorer AppsFolder, không nhận đường dẫn/script từ model. Không tìm thấy/không duy nhất thì báo lỗi, không fallback Edge riêng.

Quan sát cửa sổ theo PKEY_AppUserModel_ID chính xác của app Windows, không đoán theo title YouTube. Ghi nhận các cửa sổ trước khi mở; nếu có đúng một cửa sổ mới đúng AUMID thì dùng nó. Nếu app kích hoạt lại cửa sổ cũ, cần duy nhất hoặc cửa sổ foreground nằm trong các cửa sổ đúng AUMID. Nhiều ứng viên chưa rõ thì chờ có giới hạn rồi báo chưa xác minh; không chuyển tất cả cửa sổ.

Kiểm tra danh tính lần nữa và task/màn còn hiệu lực trước chuyển; dùng Win32 và kiểm tra vị trí như trước. Chỉ báo “đã xác minh cửa sổ app” khi đạt. Không đọc DOM, không chứng minh trang/video đã tải hoặc đang phát. Nếu không tìm được cửa sổ thì báo đã gửi yêu cầu mở nhưng chưa xác minh/chuyển màn; không tự mở trình duyệt thay thế hoặc retry.

App đã cài có thể là PWA chạy trên trình duyệt quản lý nó. Stella kích hoạt đúng mục app hiện có, không cài mới hoặc chuyển nó sang Edge. Có thể lấy focus khi app được kích hoạt. Bộ Edge CDP cũ còn trong mã để giữ lịch sử/kiểm thử nhưng không được chọn ở startup --youtube-tools hiện tại.

## Bằng chứng

Danh mục thật có 178 mục, đúng một YouTube (app_a5c466e9b334e760b9e5a0cf). GUI smoke dùng bộ nhớ tạm: các lần đầu mở app được nhưng chặn vì nhiều cửa sổ; sau thêm nhận diện cửa sổ mới theo AUMID, đã xác minh app trên DISPLAY2. Không gọi API AI hoặc thay mặc định thật trong smoke. 208 kiểm thử ngoại tuyến đạt. [Báo cáo](reports/tests/2026-10-24-STELLA-029.md).

[Microsoft: System.AppUserModel.ID](https://learn.microsoft.com/en-us/windows/win32/properties/props-system-appusermodel-id) mô tả thuộc tính định danh cửa sổ; [mẫu Microsoft](https://github.com/microsoft/Windows-classic-samples/blob/main/Samples/DesktopToasts/CS/ShellPropertyKeys.cs) định nghĩa khóa thuộc tính.
