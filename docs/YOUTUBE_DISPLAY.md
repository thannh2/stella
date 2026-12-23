# STELLA-027 — YouTube trên màn đã chọn

**Thay đổi STELLA-029:** --youtube-tools hiện mở [app YouTube đã cài](INSTALLED_YOUTUBE.md). Phần Edge/CDP bên dưới mô tả đường cũ, không còn được chọn mặc định và không tự fallback.

Ngày: 24/10/2026, Asia/Saigon. Chỉ mở trang chủ, chưa tìm/phát nhạc.

## Chạy

```bat
cd /d D:\Project\stella
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --youtube-tools
```

```text
/displays
/display 2
mở YouTube
```

Cờ tự bật app-tools và bộ nhớ SQLite, không tự bật --extract-memory. /displays hiện thứ tự, tên thiết bị, chính/phụ, tọa độ và ID. Thứ tự không cam kết giống nhãn Windows Settings; luôn xem danh sách trước khi chọn. /display 2 lưu config/display.default là ID thiết bị thực và xóa RAM cũ; không mở app.

/youtube dùng mặc định; /youtube primary, /youtube secondary hoặc /youtube 1 chỉ chọn cho lượt hiện tại. Lệnh tự nhiên “mở YouTube trên màn chính/phụ/màn 2” qua LLM cũng được hỗ trợ. Nếu nhiều màn phụ, thiếu màn hoặc ID không khớp thì hỏi chọn lại, không fallback màn chính. ID lấy từ monitor device interface, không dựa riêng số thứ tự; có thể đổi khi thay cổng/driver. Văn bản “màn phụ” từ extractor chưa thay cho định danh vật lý, cần /display chọn cụ thể. Chưa đặt tên tùy ý cho màn.

Máy thử có DISPLAY1 chính 1920×1080 và DISPLAY2 phụ dọc 1080×1920 bên trái. Smoke test không ghi mặc định này vào bộ nhớ thật.

## Luồng và kiểm chứng

Chọn màn mới nhất → task youtube → xác nhận URL cố định và màn, hạn 30 giây → kiểm tra màn/task còn hiệu lực → Edge riêng about:blank → tìm đúng một cửa sổ thuộc PID riêng → chuyển cửa sổ → điều hướng https://www.youtube.com/ → kiểm tra DOM và khung cửa sổ.

Chỉ báo đã xác minh khi URL đúng trang chủ, title YouTube, readyState complete, có ytd-app và cửa sổ nằm trong màn đích (cho phép biên khung 16 pixel). Consent, lỗi mạng hoặc giao diện chưa tải không coi là thành công. Đây không phải xác minh mọi video/đăng nhập/phát nhạc. Mỗi task một lượt mở; hủy/hết hạn không khởi chạy. Lỗi sau khởi chạy báo chưa xác minh, cửa sổ có thể đã mở; không tự thử lại.

STELLA-028: lấy PID browser từ DevTools thay vì đoán PID launcher. Theo dõi target ID của tab do Stella sở hữu; đánh dấu title ngẫu nhiên, đưa tab lên trước và tìm cửa sổ đúng PID/title trước khi chuyển. Tab phụ không làm chọn nhầm; nếu target sở hữu đã đóng thì dừng, không tiếp quản tab khác. Tái sử dụng phiên riêng khi launcher đã thoát mà browser còn sống. Profile riêng tắt extension; chính sách máy có thể vẫn can thiệp. Không thao tác tab cá nhân. Khởi động lại terminal tạo phiên browser mới, chưa nối lại cửa sổ phiên cũ.

## Vận hành và giới hạn

Không thêm Playwright/model local. websockets đã có trong .venv, nay khai báo trực tiếp trong requirements.txt. Edge dùng profile riêng data/runtime/youtube-* và DevTools loopback cổng ngẫu nhiên. Kết nối loopback không dùng proxy hệ thống. Không đưa công cụ URL/JavaScript tùy ý cho LLM.

Profile có dữ liệu web, được Git bỏ qua; chưa tự dọn profile hoặc đóng Edge khi thoát Stella. Đóng cửa sổ riêng khi không dùng để giải phóng tài nguyên/cổng. Không dùng chuột/phím giả lập. Khởi chạy Edge hoặc bringToFront có thể lấy focus, hai màn không phải hai phiên độc lập. /stop ở prompt, Ctrl+C dừng luồng chờ; không hoàn tác cửa sổ đã mở. Chưa đo tải phần cứng toàn luồng hoặc thử mọi DPI/driver.

## Nguồn

- [Microsoft Edge DevTools Protocol](https://learn.microsoft.com/en-us/microsoft-edge/devtools/protocol/): profile riêng, HTTP endpoint và WebSocket.
- [EnumDisplayMonitors](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-enumdisplaymonitors): đọc màn và tọa độ.
- [SetWindowPos](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowpos): đổi vị trí cửa sổ.

[Báo cáo](reports/tests/2026-10-24-STELLA-027.md).
