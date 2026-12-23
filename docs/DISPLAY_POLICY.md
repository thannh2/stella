# STELLA-030 — Màn phụ mặc định, màn chính theo yêu cầu

24/10/2026, Asia/Saigon. Áp dụng đường chat_terminal.py hiện tại, Groq/Gemini; không phải sandbox Windows hoặc phiên desktop riêng.

## Quy tắc

- Không chỉ định màn cho YouTube: dùng màn phụ đã lưu. Nếu default cũ là màn chính hoặc chưa có default, chỉ chọn khi có duy nhất một màn phụ. Nhiều màn phụ cần /display chọn cụ thể.
- Không có màn phụ thì dừng; ID màn đã lưu mất kết nối thì hỏi lại, không lấy màn khác thay.
- /display <số> chỉ lưu màn phụ; /display 1 nếu đó là màn chính sẽ bị từ chối. Thông tin bộ nhớ “màn chính mặc định” không phải quyền thao tác chính.
- /youtube primary, /youtube <số màn chính> hoặc yêu cầu YouTube rõ màn chính qua LLM chỉ áp dụng một lượt và vẫn hỏi xác nhận đúng màn. Lượt sau trở lại phụ.
- /main <yêu cầu> là quyền ngoại lệ một lượt do terminal nhận trực tiếp. Ví dụ /main mở notepad hoặc /main /youtube. Không nhận /main để đổi cấu hình. Quyền được chép vào ExecutionTask, không lưu SQLite; đầu lượt tiếp theo xóa quyền.
- App-tools và Notepad chưa có adapter chuyển màn như YouTube. Mặc định chặn khởi chạy vì không bảo đảm màn phụ. /main cho phép tác vụ đó ảnh hưởng màn chính, nhưng không có observer để hứa app chung nằm đúng màn chính.

## Ví dụ

```text
/displays
/display 2
/youtube
/youtube primary
/youtube
```

Ba lượt YouTube lần lượt phụ → chính (có xác nhận) → phụ. Chat vẫn dùng lệnh khởi động `--provider groq --youtube-tools`. Các cờ không tự cấp quyền lâu dài cho màn chính.

## Giới hạn thực tế

Chặn ở Python/TaskManager trước launch, không chỉ nhắc LLM trong prompt. YouTube kiểm tra màn còn kết nối và chuyển đúng cửa sổ app. Tuy nhiên Windows có thể hiển thị/kích hoạt app trên màn chính trước khi Stella tìm và chuyển nó; khởi chạy có thể đổi focus. Vì vậy đây là hạn chế phạm vi tác vụ của Stella, chưa bảo đảm mọi pixel/cửa sổ luôn nằm ở màn phụ từ thời điểm đầu. Không mô phỏng chuột/phím trên màn chính trong các công cụ hiện có. Không coi hai màn như hai phiên độc lập. main.py cũ/tiện ích thử riêng chưa được chứng nhận theo chính sách terminal này.

216 kiểm thử ngoại tuyến đạt; không mở GUI hoặc gọi API trong STELLA-030. Quyền một lượt, thiếu màn, default cũ, app chung/Notepad và /main được thử giả lập. [Báo cáo](reports/tests/2026-10-24-STELLA-030.md).
