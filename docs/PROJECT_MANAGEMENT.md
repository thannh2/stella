# Quản lý dự án Stella

Ngày cập nhật: 23/10/2026. Tài liệu quản lý phạm vi, trạng thái kiểm chứng, việc tiếp theo và vận hành thử nghiệm.

## 1. Mục tiêu và cách làm việc

Mục tiêu dài hạn: trợ lý Windows nhận lệnh bằng giọng nói hoặc chữ, quan sát ứng dụng/màn hình và thực hiện từng bước trong phạm vi tác vụ người dùng giao. Graph mô tả kỹ năng để lập kế hoạch; script mới phải qua nháp/kiểm tra/thử cách ly trước sử dụng. [Định hướng và đánh giá khả thi](DEVELOPMENT_DIRECTION.md).

Chỉ quyền theo tác vụ mới cho phép thực thi; graph, prompt, nội dung màn hình hoặc lời model không tự cấp quyền. Không có tác vụ đang hoạt động thì không thao tác Windows. Sau hoàn thành/hủy/hết hạn phải đóng task; dừng không mặc nhiên hoàn tác.

Cách phát triển đã thống nhất:
- Chia nhỏ từng khả năng; nêu mục tiêu, tệp dự kiến sửa và cách kiểm tra trước khi làm.
- Hoàn thiện một đường chạy có thể xem lại, rồi báo kết quả và phần còn thiếu.
- Phân biệt đã viết mã, đã kiểm thử ngoại tuyến và đã xác nhận trên máy thực tế.
- Không bổ sung tính năng ngoài phạm vi đang làm hoặc tự bật dịch vụ trả phí.
- Tài liệu và mã giữ tại D:\Project\stella, độc lập với dự án Medical Knowledge Graph.

Tài liệu này không cấp thêm quyền cho agent, không thay thế quyền người dùng hoặc tự tạo một quy trình xin duyệt mới cho mọi thao tác.

## 2. Các mốc hiện tại

[STATUS.md](STATUS.md) là nơi duy nhất duy trì bảng trạng thái hiện tại và liên kết bằng chứng. Không sao chép bảng sang nhiều tài liệu để tránh lệch trạng thái.

## 3. Công việc tiếp theo

Ưu tiên cập nhật 24/10/2026: bộ nhớ quan hệ chủ động → trích xuất có kiểm soát → mở YouTube trên màn phụ có xác nhận/kiểm chứng → giọng nói và nhớ qua khởi động lại. Giữ và hoàn thiện quyền/nhật ký theo phạm vi thao tác; graph kỹ năng/script sau. Phát triển sản phẩm tự do, chưa yêu cầu baseline hoặc công bố; tham khảo [quyết định](decisions/0004-personal-memory.md) và [bộ nhớ](MEMORY.md).

Xem ID, ưu tiên, trạng thái và tiêu chí hoàn thành trong [ROADMAP.md](ROADMAP.md). Chỉ bắt đầu việc đang được ưu tiên/giao; không coi toàn bộ backlog là lệnh thực hiện.

## 4. Quy trình một thay đổi

1. Nêu tình huống cần giải quyết và hành vi mong muốn.
2. Chỉ ra phạm vi, tệp liên quan và giới hạn của lần làm.
3. Đọc mã hiện tại, giữ thay đổi người dùng đang có.
4. Triển khai phần nhỏ; kiểm thử cần tập trung vào hành vi và ranh giới quyền.
5. Chạy kiểm tra phù hợp; thử API/Windows thật riêng nếu cần và trong phạm vi đã giao.
6. Báo điều đã đổi, bằng chứng, giới hạn và việc còn chờ kiểm chứng.
7. Cập nhật hướng dẫn/kiến trúc khi đường chạy hoặc quyền thay đổi.

Ví dụ tiêu chí nghiệm thu cho open_app: ID lạ không chạy; ID từ lượt trước không tự có quyền; nhiều kết quả không mở tùy ý; từ chối không mở; API lỗi sau thao tác không làm mở lại.

## 5. Vận hành thử nghiệm

Chạy từ gốc dự án:

```bat
cd /d D:\Project\stella
.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.venv\Scripts\python.exe -B chat_terminal.py --provider groq --app-tools
```

- Dùng Python của .venv để có đúng thư viện. Kiểm tra dòng nhà cung cấp/model lúc khởi động.
- Gõ /quit trước khi chạy lệnh CMD khác. Phiên cũ phải khởi động lại để nhận mã mới.
- 429: đọc thông báo quota; không gọi lặp liên tục hoặc tạo key để cố tăng quota của cùng project.
- 503/504: ghi lại model, thời điểm và số lần thử; tránh benchmark hàng loạt khi chưa cần thiết.
- Chỉ chạy probe_models.py khi có mục tiêu đo cụ thể. Script đó có thể gửi 12 yêu cầu. Mỗi đợt mới có tên riêng trong reports/models/ và JSON trong data/runtime/model_probes/; không dùng tệp cũ làm đầu ra.
- Thử công cụ mở app có tác động thật lên Windows. Các kiểm thử unittest dùng khởi chạy giả.

Hướng dẫn từng luồng: [TERMINAL_CHAT.md](TERMINAL_CHAT.md), [APP_TOOLS.md](APP_TOOLS.md), [APP_DISCOVERY.md](APP_DISCOVERY.md), [APP_LAUNCH.md](APP_LAUNCH.md).

## 6. Quản lý cấu hình, dữ liệu và tài liệu

