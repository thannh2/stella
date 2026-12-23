# STELLA-034 — tiếp nối thử giọng nói với Spotify

## Vấn đề

Người dùng đã chép được “Open Spotify” nhưng app bị chặn vì chưa có adapter màn phụ. Sau đó câu `y` ở dòng nhập thường lại dẫn tới đề nghị mở YouTube cũ.

## Thay đổi

- Chặn câu xác nhận rời trước bộ trích xuất/bộ điều phối; controller cũng tự kiểm tra. Không gọi model hoặc tái sử dụng tác vụ cũ.
- Dùng chung phần nhận diện/chuyển/đo cửa sổ của app YouTube cho Spotify, với task/action riêng `managed_app/open_managed_app`.
- Adapter được đăng ký bằng mã, ràng buộc đúng ID từ danh mục; không mở quyền cho app hoặc script tùy ý.
- Thêm `/spotify`, alias `--secondary-apps`; giữ lệnh `--youtube-tools` cũ.
- Nhận diện cửa sổ bổ sung danh tính tiến trình query-only khi cửa sổ không có AUMID riêng.

## Kết quả và bước sau

[259 tests và GUI Spotify thật](../reports/tests/2026-10-24-STELLA-034.md). Chưa nghiệm thu toàn luồng nói → Spotify; cần người dùng thử và phản hồi trước khi mở rộng sang phát nhạc hoặc xác nhận bằng lời. Giữ giới hạn màn phụ và không giả định speaker verification. Chưa tạo commit Git.
