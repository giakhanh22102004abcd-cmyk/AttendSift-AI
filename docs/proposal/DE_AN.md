# Đề án hệ thống chấm công Chatwork

**ATTENDSIFT AI · HỒ SƠ ĐỀ XUẤT PILOT**

## Từ tin nhắn công việc đến bảng công có căn cứ

Thu thập có kiểm soát. Trích xuất bằng AI. Đối chiếu bằng nguồn. Người phụ trách quyết định.

| Thông tin hồ sơ | Nội dung |
| --- | --- |
| Phiên bản | 2.0 · Ngày 21/10/2026 |
| Đơn vị thực hiện | Đặng Gia Khánh / Bộ phận AI |
| Đối tượng | Ban quản lý, nhân sự và đội kỹ thuật |
| Phạm vi | Windows Local và website Cloud |
| Đầu ra | Excel 5 sheet, lịch sử phiên và dấu vết đối chiếu |
| Giai đoạn đề nghị | Pilot 03 tháng, có đánh giá trước khi mở rộng |
| Mức trần tham khảo | 3.000.000 VNĐ, giải ngân theo nhu cầu được duyệt |

**Hồ sơ phục vụ xem xét nội bộ.** Các mức tiền là đề xuất theo thông tin cung cấp, không phải báo giá nhà cung cấp hoặc chi phí đã phát sinh.

Tài liệu này cập nhật từ bản “Hệ thống chấm công Chatwork — User / System / Data Flow”, phiên bản 1.0 ngày 06/10/2026, đồng thời đối chiếu mã nguồn và bằng chứng kiểm thử hiện có. Thông tin trong file tham chiếu được xem là đầu vào phân tích, không phải bằng chứng mọi chức năng đã nghiệm thu.

<!-- page -->

# Mục lục và cách đọc

**BẢN ĐỒ TÀI LIỆU**

| Trang | Nội dung | Câu hỏi được giải đáp |
| --- | --- | --- |
| 03 | Tóm tắt điều hành | Giải quyết vấn đề gì, triển khai đến đâu? |
| 04 | Nguồn lực và ngân sách | Chi cho mục đích nào, khi nào mới mua? |
| 05 | Kiến trúc tổng thể | Thành phần nào chịu trách nhiệm gì? |
| 06 | User Flow | Người dùng thao tác từ đầu đến cuối thế nào? |
| 07 | System Flow | Hệ thống đồng bộ và phân tích ra sao? |
| 08 | Recovery, export và validation | Xử lý bỏ lỡ lịch, lỗi và bản tạm thế nào? |
| 09 | Data Flow | Dữ liệu đi đâu và ra ngoài ở điểm nào? |
| 10 | Mô hình dữ liệu | Lưu gì, liên kết và giữ phiên bằng cách nào? |
| 11 | Bảo mật và vận hành | Ranh giới truy cập, sao lưu và lưu giữ? |
| 12 | Kế hoạch pilot và nghiệm thu | Ai chịu trách nhiệm, đo kết quả bằng gì? |
| 13 | Thiết kế và nguồn tham khảo | Căn cứ nào được dùng, giả định nào cần chốt? |

## Ba góc nhìn cần phân biệt

**User Flow:** hành động và quyết định của người sử dụng; tập trung vào hoàn thành bảng công đúng quy trình.

**System Flow:** chuỗi xử lý và nhánh lỗi của phần mềm; phân biệt rõ đồng bộ với phân tích AI.

**Data Flow:** nguồn, kho lưu, phép biến đổi và đích dữ liệu; chỉ rõ ranh giới Local, Cloud và nhà cung cấp AI.

## Trạng thái trong hồ sơ

**Đã có trong mã nguồn:** có thành phần triển khai tương ứng; không thay cho nghiệm thu trên hạ tầng công ty. **Cần nghiệm thu pilot:** cần kiểm tra bằng dữ liệu và cách vận hành được công ty chấp thuận. **Đề xuất:** kế hoạch hoặc mục tiêu, chưa cam kết đã thực hiện.

<!-- page -->

