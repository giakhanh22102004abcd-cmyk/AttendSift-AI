# AttendSift AI · Đối chiếu bảng công từ Chatwork

[Portfolio](https://giakhanh22102004abcd-cmyk.github.io/) · [Dự án trên website](https://giakhanh22102004abcd-cmyk.github.io/#du-an-attend) · [Nhật ký dự án](https://app.notion.com/p/AttendSift-AI-c0a9a2d450698389949d014128fe06c3) · [CV PDF](https://giakhanh22102004abcd-cmyk.github.io/assets/Dang-Gia-Khanh-CV.pdf)

**Một tin nhắn báo tăng ca cho cả nhóm, mỗi người được tính bao nhiêu giờ?** AttendSift AI tách từng người và ngày làm việc từ tin Chatwork. Nhân sự có thể mở lại tin gốc, xác nhận những dòng còn nghi vấn rồi mới chốt bảng công.

**Đặng Gia Khánh** · Trưởng nhóm · Python, Flask, SQLite, PostgreSQL, openpyxl

## Kết quả và phạm vi

| Hạng mục | Kết quả ghi nhận | Căn cứ |
| --- | --- | --- |
| Kiểm thử bản ngày 21/10/2026 | **542 đạt, 1 bỏ qua** | [Bản ghi kiểm thử](docs/verification/chamcongmautrang-2026-10-21-phan-loai.json) |
| Bảng công theo danh sách nhân sự | **5 trang tính** với phần riêng cho cộng tác viên | [Xuất Excel](src/utils/excel_export.py) · [Tạo trang CTV](src/utils/personnel_excel.py) |
| Trường hợp chưa đủ căn cứ | Tách riêng để nhân sự kiểm tra trước khi cộng công | [Quy tắc nghiệp vụ](docs/BUSINESS_RULES.md) |

Dự án đang trong giai đoạn thử nghiệm. Nhóm chưa có bộ dữ liệu gán nhãn độc lập để đo độ chính xác trích xuất hoặc số giờ thực tế tiết kiệm được. Người phụ trách nhân sự duyệt kết quả trước khi sử dụng.

## Cách kiểm chứng

1. Mở bản ghi ngày 21/10 và đọc `source_tests_passed`, `source_tests_skipped`. [Hướng dẫn kiểm thử](docs/TESTING.md) cũng lưu kết quả của lần chạy cũ hơn, ngày 18/10. Mỗi lần chạy có bộ kiểm thử và môi trường riêng.
2. Đọc [bước kiểm tra dữ liệu](src/services/validation.py) và [đối chiếu tin gốc](src/services/source_reconciliation.py). Trong [bộ kiểm thử hồi quy](tests/test_public_regressions.py), xem cách xử lý khi một tin nhắn chứa nhiều sự kiện.
3. Đối chiếu [trình xuất báo cáo](src/services/export_service.py) với [phần đọc lại bảng tính](src/app/workbook_view.py). Bốn trang đầu chứa dữ liệu chung. Khi dùng danh sách nhân sự, ứng dụng thêm trang thứ năm cho cộng tác viên.

### Một tình huống dễ tính sai

[Ca kiểm thử về tên trùng](tests/test_public_regressions.py#L35-L47) dùng danh sách có hai người cùng tên Quân. Một thành viên báo công cho cả nhóm.

```text
Team Demo: ngày 15/10
Minh Quân + Đức Quân OT 2h
Quân OT 1h
Lan OT 30p
```

Bộ kiểm thử yêu cầu tách thành bốn dòng. Minh Quân và Đức Quân mỗi người có 120 phút tăng ca ngày 15/10. Lan được xếp vào nhóm cộng tác viên với 30 phút. **Dòng “Quân OT 1h” phải chờ xác nhận** vì chưa đủ thông tin để chọn đúng người.

![Tổng quan với quy trình ba bước và dữ liệu giả lập](docs/images/workspace-overview.png)

## Từ tin nhắn đến bảng công

```mermaid
flowchart TD
    A["Tin Chatwork và danh sách nhân sự"] --> B["Lưu bản chụp theo kỳ"]
    B --> C["AI tách người, ngày và thời lượng"]
    C --> D{"Đủ căn cứ để tính công?"}
    D -->|Có| E["Tổng hợp theo từng người"]
    D -->|Chưa| F["Nhân sự đối chiếu tin gốc"]
    F -->|Sửa và xác nhận| D
    E --> G["Báo cáo Excel"]
    F -->|Chưa xác minh| H["Trang cần kiểm tra"]
    H --> G
```

Khi đồng bộ Chatwork, ứng dụng chỉ lấy và lưu tin. Khi người dùng chọn kỳ phân tích, hệ thống lưu danh sách nhân sự và tin liên quan cho phiên đó rồi mới gọi mô hình. Nếu danh sách thay đổi, hãy tạo phiên mới để giữ nguyên kết quả cũ.

Khoảng lấy tin bắt đầu từ ngày 15 tháng trước đến cuối tháng đang xét. Chỉ sự kiện thuộc kỳ mới được tính. [API Chatwork](https://developer.chatwork.com/reference/get-rooms-room_id-messages) giới hạn số tin mỗi lượt, vì vậy cần kiểm tra khoảng thời gian đã đồng bộ trước khi chốt kỳ.

| Trang tính | Vai trò |
| --- | --- |
| `1_TIN_NHAN_GOC` | Tin nguồn, thời gian gửi, mã tin nhắn |
| `2_CHAM_CONG` | Chi tiết nhân viên chính thức |
| `3_TONG_KET` | Tổng hợp nhân viên chính thức |
| `4_CAN_KIEM_TRA` | Trường hợp cần rà soát, chưa tính vào tổng công |
| `5_CTV` | Chi tiết và tổng hợp riêng cho CTV |

## Chạy thử trên Windows

Với gói cài sẵn cho Windows 10/11 x64, giải nén toàn bộ thư mục và mở `chamcongmautrang.exe`. Đọc [hướng dẫn cài đặt](docs/INSTALL_WINDOWS.md) để chuyển máy hoặc sao lưu.

Để chạy từ mã nguồn với Python 3.11, mở PowerShell và thực hiện các lệnh sau.

```powershell
git clone https://github.com/giakhanh22102004abcd-cmyk/AttendSift-AI.git
cd AttendSift-AI
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.venv\Scripts\python.exe tools/run_local.py
```

Mở [giao diện cục bộ](http://127.0.0.1:8766), nhập danh sách thử có mã nhân viên và tên thường dùng. Kiểm tra cấu hình Chatwork cùng dịch vụ AI, đồng bộ tin, chọn kỳ, rà soát dòng nghi vấn rồi xuất báo cáo.

### Kiểm thử trong môi trường riêng

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -r requirements-desktop.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe tools/check_documentation.py
.\.venv\Scripts\python.exe tools/check_release_encoding.py .
.\.venv\Scripts\python.exe tools/release_audit.py .
```

Ca kiểm thử PostgreSQL cần cơ sở dữ liệu thử riêng qua `CHAMCONG_TEST_DATABASE_URL`. Dùng dữ liệu mẫu cho mọi lần thử. Không đưa tin nhắn thật, danh sách nhân viên, tệp Excel, khóa hoặc nhật ký chứa thông tin cá nhân lên GitHub.

## Triển khai và tài liệu

| Thành phần | Windows Local | Cloud |
| --- | --- | --- |
| Giao diện | EXE / trình duyệt localhost | Trình duyệt máy tính / điện thoại |
| Lưu trữ | SQLite tại máy | PostgreSQL phía máy chủ |
| Lịch đồng bộ | Windows Task Scheduler khi được đăng ký | Vercel Cron khi được cấu hình |
| Dữ liệu và cấu hình | Riêng máy Local | Riêng môi trường Cloud |
| Lưu giữ | Người vận hành quản lý sao lưu | Có chính sách dọn dữ liệu 3 tháng lịch |

Hai bản lưu dữ liệu riêng. Bản cục bộ vẫn có thể gửi nội dung tin tới dịch vụ AI khi người dùng phân tích. Kiểm tra quyền truy cập, phạm vi dữ liệu và chính sách lưu trữ trước khi dùng với dữ liệu nội bộ.

| Đối tượng | Điểm bắt đầu |
| --- | --- |
| Ban quản lý / người duyệt | [Đề án PDF](docs/proposal/DE_AN_ATTENDSIFT_AI.pdf) · [Word chỉnh sửa](docs/proposal/DE_AN_ATTENDSIFT_AI.docx) |
| Người phụ trách chấm công | [Hướng dẫn Windows](docs/INSTALL_WINDOWS.md) · [Mẫu báo công](docs/MAU_BAO_CAO_CHAM_CONG.md) |
| Kỹ sư triển khai | [Kiến trúc](docs/ARCHITECTURE.md) · [Cloud](docs/CLOUD_OPERATIONS.md) · [Kiểm thử](docs/TESTING.md) |
| Người phụ trách bảo mật | [Bảo mật](SECURITY.md) · [Quyền riêng tư](docs/PRIVACY_AND_SECURITY.md) · [Ranh giới mã nguồn online](docs/ONLINE_CODE_PRIVACY.md) |
| Toàn bộ tài liệu | [Mục lục](docs/README.md) · [Changelog](CHANGELOG.md) · [Đóng góp](CONTRIBUTING.md) |

[Kiến trúc và quy trình trong tài liệu gốc](https://github.com/giakhanh22102004abcd-cmyk/AttendSift-AI/blob/8e283a26d2b0e8a7f78453306e3547b2d151356e/README.md#kiến-trúc-và-luồng-dữ-liệu) · [Hướng dẫn tiếng Anh](README_EN.md) · [Quyết định về giấy phép](LICENSE_DECISION.md)

Dự án độc lập. Chatwork và nhà cung cấp AI chưa chứng nhận sản phẩm.

---

[Đặng Gia Khánh](https://giakhanh22102004abcd-cmyk.github.io/) · [Liên hệ](https://giakhanh22102004abcd-cmyk.github.io/#lien-he) · [GitHub](https://github.com/giakhanh22102004abcd-cmyk)