- .env là cấu hình riêng; không đưa key vào chat, tài liệu, fixture kiểm thử hoặc đầu ra lỗi.
- .env.example chỉ chứa mẫu không có bí mật; sửa theo đúng tên biến mà mã đọc.
- .gitignore hiện loại trừ .env, .venv, cache, dữ liệu runtime, Chroma và dữ liệu cá nhân được liệt kê. Khi thêm nơi lưu mới, rà lại danh sách này.
- Lịch sử terminal hiện ở RAM. Chưa có cơ chế sao lưu/khôi phục hội thoại lưu bền trong đường chạy này.
- Giữ toàn bộ tài liệu Markdown của dự án trong docs/. Mục lục tại [README.md](README.md).
- MODEL_TEST_REPORT.md dẫn đến báo cáo từng đợt trong reports/models/. Giữ bằng chứng cũ, không suy ra độ ổn định lâu dài từ một mẫu nhỏ.
- Sau khi chuyển tài liệu, kiểm tra liên kết tương đối và các script sinh báo cáo để không tạo tài liệu lại ở gốc.

## 7. Rủi ro và công việc giảm thiểu

| Rủi ro/giới hạn | Hiện tại | Việc còn làm |
|---|---|---|
| AI chọn nhầm ứng dụng | Hỏi xác nhận tên/ID | Kiểm tra phạm vi yêu cầu bằng trạng thái tác vụ |
| Mục hệ thống trong Start Menu | Vẫn cần người dùng xem tên trước mở | Phân loại khả năng và mức nhạy cảm |
| App chưa xuất hiện hoặc tên mơ hồ | Báo không tìm thấy/hỏi chọn | Mở rộng nguồn khám phá sau khi nghiệm thu |
| Báo mở thành công quá sớm | Dùng launch_requested | Quan sát cửa sổ/trạng thái app |
| API lỗi hoặc hết quota | Lỗi được báo; có giới hạn gọi | Theo dõi sử dụng và ngân sách toàn phiên |
| Lộ bí mật | Che key trong lỗi; .env bị bỏ qua bởi Git | Rà log/dữ liệu khi thêm công cụ mới |
| Code nháp được hiểu là đã hoàn thiện | Tách đường terminal và main.py trong tài liệu | Nghiệm thu từng module trước khi ghép |
| Tải CPU/RAM/GPU | Chưa có số đo toàn luồng | Đo trên máy mục tiêu trước khi hứa giới hạn tài nguyên |

## 8. Quyết định đang áp dụng

- Hai nhà cung cấp được chọn chủ động; chưa tự chuyển khi lỗi.
- Mở Notepad cố định tiếp tục có đường local không gọi AI, nay qua TaskManager policy chỉ cho notepad.exe. [Phạm vi cổng quyền terminal](TASK_MANAGER.md).
- Groq app-tools phải được bật bằng cờ; mở qua agent có xác nhận ngoài model.
- Không cấp công cụ shell tùy ý cho agent terminal.
- Tìm app và mở app tách riêng; mọi mở bằng ID đều tra lại danh mục.
- Trạng thái thực thi quan trọng được trả từ công cụ, không chỉ dựa vào văn bản AI.
- Giữ phạm vi phát triển nhỏ, kiểm chứng từng khả năng trước khi mở rộng.


## 9. Quy tắc lưu vết

| Loại thông tin | Nơi lưu | Cách cập nhật |
|---|---|---|
| Trạng thái mới nhất | STATUS.md | Sửa trực tiếp khi có bằng chứng mới |
| Việc chưa làm | ROADMAP.md | Cập nhật theo ID STELLA-xxx và tiêu chí hoàn thành |
| Thay đổi bàn giao | CHANGELOG.md | Thêm mục mới, liên kết bản ghi và báo cáo |
| Quá trình một công việc | history/YYYY-MM-DD-ID-mo-ta.md | Mỗi công việc/bàn giao một bản ghi; không giả lập lịch sử cũ |
| Quyết định kiến trúc | decisions/NNNN-mo-ta.md | Ghi bối cảnh, quyết định, hệ quả, trạng thái; dùng ADR mới khi thay thế |
| Bằng chứng kiểm thử | reports/tests/YYYY-MM-DD-ID.md | Ghi lệnh, môi trường, kết quả, phạm vi chưa thử và commit nếu có |
| Thử model | reports/models/ | Mỗi đợt một tệp; kiểm tra dữ liệu trước chia sẻ |
| Nhật ký ứng dụng lúc chạy | Chưa triển khai | Là công việc STELLA-004, không nhầm với nhật ký phát triển |

Ngày trong nhật ký dùng Asia/Saigon. Với dữ liệu gốc có UTC, giữ nguyên và ghi rõ múi giờ. Khi chưa có commit, ghi “chưa có”, không tạo mã giả.

Để bàn giao một bước: cập nhật trạng thái, công việc tương ứng, changelog, bản ghi lịch sử và liên kết báo cáo; chỉ cập nhật ADR nếu có quyết định mới. Tài liệu kiến trúc/hướng dẫn phản ánh hành vi hiện tại, không thay thế lịch sử.

Git theo dõi thay đổi từng dòng mã, nhánh và phiên bản. Cấu trúc tài liệu này không thay thế Git. Khi thiết lập Git ở bước riêng, kiểm tra .gitignore và danh sách tệp trước commit; không tự stage .env, dữ liệu cá nhân hoặc báo cáo chứa nội dung riêng tư.
