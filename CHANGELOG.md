# Thay đổi bản chính thức

## Khi AI đọc sai một tin — 27/12/2026

- Đo xem cái sai của AI có lọt vào bảng công không: `tools/measure_ai_errors.py` cho AI mô phỏng trả lời sai đúng một chỗ trên tin giả lập. Trước khi sửa, câu nói tự do lọt 46,8% và 63,1% ở bộ câu để riêng; nay 0 trên 7.200 và 0 trên 4.800. Câu theo mẫu giảm từ 7 tin xuống 0 trên 4.854. Tin về dự định, câu hỏi hoặc nhắc hai người giảm từ 21,5% xuống 0 trên 2.600.
- Một dòng chỉ được cộng khi tin nguồn nói tới đúng việc, đúng số phút và đúng ngày. Không đủ thì chờ người duyệt.
- Tin báo công mà chưa có dòng nào thì thêm một dòng chờ kiểm tra, để giờ công không biến mất trong im lặng.
- Đọc đúng "làm thêm 2 tiếng", "2 tiếng rưỡi", "OT 17h30-19h", "OT 2h 30p", "Oanh: OT 3h", "mỗi bạn 1h30 OT", "(14/10)", "ngày 14.10". Trước đây các câu này bị bỏ qua, bị đọc sai hoặc luôn phải hỏi lại.
- Hỏi lại tăng ca ghi ngày chưa tới, "hôm nay" trong tin gửi sau nửa đêm, và câu là lời xin, câu hỏi, phủ định hay đã hủy.
- Người chỉ được nhắc tới ("Chị An duyệt cho Bình OT 2h") không còn được tính giờ thay người làm.
- Phân tích nhanh hơn: đối chiếu một kỳ 1.500 tin giả lập mất khoảng 13 giây, bản trước mất từ 29 đến 39 giây trên cùng một máy, chưa kể thời gian gọi AI.
- Nhiều tin hơn phải chờ duyệt so với bản trước. Phiên cũ giữ nguyên kết quả; tạo phiên mới để dùng quy tắc mới. Chưa triển khai lên Vercel và chưa đóng gói lại EXE.
- Bảng trước/sau, luật mới và giới hạn: [docs/DO_LOI_AI.md](docs/DO_LOI_AI.md).

## Trang GitHub — 05/12/2026

- Thêm logo, banner đầu README tiếng Việt và tiếng Anh, và ảnh xem trước 1280 × 640 cho repository, theo màu vàng `#ffcc00` và mực `#202632` của giao diện. Nguồn SVG, cách dựng lại và cách đặt ảnh xem trước: [docs/images/brand/README.md](docs/images/brand/README.md).
- `tools/build_readme_assets.py --brand` dựng lại bộ ảnh này mà không đổi ảnh trong `docs/images/story/`.
- Đường dẫn clone và báo lỗi trong README trỏ tới repository `AttendSift-AI` mới trên GitHub.

## Đọc tổng quan file Excel — 05/12/2026

- File Excel hỏng hoặc khác thường không còn làm máy chủ trả lỗi 500 khi hiện bảng tổng quan. Cả bốn đường dẫn trả mã 400 và không ghi lỗi máy chủ; bản Local kèm thông báo "File Excel không hợp lệ.", bản Cloud kèm thông báo chung "Dữ liệu hoặc cấu hình không hợp lệ.".
- Kiểm tra gói trước khi phân tích: mỗi phần chỉ được lưu thẳng hoặc nén deflate, và phải chứa đúng kích thước và checksum đã khai báo. Trước đây một file 1 MB làm máy chủ giải nén 1 GiB và dùng khoảng 2 GiB bộ nhớ.
- Chặn file có khai báo DTD (`<!ENTITY`, `<!ATTLIST`, `<!ELEMENT`, `<!NOTATION`) và file khai báo bảng mã ngoài sáu bảng mã mà trình phân tích XML tự đọc. Trước đây với expat 2.6.0 đi kèm Python 3.11.9: một file 57 KB làm dừng tiến trình máy chủ (CVE-2024-8176); một file 8 KB dùng 640 MiB bộ nhớ; một file 393 KB bắt mọi yêu cầu khác chờ khoảng 5 giây (CVE-2026-45186).
- Chữ lấy từ file không còn ở lại trong bộ nhớ tiến trình qua cảnh báo của openpyxl và Pillow, kho bảng mã của Python hay bộ nhớ đệm biểu thức chính quy.
- Đọc đúng workbook ghi theo luồng (sheet không khai báo kích thước hoặc chỉ khai báo ô A1). Giới hạn 30.000 dòng × 100 cột áp vào phần đọc được.
- Số quá lớn và tổng ngày nghỉ CTV bị tràn được ghi là chưa biết, thay vì gây lỗi 500 hoặc trả `Infinity`.
- Bảng trước/sau, kiểm chứng và giới hạn còn lại: [docs/DOC_TONG_QUAN_EXCEL_2026-12-05.md](docs/DOC_TONG_QUAN_EXCEL_2026-12-05.md).