# 01 · Tóm tắt điều hành

## Vấn đề và giá trị đề xuất

Tin chấm công trong Chatwork có thể báo hộ nhiều người, chứa nhiều ngày, tên thường gọi, OT và nghỉ trong cùng nội dung. Tổng hợp thủ công mất công đối chiếu; AI đơn thuần có thể chọn sai người hoặc dùng ngày gửi thay cho ngày làm.

AttendSift AI tổ chức một quy trình có truy vết: lưu tin nguồn, tạo snapshot theo phiên, trích xuất sự kiện, kiểm tra bằng chứng và tách dòng cần rà soát trước khi xuất Excel. Người phụ trách giữ quyền sửa, xác nhận hoặc loại sự kiện chưa rõ.

| Mục tiêu | Kết quả kỳ vọng và cách chứng minh |
| --- | --- |
| Giảm thao tác tổng hợp | Đo thời gian hoàn thành cùng một kỳ trước và sau pilot |
| Giữ căn cứ kiểm tra | Mỗi dòng dùng tính công truy ngược được tin nguồn |
| Hạn chế nhầm người / ngày | Đối chiếu danh sách chính thức và tiêu đề ngày trong tin |
| Bàn giao thống nhất | Excel tách tin gốc, chi tiết, tổng kết, kiểm tra và CTV |
| Dùng được trong môi trường công ty | Nghiệm thu riêng trên máy nhận Local và hạ tầng Cloud |

## Phạm vi và mức độ sẵn sàng

**Đã có:** giao diện sáng trên các trang, Local SQLite, Cloud PostgreSQL, adapter AI, danh sách nhân viên có revision, snapshot, kiểm tra nguồn, sửa kết quả, Excel 5 sheet và lịch sử phiên. Bằng chứng bản sửa ngày 21/10/2026 ghi nhận 542 test đạt, 1 test cần PostgreSQL bị bỏ qua; EXE tương ứng đã kiểm tra runtime và WebView2.

**Cần nghiệm thu:** độ đúng trên tập tin đã được phép sử dụng, đồng bộ theo lịch khi máy nghỉ, chuyển máy, khôi phục bản sao lưu và chi phí API thực tế. Chưa có benchmark độc lập về độ chính xác hoặc thời gian tiết kiệm.

**Ngoài phạm vi:** tính lương tự động, thay hệ thống HRM, tự duyệt công, tự phân xử hai người trùng tên, đồng bộ database Local–Cloud và giấu tuyệt đối mã giao diện trình duyệt.

## Quyết định đề nghị

Phê duyệt pilot 03 tháng với đầu mối nhân sự và kỹ thuật; chọn môi trường lưu dữ liệu chính; phê duyệt nhà cung cấp AI và cách xử lý dữ liệu trước khi dùng hồ sơ thật. Ngân sách giải ngân theo từng nhu cầu, có mốc đánh giá để tiếp tục, điều chỉnh hoặc dừng.

<!-- page -->

# 02 · Nguồn lực và ngân sách

**TRẦN ĐỀ XUẤT: 3.000.000 VNĐ / 03 THÁNG PILOT**

Không chi ngay toàn bộ. Các khoản được tách theo mục đích để công ty duyệt độc lập; số tiền dưới đây xuất phát từ ảnh ngân sách do người đề xuất cung cấp, không phải giá thị trường đã xác nhận.

| Hạng mục | Mức tham khảo | Điều kiện sử dụng |
| --- | --- | --- |
| Quyền dùng công cụ ChatGPT | Tài nguyên hiện có | Công ty bố trí quyền cho đội phát triển; không cộng thêm số tiền khi chưa có báo giá |
| Gemini miễn phí | 0 VNĐ | Chỉ thử với dữ liệu giả lập / đã loại thông tin riêng; kiểm tra quota và điều khoản |
| Dự phòng API trả phí | Tối đa 500.000 VNĐ | Dữ liệu thật chỉ dùng dịch vụ đã được duyệt; theo dõi usage và ngân sách |
| VPS / hạ tầng online | Tối đa 1.800.000 VNĐ | Dự toán cho 12 tháng, chỉ mua nếu chọn triển khai online và được duyệt |
| Phần trần chưa phân bổ | 700.000 VNĐ | Chưa xác định hạng mục; giữ lại, không tự coi là khoản phải chi |

