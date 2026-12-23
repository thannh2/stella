# Tài liệu nghiên cứu tham khảo

Ghi nhận: 24/10/2026, Asia/Saigon. Ưu tiên phát triển Stella phục vụ cá nhân; nghiên cứu là hướng mở. Các bài dưới đây không chứng minh phương pháp của Stella mới hoặc bảo đảm công bố Q1/Q2.

| Bài gốc | Ý tưởng có thể học |
|---|---|
| [Generative Agents (2023)](https://arxiv.org/abs/2304.03442) | Lưu trải nghiệm, truy xuất và tổng hợp; không đồng nhất với trí nhớ hay ý thức con người |
| [MemGPT (2023)](https://arxiv.org/abs/2310.08560) | Quản lý nhiều tầng bộ nhớ khi ngữ cảnh có giới hạn |
| [A-MEM (2025)](https://arxiv.org/abs/2502.12110) | Ghi chú có thuộc tính và liên kết, cập nhật mạng ký ức |
| [Zep (2025)](https://arxiv.org/abs/2501.13956) | Graph tri thức có thời gian, giữ lịch sử quan hệ |
| [Mem0 (2025)](https://arxiv.org/abs/2504.19413) | Trích xuất, hợp nhất và truy xuất; có biến thể graph |
| [LongMemEval (2024)](https://arxiv.org/abs/2410.10813) | Đánh giá trích xuất, nhiều phiên, thời gian, cập nhật và không trả lời khi thiếu dữ liệu |
| [UFO² (2025)](https://arxiv.org/abs/2504.14603) | Kết hợp GUI và API cho tác vụ Windows |
| [OSWorld (2024)](https://arxiv.org/abs/2404.07972) | Kiểm tra thành công dựa trên thực thi và trạng thái môi trường |
| [OpenVoice (2023; sửa 2024)](https://arxiv.org/abs/2312.01479) | Tách điều khiển phong cách/ngôn ngữ khỏi chuyển âm sắc; không giả định một mẫu sao chép mọi ngữ điệu hoặc đã đủ chất lượng tiếng Việt |

## Nếu sau này phát triển thành nghiên cứu

Ghi lại lỗi thực tế, quyết định thiết kế, chi phí và điều kiện thử trước. Chỉ đặt giả thuyết sau khi xác định vấn đề có bằng chứng; khảo sát lại tính mới và chọn đối chứng mạnh khi kiểm chứng. Baseline là đối tượng so sánh, không phải kiến trúc Stella bắt buộc phát triển từ đó. Không lấy thắng ngẫu nhiên/không-bộ-nhớ làm bằng chứng đủ; có thể dùng full-context, BM25, vector/hybrid và hệ bộ nhớ công bố với cấu hình công bằng. Tách dữ liệu phát triển/kiểm tra, phân tích bỏ thành phần, báo cả thất bại. STELLA-025 chưa triển khai thuật toán đầy đủ hoặc tái lập kết quả của bất kỳ bài nào.
