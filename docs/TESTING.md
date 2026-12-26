# Kiểm thử và giới hạn

## Python

Kết quả ngày **27/12/2026**: **895 kiểm thử đạt, 4 bỏ qua**, trên Linux, Python 3.11 với `requirements-dev.txt`. Bốn ca bỏ qua cần Pillow hoặc một cơ sở dữ liệu Postgres thử riêng. Kho khóa Windows, cửa sổ desktop và EXE không được kiểm tra trong lần này.

Kết quả ngày **18/10/2026**: **429/429 test đạt**, không có test bị bỏ qua, trên Windows x64/Python 3.11 với dependency dev và desktop đã cài. [Bản ghi kiểm chứng](verification/windows-2026-10-18.json). Kết quả này mô tả bộ test và môi trường tại thời điểm chạy, không phải tỷ lệ chính xác AI.

```powershell
python -m pip install -r requirements-dev.txt -r requirements-desktop.txt
python -B -m pytest -q -p no:cacheprovider tests
```

Bộ test kiểm tra nguồn, danh tính, nhân sự, xác nhận/loại dòng, kỳ báo cáo và xuất Excel; bổ sung kiểm tra host deployment, dashboard Cloud, hash workbook và thông báo điều kiện tạo phiên. Ví dụ trùng tên và báo hộ nhiều người ở README dựa trên `tests/test_public_regressions.py`. Nếu chỉ cài dependency web, test tùy chọn về `pywebview` sẽ được bỏ qua; job Windows CI yêu cầu thư viện desktop trước khi chạy test.

## Khi AI đọc sai

`tools/measure_ai_errors.py` dựng tin giả lập kèm đáp án, cho AI mô phỏng trả lời sai đúng một chỗ rồi xem cái sai đó có vào bảng công không. Không cần tài khoản nào.

```powershell
python -B tools/measure_ai_errors.py --per-cell 100
python -B tools/measure_ai_errors.py --per-cell 100 --set held-out
python -B -m pytest -q tests/test_source_evidence.py
```

Bộ kiểm thử chạy một phép đo nhỏ cho cả hai bộ câu và báo lỗi nếu có một tin lọt. Sửa luật đọc tin thì chạy lại cả hai lệnh đo. Bộ `held-out` chỉ dùng để đo: nếu đã nhìn vào đó để sửa mã thì chuyển câu ấy sang `dev` và viết câu mới. [Kết quả ngày 27/12/2026 và giới hạn](DO_LOI_AI.md).

## Giao diện

Các kiểm tra MFA mới: `python -m pytest -q tests/test_cloud_mfa.py`, `python tools/verify_cloud_mfa_ui.py`. `tests/test_mfa_postgres.py` chạy kiểm tra tranh chấp mã thật trên Postgres khi có `CHAMCONG_TEST_DATABASE_URL` của database thử riêng; job Linux CI cung cấp Postgres. Khi không có biến này, riêng kiểm tra tích hợp đó được bỏ qua. Báo cáo số ca đạt và ca bỏ qua phải tách riêng; không xem kiểm tra giả lập là chứng minh đã chạy Postgres.

Cài requirements-ui-test.txt trong môi trường có Microsoft Edge:

```powershell
python tools/verify_dashboard_ui.py
python tools/verify_operation_orb_ui.py
python tools/verify_people_summary_ui.py
python tools/verify_cloud_neural_ui.py
```

Để xem thử Local và Cloud với dữ liệu giả lập, chạy `python -B tools/preview_ui.py`. Kết quả ngày 04/12/2026: cả mười một công cụ `tools/verify_*.py` đạt. Nguyên nhân và cách sửa bốn công cụ từng không đạt ghi ở [thiết kế giao diện làm việc](THIET_KE_GIAO_DIEN.md#9-kiểm-chứng). Các khối phụ ở Tổng quan đóng lúc mở trang, nên công cụ mở khối và chọn thẻ trước khi đọc số liệu.

Chạy lần lượt để không tranh GPU. Kiểm thử dùng workbook giả lập; kiểm tra bảng chính thức không bị phân loại API khác ghi đè, CTV riêng, chọn file và trở về file phiên, chuyển động có thay đổi pixel, không còn Operations Room, năm tab còn hoạt động và mobile không tràn ngang.

[Kết quả bảng Excel](verification/workbook-overview.json). POST trong kiểm thử vòng trạng thái được giả lập. POST tải workbook chỉ phân tích trong bộ nhớ, không ghi nghiệp vụ.

Bảng tổng quan được kiểm tra với file Excel hỏng, file khai báo DTD hoặc bảng mã lạ, bom zip, file có thể để lại chữ của nó trong bộ nhớ tiến trình, và với giới hạn đọc. Các kiểm thử nằm trong `tests/test_workbook_view.py` (bản Local) và `tests/test_cloud_dashboard.py` (bản Cloud). Kiểm thử cảnh báo của Pillow tự bỏ qua trên máy không cài Pillow, như máy CI. Bảng trước/sau và giới hạn còn lại: [đọc tổng quan file Excel bất thường](DOC_TONG_QUAN_EXCEL_2026-12-05.md).

## Nguồn và bàn giao

Chạy check_documentation.py, check_release_encoding.py, check_repository_layout.py, release_audit.py và privacy_audit.py trong tools/. EXE được so khớp tài nguyên và chạy --check-runtime.

Kiểm thử headless không thay thế nghiệm thu WebView Windows thật, tài khoản Chatwork/AI thật, tính đầy đủ của kỳ và việc mở workbook trên máy người nhận.

## Phiên bản báo cáo EXE

EXE đóng gói ngày 18/10/2026 đã đạt `--check-runtime` (webview, requests, openpyxl, template). Máy chủ của chính EXE đã được mở bằng Edge headless: Neural Terminal, năm tab nghiệp vụ và hoạt ảnh 3D chạy, không ghi nhận lỗi JavaScript trong kịch bản này.

**`--check-desktop` chưa đạt:** cửa sổ WebView2 nhúng không tải xong trong môi trường đóng gói. Không gọi kết quả headless là nghiệm thu cửa sổ desktop. Gói có `CHAY_BANG_TRINH_DUYET.bat` cho đường chạy trình duyệt đã kiểm tra. SHA-256 của EXE, trạng thái từng phép kiểm tra và giới hạn nằm trong [bản ghi ngày 18/10](verification/windows-2026-10-18.json).

`verification/archive/exe-v6.0.json` là bằng chứng **lịch sử của V6.0**, không chứng nhận cho EXE V6.2 mới. Trước khi phát hành hoặc gắn nhãn đã nghiệm thu V6.2, phải chạy kiểm tra EXE thực tế và ghi lại SHA-256 trùng với file phát hành.