## Cách đọc con số

Hai khoản có dự toán chi là **500.000 + 1.800.000 = 2.300.000 VNĐ**. Chênh lệch so với mức trần là **700.000 VNĐ chưa phân bổ**, không phải một dịch vụ bổ sung đã được duyệt. VPS là gói tham khảo 12 tháng, không chia thành chi phí 03 tháng hoặc khẳng định mua trong pilot.

## Điều kiện trước khi giải ngân

Trong kiến trúc hiện tại, ChatGPT phục vụ phát triển; ứng dụng gọi API bằng khóa riêng. Không quy đổi quyền ChatGPT sẵn có thành ngân sách API. Giá API phụ thuộc nhà cung cấp, model, token và tỷ giá tại thời điểm mua. [S4, S5]

Google quy định không gửi thông tin cá nhân, nhạy cảm hoặc bí mật vào Unpaid Services. Vì vậy, phương án 0 đồng không mặc định phù hợp với dữ liệu nhân sự thật. Cần chọn gói và điều kiện xử lý dữ liệu được công ty chấp thuận. [S5, S6]

Nếu tiếp tục dùng Vercel, phải kiểm tra gói phù hợp hoạt động công ty; không mặc định Hobby dùng cho vận hành thương mại. VPS và Vercel là các phương án cần lựa chọn, không tự mua cả hai. Chưa có dự toán riêng cho database, domain, thuế hoặc sao lưu ngoài máy; cần lấy báo giá nếu phát sinh. [S7]

<!-- page -->

# 03 · Kiến trúc tổng thể

![Kiến trúc hai môi trường, cùng dịch vụ nguồn và nhà cung cấp AI](diagrams/architecture.svg)

| Lớp | Trách nhiệm và ranh giới |
| --- | --- |
| Giao diện | Các trang Tổng quan, Đồng bộ, Xuất công, Lịch sử, Thiết lập, Nhân viên |
| Backend | Kiểm soát truy cập, đồng bộ, snapshot, gọi AI và kiểm tra nghiệp vụ |
| Lưu trữ | Local dùng SQLite; Cloud dùng PostgreSQL; hai kho độc lập |
| Chatwork | Nguồn tin và thông tin người gửi; truy cập theo phòng đã cấu hình |
| AI adapter | Gemini / OpenAI / Claude; trả cấu trúc sự kiện để backend kiểm tra |
| Excel | Báo cáo bàn giao 5 sheet; tổng quan đọc workbook đã chọn |

## Nguyên tắc thiết kế

**Đồng bộ và phân tích tách nhau:** lịch đồng bộ thu thập tin, không tự gọi AI. Người dùng bắt đầu phân tích từ nghiệp vụ xuất công.

**AI hỗ trợ trích xuất:** dữ liệu AI phải qua đối chiếu nguồn, danh tính, ngày, thời lượng và trùng lặp. Danh sách chính thức có thẩm quyền phân nhóm ở backend, không giao toàn quyền quyết định cho mô hình.

**Phiên có ngữ cảnh riêng:** tin và danh sách nhân viên được snapshot. Khi đổi danh sách, cần tạo phiên mới; kết quả cũ giữ nguyên ngữ cảnh để kiểm tra lại.

**Local-first là lựa chọn vận hành:** dữ liệu Local lưu trên máy, nhưng nội dung gửi tới Chatwork/AI vẫn qua Internet. Cloud thuận tiện truy cập điện thoại khi được triển khai và xác thực; không mở localhost trực tiếp ra Internet.

<!-- page -->

# 04 · User Flow

**MỤC TIÊU: HOÀN THÀNH MỘT KỲ CÔNG CÓ THỂ ĐỐI CHIẾU**

