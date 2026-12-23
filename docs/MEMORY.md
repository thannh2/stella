# Bộ nhớ cá nhân — STELLA-025

Cập nhật: 24/10/2026, Asia/Saigon.

STELLA-036 thêm [quy trình nghiệm thu qua khởi động lại](MEMORY_ACCEPTANCE.md), script kiểm tra độc lập và `/memory recall <câu hỏi>` xem dữ liệu sẽ gửi model mà không gọi API. Ngữ cảnh nay tối đa 6.000 ký tự JSON, giữ nguyên từng mục/nguồn, bỏ mục không vừa; giới hạn token chính xác chưa có.

## Phạm vi hiện tại

Terminal có bộ nhớ bật bằng `--memory`. Dữ liệu ở `data/runtime/memory.sqlite3`, dùng thư viện chuẩn sqlite3 và FTS5; không tải model, không dùng GPU, không cài dịch vụ graph. `data/runtime/` đã được Git bỏ qua. Lệnh quản lý bộ nhớ không gọi API; khi hội thoại với bộ nhớ bật, các mục được chọn sẽ gửi tới provider hiện tại.

Đây là graph thuộc tính tối thiểu một người dùng: `user → (loại, khóa) → giá trị`. STELLA-026 thêm [LLM đề xuất trích xuất có duyệt](MEMORY_EXTRACTION.md) khi bật --extract-memory (Groq). Chưa có liên kết nhiều sự kiện, truy vấn nhiều bước hoặc embedding. Không thay thế hay di trú tự động module JSON/Chroma cũ `memory_manager.py`.

## Dữ liệu và vòng đời

| Thành phần | Nội dung |
|---|---|
| nodes | Nút person:user và nút literal chứa giá trị |
| facts | Cạnh subject, kind, predicate, object; nguồn explicit_user_command; created_at UTC; superseded_at |
| facts_fts | Chỉ mục văn bản cho cạnh đang hiệu lực; BM25, chuẩn hóa không dấu |
| user_version | Schema 2 thêm facts.evidence; nâng từ 1 giữ dữ liệu cũ; từ chối phiên bản không hỗ trợ |

Hai loại được ghi hiện tại: `preference` và `config`. Khóa 1–64 ký tự ASCII, giá trị 1–1000 ký tự. Không có loại grant/quyền thực thi. Một cặp loại/khóa chỉ có một giá trị hiệu lực; ghi cùng giá trị không tạo phiên bản mới. Sửa đánh dấu phiên bản cũ đã thay thế và bỏ khỏi chỉ mục; đọc thông thường chỉ trả phiên bản đang hiệu lực.

Quên xóa mọi phiên bản của đúng loại/khóa và nút giá trị không còn được dùng. Đây là xóa logic khỏi dữ liệu/truy xuất, không bảo đảm xóa dấu vết vật lý trên SSD, bản sao lưu hay dữ liệu đã gửi API. Khi set/forget thành công trong terminal, chương trình xóa lịch sử hội thoại RAM và dừng task cũ để tránh dùng lại thông tin cũ. Không dùng nhiều phiên terminal đồng thời nếu cần bảo đảm lịch sử RAM của mọi phiên được xóa; đồng bộ mất hiệu lực liên phiên chưa có.

## Truy xuất

1. Đọc trực tiếp `config/display.default` nếu có, tối đa một mục.
2. Tìm tối đa 5 mục đang hiệu lực bằng từ khóa FTS5/BM25; gộp trùng theo ID.
3. Đưa JSON chứa nguồn/thời gian vào request hiện tại, kèm hướng dẫn dùng như dữ liệu. Không giữ bản JSON này trong lịch sử hội thoại.
4. LLM vẫn có thể trả lời sai; công cụ và TaskManager tiếp tục kiểm tra quyền ngoài LLM. Bộ nhớ không tự tạo task, khôi phục xác nhận hoặc chạy lệnh.

Chỉ mục có nhãn tiếng Việt cho khóa music và display.default; đây là hỗ trợ tìm từ khóa, không phải hiểu mọi cách diễn đạt. Không khớp thì không lấy ngẫu nhiên vài ký ức làm bằng chứng. `/memory list` hiển thị tối đa 50 mục mới nhất, `/memory find` tối đa 5 kết quả; chưa có phân trang. Truy xuất ngữ nghĩa, giảm nhiễu từ phổ biến và ngân sách token chính xác là công việc tiếp theo.

## Dùng thử không tốn API

Từ `D:\Project\stella`:

```bat
.venv\Scripts\python.exe -B tools_setup\memory_cli.py
```

Nhập:

```text
/memory set preference music lofi
/memory get preference music
/quit
```

Chạy lại chương trình rồi `/memory get preference music`: phải còn lofi. Tiếp theo:

```text
/memory set preference music jazz
/memory find lofi
/memory get preference music
/memory forget preference music
/memory list
```

Lofi cũ không còn trong tìm kiếm, get trả jazz; sau quên, mục music không còn. Dùng dữ liệu thử, không nhập key/bí mật.

## Dùng trong hội thoại

```bat
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --app-tools --memory
```

```text
/memory set preference music lofi
Tôi thích nghe nhạc gì?
/memory help
```

Hội thoại gọi API như trước; không có lần gọi riêng để ghi hay tìm bộ nhớ. Gemini và Groq thường cũng nhận cờ --memory. Không bật cờ thì không tạo/mở SQLite. CLI riêng hoạt động không cần key.

`/memory set config display.default ...` chỉ lưu một lựa chọn văn bản; chưa khám phá, định danh hoặc chuyển cửa sổ màn hình. Chưa điền lựa chọn giả vào dữ liệu thật. Quyết định dùng màn phụ mặc định đã được ghi trong tài liệu; cần chọn màn cụ thể ở bước multi-monitor. --memory đơn thuần vẫn chỉ ghi chủ động; dùng --extract-memory để thử câu tự nhiên với duyệt trước khi lưu.

## Các bước phát triển tiếp

- LLM đề xuất ghi/cập nhật/quên, chương trình kiểm tra nguồn/phạm vi và mâu thuẫn; câu “lần này” không thay mặc định. Chưa tự ghi lời nói thông thường trong bản này.
- Thêm sự kiện có bằng chứng công cụ, thời gian xảy ra và quan hệ tới tác vụ/ứng dụng; không coi sở thích là lịch sử đã xảy ra.
- Thử truy xuất kết hợp embedding khi từ khóa không đủ; đo chất lượng và chi phí trước khi bổ sung dịch vụ.
- Graph kỹ năng tách khỏi graph ký ức; kỹ năng không lấy quyền từ ký ức.
- Chỉ nghiên cứu/baseline khi có câu hỏi cụ thể; phát triển sản phẩm không phụ thuộc mục tiêu công bố.
