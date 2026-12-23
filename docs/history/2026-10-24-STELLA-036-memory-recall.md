# STELLA-036 — trí nhớ có thể kiểm tra sau khởi động lại

Người dùng yêu cầu tiếp tục. Bước mở app màn phụ đã được thông báo nghiệm thu; bước xác nhận voice mới chưa có kết quả thật. Tiếp tục phần trí nhớ độc lập để người dùng có thể kiểm tra vòng đời sở thích.

Thêm `/memory recall` xem đúng ngữ cảnh truy xuất không gọi AI; giới hạn JSON 6.000 ký tự, giữ nguyên từng mục và bằng chứng; script check_memory chạy vòng đời trong sáu tiến trình và DB tạm. Không thay FTS bằng embedding, không tạo ký ức tự động hoặc thay quyền tác vụ.

[278 tests đạt](../reports/tests/2026-10-24-STELLA-036.md). Cần người dùng thử hỏi model sau khởi động lại, sửa/quên và đánh giá hồi tưởng; không suy ra độ chính xác hội thoại từ SQLite. Chưa commit Git.