![Luồng người dùng từ thiết lập, chuẩn bị nhân sự đến đối chiếu và tải Excel](diagrams/user-flow.svg)

| Bước | Người dùng thực hiện | Điều kiện chuyển bước |
| --- | --- | --- |
| Bàn giao / truy cập | Mở EXE hoặc đăng nhập Cloud | Đúng môi trường và quyền truy cập |
| Thiết lập lần đầu | Nhập khóa, chọn phòng, kiểm tra kết nối | Dịch vụ khả dụng; dữ liệu được phép xử lý |
| Chuẩn bị nhân sự | Nhập ID, họ tên, tên thường dùng; kiểm tra người trùng tên | Danh sách chính thức đã thiết lập |
| Đồng bộ / chọn tháng | Kiểm tra tin và phạm vi kỳ; chọn tháng báo cáo | Nhận biết tình trạng đầy đủ của lịch sử |
| Phân tích / đối chiếu | Chờ xử lý; đọc nguồn, sửa / xác nhận / loại dòng | Dòng được dùng tính công vượt qua kiểm tra |
| Xuất / lưu | Tải Excel, kiểm tra chính thức và CTV riêng | Người phụ trách phê duyệt bản dùng nghiệp vụ |

## Hai nhánh ngoại lệ quan trọng

**Chưa thiết lập danh sách:** ứng dụng chặn tạo phiên. Danh sách đã thiết lập nhưng không còn người hoạt động có thể tiếp tục báo cáo CTV khi xác nhận riêng; đây không phải cách bỏ qua bước nhập danh sách cho máy mới.

**Lịch sử chưa được xác minh đầy đủ:** người dùng kiểm tra nguồn và đồng bộ bù. Nếu vẫn cần bản tạm, phải chấp nhận trạng thái tạm theo giao diện; tải được file không có nghĩa kỳ công đã được duyệt.

Tên “Quân” trùng giữa hai nhân viên vẫn cần chọn đúng người. Chỉ khớp ngày chưa đủ căn cứ nhận diện; tên đầy đủ hoặc xác nhận có truy vết mới giải quyết được trường hợp đó.

<!-- page -->

# 05 · System Flow

**HAI QUY TRÌNH TÁCH BIỆT: THU THẬP TIN VÀ TẠO BÁO CÁO**

![Luồng đồng bộ và luồng phân tích với các nhánh lỗi và kiểm tra](diagrams/system-flow.svg)

## A · Đồng bộ định kỳ / theo yêu cầu

Local dùng Windows Task Scheduler khi được đăng ký; Cloud có lịch Cron cấu hình lúc 06:00 UTC, tương ứng 13:00 Việt Nam. Lịch là cấu hình triển khai, cần nghiệm thu quyền chạy và tình trạng máy chủ / máy Windows thực tế.

Backend kiểm tra quyền và khóa tác vụ trước khi gọi Chatwork. Tin mới được lưu; tin không đổi được bỏ qua theo hash; tin sửa được cập nhật với lịch sử phiên bản. Hệ thống ghi trạng thái đồng bộ. Lỗi API cần hiển thị / lưu dấu vết, không coi là đã đồng bộ thành công.

## B · Phân tích khi người dùng tạo báo cáo

Backend kiểm tra tháng và danh sách, tạo snapshot, rồi chia tin thành lô cho adapter AI. Kết quả từng lô được checkpoint để hỗ trợ tiếp tục phiên. Kết quả trả về được đối chiếu nguồn, chuẩn hóa danh tính, phân nhóm, xử lý OT trùng và kiểm tra lại trước khi lưu.

Khi lỗi quota, kết nối hoặc phản hồi không hợp lệ, phiên giữ trạng thái và dữ liệu đã lưu để xử lý tiếp; không lấy kết quả chưa kiểm chứng làm bảng công cuối. Việc tiếp tục phải dựa vào trạng thái phiên và log đã có, không khẳng định mọi lỗi đều tự phục hồi.

