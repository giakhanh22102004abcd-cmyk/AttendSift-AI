# Thiết kế lại giao diện làm việc — 04/12/2026

Tài liệu này mô tả lần rà soát và chỉnh giao diện web của AttendSift AI (bản Windows Local và bản Cloud): vấn đề tìm thấy, nguyên tắc áp dụng, thay đổi đã làm, kết quả kiểm chứng và tài liệu thiết kế web dùng làm căn cứ. Ảnh trong tài liệu dùng dữ liệu giả lập.

## 1. Tóm tắt

Lần này chỉ thay đổi lớp trình bày. Mã xử lý chấm công, API, ID điều khiển, bảng màu thương hiệu và mô hình 3D được giữ nguyên. Ngoại lệ: một lỗi ở hàm đọc tổng quan file Excel được sửa khi đưa bốn công cụ kiểm tra trình duyệt trở lại trạng thái đạt ([mục 9](#9-kiểm-chứng)).

| Hạng mục | Trước | Sau |
| --- | --- | --- |
| Thứ tự điều hướng | Tổng quan, Đồng bộ, Xuất công, Lịch sử, Thiết lập, Nhân viên | Tổng quan · **Quy trình:** 1 Nhân viên, 2 Đồng bộ, 3 Xuất công · **Tra cứu và thiết lập:** Lịch sử, Thiết lập |
| Tiêu đề cấp 1 nhìn thấy trên một trang | 2 (3 ở Tổng quan trên điện thoại) | 1 |
| Tiêu đề thẻ trình duyệt | Cố định, hai bản đặt tên khác nhau | `<Tên trang> · AttendSift AI` |
| Chữ nhỏ hơn 11px | 360 trên 1.659 phần tử chữ, nhỏ nhất 7px | 20 trên 1.598, nhỏ nhất 9px (một dòng gợi ý trong vòng tròn thao tác) |
| Chữ dùng phông monospace | 270 phần tử | 20 (chỉ còn một ký hiệu trang trí) |
| Viền nút phụ | `rgba(217,224,232,0.11)`, gần như vô hình | `#808d9f`, tương phản 3,37:1 trên nền trắng |
| Tổng quan trên điện thoại | Trang chức năng hiện tiếp bên dưới Tổng quan | Chỉ một màn hình tại một thời điểm |

Số liệu đo trên 24 màn hình: 6 trang × 2 bản (Local, Cloud) × 2 độ rộng (1440px, 390px). Cách đo ở [mục 9](#9-kiểm-chứng).

![Tổng quan trước khi sửa](images/redesign-before-overview.png)

![Tổng quan sau khi sửa](images/redesign-after-overview.png)

## 2. Phạm vi và ràng buộc

Phạm vi là giao diện làm việc sau đăng nhập: khung điều hướng, tiêu đề, trang Tổng quan và năm trang chức năng (Nhân viên, Đồng bộ, Xuất công, Lịch sử, Thiết lập), trên máy tính và điện thoại.

Các ràng buộc được giữ:

- **Không đổi hành vi.** Không sửa mã xử lý phía máy chủ, API, cấu trúc dữ liệu, logic phân tích hay xuất Excel. Hai tệp Python được sửa chỉ để thêm tên tệp mới vào danh sách tài nguyên. Ngoại lệ duy nhất là một lỗi ở hàm đọc tổng quan file Excel (`src/app/workbook_view.py`), tìm thấy khi sửa các công cụ kiểm tra và được sửa cùng lúc; xem [mục 9](#9-kiểm-chứng). Mọi ID điều khiển và thuộc tính `data-section` giữ nguyên để các kiểm thử và `src/app/launcher.py` vẫn dùng được.
- **Giữ bảng màu.** Nền sáng, vàng `#FFCC00`, chữ tối theo [GOLD_THEME.md](GOLD_THEME.md). Không thêm họ màu mới.
- **Giữ các kích thước đã kiểm chứng.** Ô nhập cao 52px (48px trên điện thoại), nút quy trình cao tối thiểu 48px, khối minh họa cao tối đa 400px (260px trên điện thoại).
- **Giữ thuật ngữ sản phẩm.** "5D" trong "Xem mô phỏng 5D" và "Tùy chọn mô hình 5D" là tên tính năng nên không đổi.
- **Một nguồn cho hai bản.** Sửa trong `static/`, rồi chạy `python tools/sync_cloud_ui.py` để tạo bản Cloud.

Trang đăng nhập, MFA và khôi phục mật khẩu không nằm trong lần này.

## 3. Phương pháp

1. **Đọc mã và tài liệu hiện có** để biết các ràng buộc đã được kiểm thử ghim lại.
2. **Chụp và đo bản gốc** bằng trình duyệt tự động (Microsoft Edge không giao diện, dữ liệu giả lập): cỡ chữ, phông, số tiêu đề, thứ tự điều hướng, màu viền, tràn ngang.
3. **Đối chiếu với tài liệu tham khảo** ở [mục 12](#12-tài-liệu-tham-khảo) để xếp hạng vấn đề.
4. **Sửa trong một lớp mới nạp sau cùng** (`workspace-shell.css`, `workspace-shell.js`), dùng biến dùng chung thay cho giá trị viết tay.
5. **Đo lại và chạy toàn bộ kiểm thử.** Mỗi công cụ kiểm tra báo lỗi đều được chạy lại trên bản gốc để tách lỗi có sẵn khỏi lỗi mới.

## 4. Kết quả rà soát

| # | Vấn đề | Bằng chứng trên bản gốc | Căn cứ | Cách xử lý |
| --- | --- | --- | --- | --- |
| 1 | Điều hướng không theo thứ tự công việc | Thanh bên xếp Nhân viên ở cuối, trong khi khối quy trình ngay trên trang ghi bước 01 là chuẩn bị nhân sự | GOV.UK: Step by step navigation, Complete multiple tasks; NN/g: nhất quán | Xếp lại theo quy trình, đánh số 1–3, tách nhóm tra cứu |
| 2 | Người dùng không biết đang ở trang nào | Đầu trang luôn ghi "CHAMCONG / CHATWORK"; nhãn trang bị ẩn; tiêu đề thẻ không đổi | NN/g: hiển thị trạng thái hệ thống; WCAG 2.4.2 Page Titled | Đầu trang ghi "Chấm công từ Chatwork / Tên trang"; tiêu đề thẻ đổi theo trang |
| 3 | Mục điều hướng không được tô ở lần bấm đầu | Bấm từ Tổng quan sang một trang chức năng: không mục nào mang lớp `active` | NN/g: hiển thị trạng thái hệ thống | Xác định trang hiện tại từ vùng đang hiển thị |
| 4 | Hai tiêu đề cấp 1 trên mỗi trang | Đo được 2 thẻ `h1` nhìn thấy, 3 trên điện thoại | Thông lệ cấu trúc tiêu đề: một tiêu đề cấp 1 cho mỗi trang (WCAG không bắt buộc) | Tên sản phẩm ở đầu trang không còn là `h1` |
| 5 | Chữ quá nhỏ, nhãn trang trí tiếng Anh | 360 phần tử dưới 11px, nhỏ nhất 7px; 270 phần tử dùng Consolas giãn chữ; nhãn như "NEURAL DATA FLOW / ARCHITECTURE VISUALIZATION" | NN/g: dùng ngôn ngữ của người dùng, thiết kế tối giản | Một phông giao diện; sàn 11px; nhãn tiếng Việt |
| 6 | Tổng quan lặp thao tác | Ba nút hành động nằm ngay trên khối quy trình có đúng ba đích đó | NN/g: thiết kế tối giản | Giữ một nút chính, đặt cùng hàng với câu tóm tắt |
| 7 | Thẻ số liệu chiếm chỗ | Bốn thẻ xếp 2×2, phần lớn diện tích trống, đẩy bảng nhân viên xuống dưới | NN/g và Carbon: bảng dữ liệu là nơi người dùng tìm, so sánh, thao tác | Xếp bốn số thành một cột hẹp cạnh khối minh họa |
| 8 | Nút phụ không giống nút | Trên trang chức năng viền là `rgba(217,224,232,0.11)`; "Nhập người mới" trông như chữ thường. Trên Tổng quan, ô chọn phiên, ô tìm và nút lọc dùng viền `#d9e0e8` (1,33:1) | WCAG 1.4.11 Non-text Contrast | Viền 1px `#808d9f` cho nút phụ, ô chọn, ô tìm và nút lọc |
| 9 | Viền ô nhập thiếu tương phản trên nền trang | `#8794a5` trên `#f5f7fa` đạt 2,87:1 | WCAG 1.4.11 (cần 3:1) | Đổi thành `#808d9f`: 3,14:1 |
| 10 | Điện thoại hiện hai màn hình cùng lúc | Ở 390px, trang chức năng vẫn hiển thị bên dưới Tổng quan (cả Local và Cloud) | NN/g: nhất quán | Ẩn hẳn vùng chức năng khi đang ở Tổng quan |

WCAG không quy định cỡ chữ tối thiểu. Mốc 11px ở dòng 5 là quyết định của lần thiết kế này, không phải yêu cầu của chuẩn.

Dòng 3 là lỗi có sẵn do hai đoạn mã cùng cập nhật trạng thái điều hướng. Thuộc tính `aria-current` vẫn đúng, chỉ phần tô màu bị mất. Ảnh dưới cho thấy trước khi sửa, mục "Nhân viên" chỉ có viền tiêu điểm chứ không được tô.

![Trang Nhân viên trước khi sửa](images/redesign-before-employees.png)

![Trang Nhân viên sau khi sửa](images/redesign-after-employees.png)

## 5. Nguyên tắc thiết kế

1. **Điều hướng đi theo công việc.** Thứ tự mục trùng với thứ tự người phụ trách chấm công làm việc: chuẩn bị danh sách, đồng bộ tin, đối chiếu và xuất. Các trang tra cứu đứng riêng.
2. **Luôn biết mình đang ở đâu.** Mục đang chọn, dòng ngữ cảnh ở đầu trang, tiêu đề cấp 1 và tiêu đề thẻ cùng nói một tên trang.
3. **Một hành động chính cho mỗi màn hình.** Chỉ nút chính có nền vàng. Nút phụ có viền, nền trắng.
4. **Dữ liệu trước, trang trí sau.** Số liệu và bảng nhân viên được ưu tiên diện tích. Mô hình 3D là điểm nhấn, không lấn chỗ nội dung.
5. **Chữ đọc được, viền nhìn thấy.** Chữ thường đạt tối thiểu 4,5:1, viền điều khiển đạt tối thiểu 3:1, cỡ chữ không dưới 11px.
6. **Kết quả AI đi kèm bằng chứng.** Các khối có sẵn như "Bằng chứng / Diễn giải kết quả" và "Cần người kiểm tra" được giữ và đặt nhãn tiếng Việt, theo hướng dẫn của Microsoft HAX và Google PAIR về giải thích kết quả và để người dùng sửa lại.
7. **Dùng biến dùng chung.** Màu, cỡ chữ, khoảng cách và bo góc lấy từ một bảng biến, để lần chỉnh sau không phải dò từng tệp.

## 6. Kiến trúc thông tin

| Nhóm | Mục | Trang | Vai trò |
| --- | --- | --- | --- |
| — | Tổng quan | Tổng quan chấm công | Tình trạng phiên, quy trình ba bước, bảng nhân viên |
| Quy trình | 1 · Nhân viên | Nhân viên | Chuẩn bị danh sách chính thức và tên thường dùng |
| Quy trình | 2 · Đồng bộ | Đồng bộ tin nhắn | Lấy tin nguồn từ Chatwork theo kỳ |
| Quy trình | 3 · Xuất công | Xuất chấm công | Phân tích, rà soát dòng nghi vấn, tải Excel |
| Tra cứu và thiết lập | Lịch sử | Lịch sử hành động | Xem lại thao tác đã làm |
| Tra cứu và thiết lập | Thiết lập | Thiết lập | Kết nối Chatwork, AI, lịch chạy |

Trên điện thoại, thanh dưới giữ đúng thứ tự này; nhãn nhóm và số bước chỉ hiện từ 1001px trở lên.

![Tổng quan trên điện thoại, trước và sau](images/redesign-mobile-before-after.png)

## 7. Hệ thống thiết kế

Biến dùng chung khai báo trong `static/brand-theme.css`. Lớp `static/workspace-shell.css` nạp sau cùng và chỉ dùng các biến này.

| Nhóm | Biến | Giá trị |
| --- | --- | --- |
| Viền điều khiển | `--line-strong` | `#808d9f` |
| Tiêu điểm bàn phím | `--focus` | `#886800` |
| Phông | `--font-ui` | Segoe UI, phông hệ thống |
| Cỡ chữ | `--text-xs` … `--text-xl` | 12, 13, 15, 18, 28px |
| Khoảng cách | `--space-1` … `--space-6` | 4, 8, 12, 16, 24, 32px |
| Bo góc | `--radius-s`, `--radius-m`, `--radius-l` | 8, 12, 16px |
| Đổ bóng | `--shadow-1`, `--shadow-2` | Hai mức |

Tỷ lệ tương phản tính theo công thức của WCAG 2.2:

| Cặp màu | Trên nền trắng `#ffffff` | Trên nền trang `#f5f7fa` | Ngưỡng |
| --- | --- | --- | --- |
| Chữ chính `#202632` | 15,17 | 14,13 | 4,5 |
| Chữ phụ `#566171` | 6,28 | 5,85 | 4,5 |
| Chữ nhấn `#806000` | 5,85 | 5,45 | 4,5 |
| Tiêu điểm `#886800` | 5,21 | 4,86 | 3 |
| Viền điều khiển `#808d9f` (mới) | 3,37 | 3,14 | 3 |
| Viền điều khiển `#8794a5` (cũ) | 3,08 | 2,87 | 3 |
| Chữ `#211a00` trên nút vàng `#ffcc00` | 11,46 | — | 4,5 |
| Chữ `#684f00` trên mục đang chọn `#fff5cb` | 7,08 | — | 4,5 |

Đường phân cách `#d9e0e8` (1,33:1) dành cho việc chia khối và cho điều khiển đang bị vô hiệu. Ba thẻ bước quy trình và các tab chưa chọn ở Tổng quan vẫn dùng viền mảnh; chúng được nhận ra nhờ số bước, mũi tên và vị trí. Vàng `#ffcc00` trên nền trắng chỉ đạt 1,51:1 nên không dùng làm màu chữ.

## 8. Thay đổi theo màn hình

**Khung chung**

- Thanh bên có nhãn nhóm, số bước và dòng mô tả sản phẩm bằng tiếng Việt.
- Đầu trang hiện "Chấm công từ Chatwork / Tên trang". Trên điện thoại, đầu trang mang ký hiệu và tên sản phẩm vì không có thanh bên.
- Mục đang chọn mang `aria-current="page"`; liên kết bỏ qua điều hướng trỏ tới đúng vùng đang hiển thị.

**Tổng quan**

- Câu tóm tắt phiên và nút "Tạo / xuất bảng công" nằm trên một hàng. Hai nút trùng với khối quy trình được bỏ; đích của chúng vẫn có ở bước 01 và 02.
- Bốn số liệu chính xếp thành cột hẹp, nhãn bên trái, số bên phải (từ 1251px).
- Nhãn trạng thái dữ liệu giả lập là một huy hiệu riêng, dễ nhận ra.
- Ô chọn phiên, ô chọn nguồn, ô tìm người, nút lọc và nút "Tạm dừng" có cùng màu viền với nút phụ ở các trang chức năng.
- Nhãn tiếng Anh trong khối minh họa và bảng số liệu đổi sang tiếng Việt, ví dụ "SƠ ĐỒ MINH HỌA / LUỒNG DỮ LIỆU", "01 / TIN NGUỒN", "04 / CẦN NGƯỜI KIỂM TRA".

**Trang chức năng**

- Tiêu đề trang dùng một cỡ chữ; đoạn mô tả 15px.
- Nút phụ có viền và nền trắng. Bảng "Trạng thái thao tác" dùng nhãn tiếng Việt.
- Biểu mẫu Nhân viên: bốn ô một dòng (mã, họ tên, ngày chính thức, Chatwork ID) nằm trên một hàng từ 1440px, hai cột từ 1001px và một cột trên màn hình hẹp hơn. Ô "Tên thường dùng" chiếm trọn hàng bên dưới, cách nhãn của nó 6px. Trước đây ô này là ô thứ năm trong lưới bốn cột nên đứng lẻ ở một phần tư chiều rộng.

**Điện thoại**

- Thanh dưới theo thứ tự quy trình, chữ 11px.
- Ở Tổng quan không còn hiện trang chức năng bên dưới.

## 9. Kiểm chứng

Môi trường: Windows 11, Python 3.11, Microsoft Edge không giao diện, dữ liệu giả lập, ngày 04/12/2026.

| Phép kiểm tra | Kết quả |
| --- | --- |
| `python -B -m pytest -q -p no:cacheprovider` | **614 đạt, 2 bỏ qua.** Bản gốc: 604 đạt, 2 bỏ qua |
| `python -m cloud.asset_policy` | Đạt |
| `python tools/check_documentation.py` | Đạt |
| `python tools/check_release_encoding.py .` | Đạt |
| `python tools/release_audit.py .`, `python tools/privacy_audit.py .` | Đạt trên bản sao không kèm `.venv` (447 tệp) |
| `python tools/check_repository_layout.py` | Không chạy được: thư mục làm việc không phải kho git |
| Tràn ngang và lỗi JavaScript, 24 màn hình | Không có |
| Mười một tệp `tools/verify_*.py` (trình duyệt) | **Cả mười một đạt.** Bốn công cụ không đạt khi chạy trên bản gốc (bảng bên dưới); bảy tệp còn lại không được chạy trên bản gốc |

Mười ca pytest tăng thêm gồm ba ca so khớp tài nguyên cho ba tệp mới vào danh sách đồng bộ, sáu ca trong `tests/test_workspace_shell_contract.py` và một ca cho lỗi đọc file Excel nêu dưới đây. Hai công cụ kiểm tra phát hành báo các tệp `.exe` của môi trường ảo nếu chạy thẳng trong thư mục có `.venv`; đó là lý do chúng được chạy trên bản sao.

Số đo trước và sau, cộng trên 6 trang của mỗi cấu hình:

| Cấu hình | Chữ dưới 11px (trước → sau) | Chữ monospace (trước → sau) | Tiêu đề cấp 1 nhiều nhất trên một trang (trước → sau) |
| --- | --- | --- | --- |
| Local 1440px | 77 → 5 | 74 → 5 | 2 → 1 |
| Local 390px | 103 → 5 | 61 → 5 | 3 → 1 |
| Cloud 1440px | 77 → 5 | 74 → 5 | 2 → 1 |
| Cloud 390px | 103 → 5 | 61 → 5 | 3 → 1 |

Năm phần tử còn lại ở mỗi cấu hình là dòng gợi ý 9px và ký hiệu "◎" trong vòng tròn thao tác của năm trang chức năng. Vòng tròn có kích thước cố định nên dòng gợi ý chưa thể lớn hơn.

Khối minh họa ở Tổng quan cao tối đa 391px khi đo tại 14 độ rộng từ 1001px đến 2560px trên bản Local, dưới mức trần 400px.

**Bốn công cụ từng không đạt**

Trên bản gốc chưa sửa, bốn công cụ dưới đây dừng đúng ở những dòng mà chúng dừng trên bản đã thiết kế lại, nên lỗi có từ trước. Mỗi công cụ có một nguyên nhân riêng:

| Công cụ | Nguyên nhân | Loại | Cách sửa |
| --- | --- | --- | --- |
| `verify_cloud_neural_ui.py` | Hàm `read_workbook_summary` lấy dòng tiêu đề bằng `sheet[4]`. Khi một sheet có ít hơn bốn dòng, hàm báo `IndexError`, bản Cloud trả lỗi 500 và bảng tổng kết hiện thông báo lỗi chung thay cho hướng dẫn về danh sách nhân viên | Lỗi sản phẩm | Sửa hàm trong `src/app/workbook_view.py` (dùng chung cho Local và Cloud): sheet thiếu dòng tiêu đề được đọc là không có người. Thêm một ca pytest. Công cụ giữ nguyên |
| `verify_people_summary_ui.py` | Dòng "Nguồn bảng" và hai nút đọc file nằm trong khối "Chi tiết nguồn / Excel", khối này đóng lúc mở trang. Công cụ đọc chữ đang hiển thị nên nhận chuỗi rỗng | Công cụ cũ hơn giao diện | Công cụ kiểm tra khối đóng lúc đầu rồi mở khối trước khi đọc. Sản phẩm giữ nguyên |
| `verify_dashboard_ui.py` | Số liệu nằm trong các khối thu gọn và ba thẻ "Chỉ số", "Biểu đồ", "Kết quả". Bốn họa tiết động ở bảng số liệu bị `work-overview.css` ẩn | Công cụ cũ hơn giao diện | Công cụ mở khối và chọn thẻ như người dùng. Hai phép kiểm tra dựa vào họa tiết đã ẩn được chuyển sang khối minh họa luồng dữ liệu: điểm ảnh có đổi giữa hai lần chụp, và đồng hồ hoạt ảnh không bị đặt lại khi làm mới. Thêm ba phép kiểm tra: các khối phụ đóng lúc mở trang, bốn họa tiết trong bảng số liệu không hiển thị, và khối đã mở vẫn mở sau khi sang trang khác. Sản phẩm giữ nguyên |
| `verify_responsive_workflows.py` | Biểu mẫu Nhân viên có năm ô trong lưới bốn cột; công cụ đòi cả năm ô thẳng một hàng từ 1440px | Sản phẩm và công cụ lệch nhau | Sửa bố cục trong `static/work-overview.css` ([mục 8](#8-thay-đổi-theo-màn-hình)) và đổi phép kiểm tra: bốn ô một dòng thẳng hàng, ô "Tên thường dùng" nằm dưới và rộng bằng cả hàng |

Năm cột cho năm ô đã được thử và bị loại: ở 1440px mỗi ô chỉ còn 135px, không đủ cho họ tên và ô ngày.

Ba tệp `verify_reference_console_ui.py`, `verify_cloud_mfa_ui.py` và `verify_cloud_recovery_ui.py` chưa được chạy ở lần đo đầu; lần này chúng được chạy cùng tám tệp kia và đều đạt. `verify_reference_console_ui.py` chỉ gọi lại `verify_people_summary_ui.py`, nên mười một tệp tương ứng với mười công cụ riêng biệt và tệp này chịu cùng lỗi trên bản gốc.

## 10. Giới hạn

- **Chưa triển khai.** Thay đổi mới nằm trong mã nguồn. Chưa đẩy lên Vercel và chưa đóng gói lại EXE. `ChamCong.spec` gom cả thư mục `static/` nên bản đóng gói sau sẽ có lớp mới, nhưng việc này chưa được chạy thử.
- **Một phép kiểm tra cũ không còn.** `verify_dashboard_ui.py` trước đây đo chuyển động của bốn họa tiết trong bảng số liệu. Giao diện hiện tại ẩn các họa tiết này nên phép đo được chuyển sang khối minh họa luồng dữ liệu. Nếu các họa tiết được hiện lại thì cần thêm lại phép đo riêng cho chúng.
- **Ảnh và bằng chứng sinh ra khi chạy công cụ.** Ảnh `people-summary.png`, `neural-terminal.png`, `neural-motion.gif`, `ui-*.png` và `workspace-*.png` trong `docs/images/` do hai công cụ chụp lại nên đã theo giao diện mới; `redesign-after-employees.png` được chụp lại riêng sau khi đổi biểu mẫu. Các tệp sinh ra khác không được giữ: thư mục `artifacts/` (bị git bỏ qua, không có trong bản gốc), `docs/images/dashboard-motion-preview.gif` và các tệp `DASHBOARD_5D_*.png`, `KIEM_TRA_DASHBOARD_5D.json` ở thư mục gốc đã được xóa sau khi chạy. Báo cáo của công cụ bảng điều khiển được lưu ở `docs/verification/dashboard.json`.
- **Hai đường lỗi 500 còn lại của hàm đọc tổng quan file Excel đã được sửa ngày 05/12/2026.** Đó là file không khai báo kích thước sheet (ví dụ file ghi bằng chế độ write-only của openpyxl) và file có phần XML hỏng. Lần sửa đó cũng xử lý các trường hợp khác tìm thấy khi rà soát, trong đó có một loại file làm dừng tiến trình máy chủ: xem [đọc tổng quan file Excel bất thường](DOC_TONG_QUAN_EXCEL_2026-12-05.md).
- **Chưa kiểm tra** với dữ liệu thật, trong cửa sổ WebView2, trên Safari, hay với trình đọc màn hình.
- **Tương phản** được tính cho các biến màu, không phải cho mọi trạng thái của mọi thành phần.
- **Tiêu đề thẻ và thứ tự điều hướng do JavaScript đặt** sau khi tải trang; mẫu HTML gốc vẫn mang tiêu đề cũ.
- **Ô ngày** hiển thị theo định dạng của trình duyệt (ví dụ mm/dd/yyyy) vì là điều khiển gốc.
- **Chuyển động** vẫn chạy cả khi hệ điều hành bật giảm chuyển động, trừ khi người dùng chọn "Theo hệ thống" hoặc "Tắt". Đây là thiết lập có sẵn (`data-motion-policy="full"`) và không bị đổi.
- **Ký tự xuống dòng.** Trên Windows, `tools/sync_cloud_ui.py` ghi tệp với CRLF. Sau lần đồng bộ cuối, các tệp trong `cloud/static`, `cloud/assets` và `public/static` đã được trả về kiểu xuống dòng ban đầu để không tạo khác biệt giả.

## 11. Đề xuất tiếp theo

1. Mặc định tôn trọng thiết lập giảm chuyển động của hệ điều hành (WCAG kỹ thuật C39, web.dev).
2. Đưa tiêu đề và thứ tự điều hướng vào thẳng mẫu HTML, giảm phần dựng lại bằng JavaScript sau khi tải (web.dev: Web Vitals).
3. Gộp dần các lớp CSS cũ về bảng biến dùng chung và bỏ quy tắc bị ghi đè.
4. Bổ sung sắp xếp cột và tiêu đề cố định cho bảng nhân viên (NN/g và Carbon: Data table).
5. Rà soát trang đăng nhập theo web.dev: Sign-in form best practices.
6. Cho năm người phụ trách chấm công làm thử ba bước trên dữ liệu giả lập và ghi lại chỗ vướng.

## 12. Tài liệu tham khảo

**Quy trình nhiều bước và điều hướng**

- GOV.UK Design System — [Complete multiple tasks](https://design-system.service.gov.uk/patterns/complete-multiple-tasks), [Step by step navigation](https://design-system.service.gov.uk/patterns/step-by-step-navigation), [Task list](https://design-system.service.gov.uk/components/task-list)
- Nielsen Norman Group — [Wizards: Definition and Design Recommendations](https://www.nngroup.com/articles/wizards/)

**Tính dễ dùng**

- Nielsen Norman Group — [10 Usability Heuristics for User Interface Design](https://www.nngroup.com/articles/ten-usability-heuristics/)
- Nielsen Norman Group — [Error-Message Guidelines](https://www.nngroup.com/articles/error-message-guidelines/)

**Bảng dữ liệu**

- Nielsen Norman Group — [Data Tables: Four Major User Tasks](https://www.nngroup.com/articles/data-tables/)
- IBM Carbon Design System — [Data table: Usage](https://carbondesignsystem.com/components/data-table/usage/)

**Giao diện cho sản phẩm có AI**

- Microsoft — [HAX Guidelines for Human-AI Interaction](https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/)
- Google PAIR — [People + AI Guidebook](https://pair.withgoogle.com/guidebook/chapters)
- IBM Carbon Design System — [Carbon for AI](https://carbondesignsystem.com/guidelines/carbon-for-ai/), [AI label](https://carbondesignsystem.com/components/ai-label/usage/)

**Khả năng tiếp cận**

- W3C — [WCAG 2.2: Contrast (Minimum) 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- W3C — [WCAG 2.2: Non-text Contrast 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast)
- W3C — [What's New in WCAG 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/) (Focus Not Obscured 2.4.11, Target Size 2.5.8)
- W3C — [Technique C39: prefers-reduced-motion](https://www.w3.org/WAI/WCAG22/Techniques/css/C39)
- W3C — [WAI-ARIA Authoring Practices Guide: Patterns](https://www.w3.org/WAI/ARIA/apg/patterns)
- MDN — [prefers-reduced-motion](https://developer.mozilla.org/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion)

**Hiệu năng và biểu mẫu**

- web.dev — [Web Vitals](https://web.dev/articles/vitals)
- web.dev — [prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion)
- web.dev — [Sign-in form best practices](https://web.dev/articles/sign-in-form-best-practices)

**Nguồn dự án đã dùng cho bố cục Tổng quan**

- Linear — [Features](https://linear.app/features)
- Notion — [Getting started with projects and tasks](https://www.notion.com/en-gb/help/guides/getting-started-with-projects-and-tasks)

## 13. Tệp đã thay đổi

| Tệp | Thay đổi |
| --- | --- |
| `static/workspace-shell.css` (mới) | Lớp trình bày cuối: đầu trang, điều hướng, hệ chữ, Tổng quan, nút phụ |
| `static/workspace-shell.js` (mới) | Xếp nhóm điều hướng, đồng bộ mục đang chọn, nhãn trang, tiêu đề thẻ |
| `static/brand-theme.css` | Thêm biến cỡ chữ, khoảng cách, bo góc, viền; đổi viền ô nhập |
| `static/legacy-ui.js` | Đầu trang có ngữ cảnh trang; bỏ `h1` thứ hai |
| `static/dashboard.js`, `static/operation-orb.js` | Nhãn tiếng Việt |
| `static/reference-console.js` | Gộp câu tóm tắt với nút chính; bỏ hai nút trùng |
| `templates/index.html`, `cloud/templates/index.html` | Nạp lớp mới; đổi số phiên bản tài nguyên |
| `cloud/asset_policy.py`, `tools/sync_cloud_ui.py` | Đăng ký hai tệp mới cho bản Cloud |
| `cloud/static/`, `cloud/assets/` | Bản đồng bộ và bản rút gọn, sinh bởi `tools/sync_cloud_ui.py` |
| `static/work-overview.css` | Ô "Tên thường dùng" của biểu mẫu Nhân viên chiếm trọn một hàng |
| `src/app/workbook_view.py`, `tests/test_workbook_view.py` | Sửa lỗi đọc sheet thiếu dòng tiêu đề; thêm một kiểm thử |
| `tools/verify_dashboard_ui.py`, `tools/verify_people_summary_ui.py`, `tools/verify_responsive_workflows.py` | Cập nhật theo giao diện hiện tại ([mục 9](#9-kiểm-chứng)) |
| `docs/verification/dashboard.json` | Báo cáo mới của `tools/verify_dashboard_ui.py` |
| `tools/preview_ui.py` (mới) | Chạy Local và Cloud với dữ liệu giả lập để xem thử |
| `tests/test_workspace_shell_contract.py` (mới) | Sáu kiểm thử ràng buộc cho lớp mới và tương phản biến màu |
| `docs/images/workspace-overview.png`, `workspace-mobile-journey.png` | Chụp lại bởi `tools/verify_workspace_journey.py` |
| `docs/images/people-summary.png`, `neural-terminal.png`, `neural-motion.gif`, `ui-*.png` | Chụp lại bởi `tools/verify_people_summary_ui.py` |
| `docs/images/redesign-*.png` (mới) | Năm ảnh trước/sau dùng trong tài liệu này |
| `CHANGELOG.md`, `docs/README.md`, `docs/GOLD_THEME.md`, `docs/TESTING.md` | Ghi nhận thay đổi và liên kết tới tài liệu này |
| `.gitignore` | Bỏ qua thư mục `.claude/` chứa cấu hình xem thử của công cụ soạn mã |

## 14. Xem lại và chỉnh tiếp

Xem thử hai bản với dữ liệu giả lập (không đọc khóa, cơ sở dữ liệu hay danh sách nhân viên thật):

```powershell
python -B tools/preview_ui.py
```

Local mở tại `http://127.0.0.1:8770`, Cloud tại `http://127.0.0.1:8771`; mật khẩu giả lập của bản Cloud ghi ở đầu tệp công cụ.

Sau khi sửa tệp trong `static/`, đồng bộ sang bản Cloud và chạy kiểm thử:

```powershell
python -B tools/sync_cloud_ui.py
python -B -m pytest -q -p no:cacheprovider
```

Đổi tham số `v=` của tệp đã sửa trong hai mẫu HTML để trình duyệt tải bản mới.