## Công cụ kiểm tra giao diện — 04/12/2026

- Sửa lỗi đọc tổng quan file Excel: sheet có ít hơn bốn dòng (không có dòng tiêu đề) làm hàm báo lỗi và bản Cloud trả 500; nay sheet đó được đọc là không có người. Thêm một kiểm thử.
- Biểu mẫu Nhân viên: bốn ô một dòng nằm trên một hàng, ô "Tên thường dùng" chiếm trọn hàng bên dưới thay vì đứng lẻ ở một phần tư chiều rộng.
- Cập nhật `tools/verify_dashboard_ui.py`, `verify_people_summary_ui.py` và `verify_responsive_workflows.py` theo giao diện hiện tại (khối thu gọn, thẻ thống kê, bố cục biểu mẫu). Cả mười một công cụ `tools/verify_*.py` đạt.
- Nguyên nhân từng lỗi và phép kiểm tra đã đổi: [docs/THIET_KE_GIAO_DIEN.md](docs/THIET_KE_GIAO_DIEN.md#9-kiểm-chứng).

## Giao diện làm việc — 04/12/2026

- Xếp điều hướng theo quy trình: Tổng quan; 1 Nhân viên, 2 Đồng bộ, 3 Xuất công; Lịch sử, Thiết lập. Thanh dưới trên điện thoại theo cùng thứ tự.
- Đầu trang và tiêu đề thẻ trình duyệt hiện tên trang đang mở; mỗi trang còn một tiêu đề cấp 1.
- Sửa lỗi mục điều hướng không được tô ở lần bấm đầu từ Tổng quan, và lỗi trang chức năng hiện bên dưới Tổng quan trên điện thoại.
- Tổng quan: một nút chính cùng hàng với câu tóm tắt; bốn số liệu xếp thành cột cạnh khối minh họa.
- Một phông giao diện, cỡ chữ từ 11px, nhãn tiếng Việt thay nhãn trang trí tiếng Anh; nút phụ và ô nhập có viền đạt 3:1.
- Thêm lớp `workspace-shell.css` / `workspace-shell.js`, biến dùng chung trong `brand-theme.css`, công cụ `tools/preview_ui.py` và kiểm thử ràng buộc.
- Không đổi logic phân tích, API, ID điều khiển hay định dạng Excel. Chưa triển khai lên Vercel và chưa đóng gói lại EXE.
- Chi tiết, số đo trước/sau và tài liệu tham khảo: [docs/THIET_KE_GIAO_DIEN.md](docs/THIET_KE_GIAO_DIEN.md).

## Cloud, Windows và tài liệu — 18/10/2026

- Đưa Neural Terminal lên Cloud, bổ sung adapter dữ liệu và bảng tổng đọc workbook đã lưu, có kiểm tra hash.
- Sửa nhận diện hostname Vercel và cấu trúc requirements để hosting đọc trực tiếp dependency ở file gốc.
- Giải thích điều kiện tạo bản tạm, chặn thao tác chưa xác nhận ở biểu mẫu và hiển thị lỗi riêng.
- Đóng gói EXE và bộ chạy trình duyệt dự phòng; kiểm tra cửa sổ WebView2 nhúng chưa đạt trong môi trường đóng gói.
- Viết lại README Việt/Anh với ví dụ tin nguồn → kết quả, đường chạy EXE đúng và phạm vi Cloud hiện tại. Công bố bản ghi 429 test đạt cùng giới hạn nghiệm thu; bỏ điểm tự chấm 9/10 khỏi tài liệu rà soát.

## Giao diện V6.2 — 17/10/2026

- Giữ Neural Terminal, bỏ chế độ 02 / Operations Room.
- Tổng quan đọc nhân viên chính thức từ Chấm công/Tổng kết và CTV từ sheet CTV của Excel; có chọn file để hiển thị.
- Không đổi logic phân tích, phân loại, xác nhận hoặc xuất chấm công. Hai endpoint mới chỉ đọc workbook để hiển thị, không lưu file tải lên.
- Có lựa chọn phiên rõ ràng; bỏ tự chọn lại phiên theo danh sách nhân viên.
- Gom tài liệu hiện hành, bỏ mô tả trùng và báo cáo cũ khỏi cây nguồn công khai.
- Phiên bản lõi tiếp tục theo file VERSION.