**Điểm kiểm soát:** khóa đồng thời hạn chế hai tác vụ xung đột; snapshot giữ ngữ cảnh; danh sách chính thức được xét theo từng người; dòng nghi vấn đi vào luồng review. Hoạt ảnh 3D là minh họa hiển thị, không đo tiến độ nội bộ mô hình.

<!-- page -->

# 06 · Recovery, export và validation

## Ba lớp phục hồi đồng bộ

| Lớp | Cơ chế / phạm vi | Giới hạn cần nghiệm thu |
| --- | --- | --- |
| Lịch hệ điều hành | Task Scheduler có cấu hình chạy khi bỏ lỡ lịch | Phụ thuộc máy, quyền chạy, đăng ký task và mạng |
| Khi mở ứng dụng | Luồng catch-up rà trạng thái và lấy tin trong phạm vi hỗ trợ | Không khôi phục được tin API không còn trả |
| Trước khi xuất | Kiểm tra dữ liệu trong kỳ, cảnh báo và cho đồng bộ / bản tạm | Độ mới không chứng minh lịch sử đầy đủ |

Chatwork endpoint hiện dùng trả **tối đa 100 tin**, kể cả yêu cầu `force=1` cũng chỉ lấy cửa sổ mới nhất. Bỏ lỡ quá nhiều tin có thể gây khoảng trống không thể tự lấp bằng endpoint này. Trường hợp đó cần đối chiếu nguồn được phép cung cấp hoặc giữ trạng thái chưa xác minh. [S3]

## Chuỗi kiểm tra trước khi cộng công

1. **Nguồn:** Source ID có trong snapshot; người, ngày và nội dung có bằng chứng tương ứng.
2. **Nhận diện:** tên / tên thường dùng / ID khớp danh sách; tên trùng chưa rõ giữ để xác nhận.
3. **Ngày:** tách theo tiêu đề ngày làm trong báo cáo nhiều ngày, không mặc định ngày gửi.
4. **Thời lượng và loại sự kiện:** OT, nghỉ, đi trễ / về sớm phải khớp lời báo; định dạng không rõ cần kiểm tra.
5. **Trùng lặp:** đối chiếu cùng người, ngày và loại; không cộng đôi do AI lặp hoặc tin trích dẫn.
6. **Phân nhóm:** nhãn CTV được xét trong phạm vi người liên quan; không lan từ một dòng sang cả báo cáo.

## Bản Excel và trách nhiệm phê duyệt

`1_TIN_NHAN_GOC` giữ căn cứ; `2_CHAM_CONG` và `3_TONG_KET` dành cho chính thức; `4_CAN_KIEM_TRA` giữ dòng chưa được dùng tính công; `5_CTV` tách riêng cộng tác viên. Bảng tổng quan chỉ đọc kết quả workbook; ô công thức thiếu giá trị lưu không được giả thành số 0.

Người phụ trách phải kiểm tra sheet nghi vấn, kỳ công, danh sách và trạng thái tạm trước khi chốt. Khi sửa logic hoặc danh sách, tạo phiên mới và xuất lại; file Excel cũ không tự đổi.

<!-- page -->

# 07 · Data Flow

**THEO DÕI DỮ LIỆU TỪ NGUỒN ĐẾN BÁO CÁO**

![Luồng dữ liệu với kho tin, snapshot, API AI, chỉnh sửa và Excel](diagrams/data-flow.svg)

| Dòng dữ liệu | Nội dung | Đích và quyền biến đổi |
| --- | --- | --- |
| D1 · Tin nguồn | Room ID, Message ID, người gửi, thời gian, nội dung, hash | Kho tin; thay đổi từ Chatwork được lưu phiên bản |
| D2 · Snapshot | Tin trong phạm vi, danh sách và revision, tháng báo cáo | Phiên phân tích; giữ ngữ cảnh để kiểm tra lại |
| D3 · Payload AI | Tin theo lô, metadata người gửi, gợi ý nhận diện, schema / ngữ cảnh | API nhà cung cấp đã cấu hình; rời máy / máy chủ |
| D4 · Sự kiện AI | Người, ngày, loại, phút / khoảng nghỉ, Source ID | Kết quả trung gian; chưa được coi là công đã duyệt |
| D5 · Kết quả và chỉnh sửa | Sự kiện kiểm tra, cờ nghi vấn, sửa / xác nhận / loại | Lưu theo phiên và nhật ký; không sửa tin gốc bằng AI |
| D6 · Báo cáo | Excel và dữ liệu tổng quan đọc từ workbook | Người được phép tải / lưu file |

