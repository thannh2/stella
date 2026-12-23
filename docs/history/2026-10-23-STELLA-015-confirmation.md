# STELLA-015 — Tách xác nhận khỏi input()

Ngày: 23/10/2026, Asia/Saigon. Chưa có Git commit.

Người dùng yêu cầu tiếp tục sau đề xuất chuẩn bị xác nhận dùng chung cho chữ và giọng nói. Chỉ hoàn thiện phần chữ và vòng đời yêu cầu, chưa nối microphone.

Thêm ConfirmationManager với yêu cầu bất biến gắn action/target, mã riêng, hạn monotonic 30 giây và khóa đồng bộ. Adapter terminal tạo yêu cầu, đọc câu trả lời rồi submit; chỉ approved trả True. Câu không rõ, từ chối, quá hạn đều tiêu thụ yêu cầu. Thay yêu cầu vô hiệu mã cũ; EOF/Ctrl+C dọn đúng yêu cầu. Ctrl+C vẫn ngắt phiên.

Tái dùng bộ từ xác nhận/hủy để chặn câu rời ngoài prompt trong agent. “Mở đi” có ngữ cảnh vẫn yêu cầu tìm lại và xác nhận, không thành tự duyệt.

[132 kiểm thử đạt](../reports/tests/2026-10-23-STELLA-015.md). Không gọi API, mở app thật hoặc thu âm. Terminal vẫn chờ input sau hạn nhưng không chấp nhận câu trả lời muộn. [Hướng dẫn và điểm nối STT](../CONFIRMATION.md).