## Ranh giới tin cậy

Người dùng gửi lệnh qua giao diện; backend giữ khóa dịch vụ và quyết định nghiệp vụ. AI chỉ nhận payload cần thiết cho lô xử lý. Danh sách nhân viên chính thức được dùng ở backend để đối chiếu; không mô tả nhầm rằng toàn bộ master nhân sự luôn được gửi cho AI.

Local và Cloud có kho riêng. Không có đường tự sao chép dữ liệu giữa hai môi trường. Chuyển danh sách bằng file là thao tác chủ động; phải bảo vệ file này như dữ liệu nhân sự. File Excel đã tải nằm ngoài chính sách dọn dữ liệu của Cloud.

<!-- page -->

# 08 · Mô hình dữ liệu thực tế

## Local · SQLite

| Thực thể lưu trữ | Nội dung chính và quan hệ |
| --- | --- |
| `messages`, `message_versions` | Tin hiện tại, hash và các phiên bản sửa; liên kết bằng định danh tin |
| `sync_history` | Kết quả / mốc đồng bộ để theo dõi vận hành |
| `config` | Thiết lập; registry nằm trong cấu hình có version / revision |
| `export_sessions` | Kỳ báo cáo, snapshot và trạng thái phiên |
| `ai_results` | Dữ liệu AI / kết quả xử lý gắn với phiên |
| `corrections` | Chỉnh sửa gắn với sự kiện và phiên |
| `action_events` | Nhật ký thao tác nghiệp vụ |

## Cloud · PostgreSQL

| Thực thể lưu trữ | Nội dung chính và quan hệ |
| --- | --- |
| `cc_messages`, `cc_message_versions` | Khóa tin theo `(room_id, message_id)`; lịch sử sửa |
| `cc_settings` | Cấu hình và danh sách nhân viên có revision |
| `cc_sessions` | Snapshot, checkpoint, raw events, results và trạng thái |
| `cc_files` | Excel, SHA256; tham chiếu `session_id` |
| `cc_leases`, `cc_actions` | Khóa tác vụ có hạn và nhật ký vận hành |
| `cc_auth_sessions`, `cc_login_attempts` | Phiên xác thực và kiểm soát thử đăng nhập |

## Khác biệt so với tài liệu tham chiếu

PDF v1.0 đề xuất các bảng `employees`, `employee_aliases`, `attendance_results`, `attendance_corrections`. Bản hiện hành lưu registry trong cấu hình và dùng cấu trúc phiên riêng cho Local / Cloud. Các bảng trong PDF vì vậy là thiết kế đề xuất, không được liệt kê như schema đã triển khai.

Registry gồm ID ổn định, mã, họ tên, tên thường dùng, Chatwork account ID và trạng thái. Quan hệ logic là **tin → snapshot phiên → sự kiện → chỉnh sửa / kiểm tra → workbook**. Tên hiển thị không thay thế ID; thay đổi registry không viết lại ngữ cảnh phiên cũ.

<!-- page -->

# 09 · Bảo mật và vận hành

## Kiểm soát được triển khai và trách nhiệm vận hành

| Phạm vi | Cơ chế / yêu cầu |
| --- | --- |
| Cloud | Đăng nhập quản trị, phiên xác thực, kiểm soát thử đăng nhập; TOTP khi được bật |
| Khóa dịch vụ | Giữ và xử lý ở backend; không đưa vào JavaScript, ảnh hoặc repository |
| Tài nguyên giao diện | Tách tài nguyên đăng nhập công khai và workspace cần xác thực |
| Local | Máy chủ localhost; bảo vệ tài khoản Windows, thiết bị và thư mục dữ liệu |
| Truy vết | Snapshot, phiên bản tin, chỉnh sửa và nhật ký thao tác |
| Phân phối | Bộ EXE sạch, không mang database, khóa hoặc danh sách thật của máy phát hành |

Mã HTML/CSS/JavaScript mà trình duyệt sử dụng vẫn có thể được xem sau khi truy cập. Đưa logic nghiệp vụ về backend làm giảm phần xử lý lộ ở client, không tạo khả năng “ẩn tất cả”. Minify và EXE không thay thế xác thực, phân quyền, cập nhật và bảo vệ máy chủ. Đây không phải chứng nhận hệ thống không thể bị tấn công.

## Sao lưu và lưu giữ

**Local:** người vận hành sao lưu database và dữ liệu cần giữ trước khi cập nhật hoặc chuyển máy; nghiệm thu khôi phục trên thư mục thử riêng. Gói cập nhật sạch không phải bản sao lưu.

**Cloud:** tác vụ có kiểm tra secret thực hiện chính sách dọn 3 tháng lịch. Tin tính theo thời gian gửi; phiên / file theo thời điểm tạo. Phiên đang giữ khóa có thể được hoãn dọn. Lần Cron hợp lệ đầu tiên có thể xóa dữ liệu cũ; không giả định có bản sao lưu tự động trước khi xóa. File đã tải và dữ liệu Local không bị tác vụ này xóa.

## Trước khi dùng dữ liệu thật

Chốt nơi lưu chính, quyền quản trị, nhà cung cấp AI và điều khoản xử lý dữ liệu; kiểm tra HTTPS, MFA và biến môi trường của triển khai thực tế. Bố trí người nhận cảnh báo và lịch thử khôi phục. Các cơ chế mã nguồn không chứng minh hạ tầng đang được cấu hình đúng hoặc đủ yêu cầu pháp lý của công ty.

<!-- page -->

# 10 · Kế hoạch pilot và nghiệm thu

## Lộ trình 03 tháng — đề xuất

| Giai đoạn | Đầu việc | Điều kiện chuyển giai đoạn |
| --- | --- | --- |
| Tháng 1 · Chuẩn bị | Chọn môi trường; hoàn thiện registry; duyệt dữ liệu và API; đo quy trình thủ công | Bộ mẫu được nhân sự gắn nhãn; kết nối và chuyển máy đạt |
| Tháng 2 · Chạy song song | Xuất thử cùng kỳ với cách cũ; review từng sai lệch; ghi nhận thời gian / usage | Sai lệch được phân loại; không cộng công thiếu căn cứ |
| Tháng 3 · Đánh giá | Kiểm tra phục hồi, bảo mật, chi phí và bàn giao; quyết định triển khai tiếp | Biên bản nghiệm thu và đầu mối vận hành được xác nhận |

## Tiêu chí nghiệm thu đề nghị

| Nhóm | Tiêu chí và bằng chứng cần lưu |
| --- | --- |
| Nhân sự | Thiếu danh sách bị chặn; tên trùng giữ để xác nhận; chính thức / CTV đúng theo người |
| Nghiệp vụ | Tin nhiều ngày dùng ngày làm; thời lượng và trùng lặp được đối chiếu; dòng nghi vấn không vào tổng |
| Truy vết | Mọi dòng dùng tính công trong tập nghiệm thu có Source ID và giải thích được |
| Bàn giao | 5 sheet đúng vai trò; tổng được đối chiếu với mẫu đã gắn nhãn |
| Vận hành | Thử bỏ lỡ lịch, lỗi mạng / quota, tiếp tục phiên, chuyển máy và khôi phục sao lưu |
| Giao diện | Mở được các trang trên desktop / điện thoại; không tràn ngang trong kịch bản kiểm tra |

## Đo lường và phân công

Nhân sự chuẩn bị đáp án chuẩn và duyệt kết quả. Kỹ thuật vận hành, xử lý lỗi và giữ bằng chứng; ban quản lý duyệt chi phí, dữ liệu và mức chấp nhận. Người thực hiện không tự gắn nhãn mọi kết quả AI là đúng.

Theo dõi: tỷ lệ đúng người–ngày–loại–thời lượng trên tập đã gắn nhãn; số dòng còn nghi vấn; số sai lệch cộng công; phút xử lý mỗi kỳ; số tin bỏ lỡ; số lần lỗi; chi phí API / phiên và tổng pilot. Mục tiêu định lượng cần chốt sau baseline, không công bố phần trăm chính xác hoặc ROI chưa được đo.

**Dừng / điều chỉnh** khi phát hiện truy cập trái phép, gửi dữ liệu chưa được duyệt, sai lệch công không giải thích được, thiếu nguồn quan trọng hoặc vượt ngân sách được phép.

<!-- page -->

# 11 · Thiết kế và nguồn tham khảo

## Nguyên tắc sắp xếp website

Tham khảo Linear về tổ chức công việc theo giai đoạn và Notion về đưa nhiệm vụ cùng thông tin liên quan vào một không gian. Áp dụng cho AttendSift AI: hành động chính rõ, quy trình ba bước ở Tổng quan, bảng đối chiếu có trọng tâm, chi tiết mở khi cần và các khối cuối trang cân bằng. Đây là diễn giải thiết kế, không sao chép giao diện hoặc tuyên bố “top 2” theo một bảng xếp hạng. [S1, S2]

Giữ nền sáng, chữ tối, vàng nhận diện `#FFCC00`; mô hình 3D tiếp tục làm điểm nhấn. Giữ nguyên các trang nghiệp vụ và ranh giới backend. Hồ sơ đề án được bàn giao riêng, không công khai ngân sách qua một route mới của ứng dụng.

## Tài liệu chính thức được đối chiếu

| Mã | Nguồn và mục đích |
| --- | --- |
| S1 | [Linear Features](https://linear.app/features) — tổ chức luồng công việc |
| S2 | [Notion Projects & Tasks](https://www.notion.com/en-gb/help/guides/getting-started-with-projects-and-tasks) — cấu trúc nhiệm vụ và ngữ cảnh |
| S3 | [Chatwork Get Messages](https://developer.chatwork.com/reference/get-rooms-room_id-messages) — giới hạn 100 tin |
| S4 | [OpenAI API Pricing](https://developers.openai.com/api/docs/pricing) — API tính theo dịch vụ / mức sử dụng |
| S5 | [Gemini API Pricing](https://ai.google.dev/gemini-api/docs/pricing) — free / paid, model và quota |
| S6 | [Gemini API Terms](https://ai.google.dev/gemini-api/terms) — điều kiện dữ liệu với Unpaid Services |
| S7 | [Vercel Hobby Plan](https://vercel.com/docs/plans/hobby) — phạm vi sử dụng gói hosting |

Nguồn online được truy cập trong đợt biên soạn ngày 21/10/2026; giá và điều khoản cần kiểm tra lại lúc mua / triển khai. Nguồn nội bộ: README, kiến trúc, schema, dịch vụ export / registry / validation, tài liệu retention và báo cáo EXE trong repository. PDF tham chiếu: `He_thong_cham_cong_Chatwork_User_System_Data_Flow.pdf`, 17 trang; ảnh ngân sách / mục lục do người đề xuất cung cấp.

## Các điểm cần chốt khi phê duyệt

Môi trường dữ liệu chính; danh sách nhân viên và người có quyền duyệt; nhà cung cấp AI; baseline và ngưỡng nghiệm thu; ngân sách API / hạ tầng thực tế; người quản lý khóa, sao lưu và sự cố. Phần 700.000 VNĐ chưa phân bổ chỉ được giải ngân khi có hạng mục và phê duyệt bổ sung.

**Đầu ra hồ sơ:** bản Markdown có thể quản lý phiên bản, HTML để xem / in, PDF để trình duyệt và Word để chỉnh sửa. Các sơ đồ mô tả hệ thống, không chứa token hoặc dữ liệu nhân sự thật.
