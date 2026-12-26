[![AttendSift AI · Chấm công từ Chatwork · Đặng Gia Khánh](docs/images/portfolio-cover.jpg)](https://giakhanh22102004abcd-cmyk.github.io/#du-an-attend)

# AttendSift AI · Đối chiếu bảng công từ Chatwork

[Portfolio](https://giakhanh22102004abcd-cmyk.github.io/) · [Dự án trên website](https://giakhanh22102004abcd-cmyk.github.io/#du-an-attend) · [Nhật ký dự án](https://app.notion.com/p/AttendSift-AI-c0a9a2d450698389949d014128fe06c3) · [CV PDF](https://giakhanh22102004abcd-cmyk.github.io/assets/Dang-Gia-Khanh-CV.pdf)

**Một tin nhắn báo tăng ca cho cả nhóm, mỗi người được tính bao nhiêu giờ?** AttendSift AI tách từng người và ngày làm việc từ tin Chatwork. Nhân sự có thể mở lại tin gốc, xác nhận những dòng còn nghi vấn rồi mới chốt bảng công.

**Đặng Gia Khánh** · Trưởng nhóm · Python, Flask, SQLite, PostgreSQL, openpyxl

## Kết quả và phạm vi

Bản thử nghiệm ngày 21/10/2026 xuất bảng chấm công gồm 5 trang tính khi đã thiết lập danh sách nhân sự. Nhân viên chính thức và cộng tác viên có bảng tổng hợp riêng.

| Nội dung | Số lượng |
| --- | ---: |
| [Kiểm thử đạt](docs/verification/chamcongmautrang-2026-10-21-phan-loai.json) | **542** |
| Kiểm thử bỏ qua | 1 |
| [Trang tính chung](src/utils/excel_export.py) | 4 |
| [Trang dành cho cộng tác viên](src/utils/personnel_excel.py) | 1 |

Theo [quy tắc nghiệp vụ](docs/BUSINESS_RULES.md), các dòng thiếu căn cứ được tách riêng chờ nhân sự duyệt. Nhóm chưa đo độ chính xác trích xuất trên dữ liệu gán nhãn độc lập hoặc thời gian tiết kiệm khi chốt công.

### Khi AI đọc sai một tin

Ứng dụng được thử với các tin giả lập mà câu trả lời của AI bị cố ý làm sai một chỗ: thiếu người, sai số phút, sai ngày, gán nhầm, bịa thêm người, hoặc coi lời xin là giờ đã làm. Bảng dưới là tỉ lệ tin có cái sai lọt vào bảng công, hoặc mất giờ công mà không ai được nhắc.

| Tin giả lập, ngày 27/12/2026 | Dùng thẳng AI | Bản trước | Bản này |
| --- | ---: | ---: | ---: |
| Câu theo mẫu (4.854 tin) | 83,5% | 0,1% | **0** |
| Câu nói tự do (7.200 tin) | 100% | 46,8% | **0** |
| Câu nói tự do để riêng (4.800 tin) | 100% | 63,1% | **0** |
| Dự định, câu hỏi, hai người (2.600 tin) | 100% | 21,5% | **0** |

Những tin chưa đủ căn cứ thì chờ người duyệt. Phép đo dùng AI mô phỏng, nên nó nói về lưới an toàn của ứng dụng chứ không nói về độ chính xác của một mô hình. [Cách đo, luật mới và giới hạn](docs/DO_LOI_AI.md).

## Cách kiểm chứng

Chạy bốn ca kiểm thử với nhân sự giả lập trong môi trường ảo Python 3.12 đã kích hoạt. Các ca này kiểm tra cách phân biệt tên trùng, xử lý tin nhắn và xuất bảng tính, không cần tài khoản Chatwork.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_public_regressions.py
```

Các kiểm thử nghiệp vụ cần lưu khóa giả dùng bộ nhớ tạm trên Linux và macOS. Trên Windows, bộ kiểm thử dùng DPAPI của hệ điều hành. Ứng dụng thực tế vẫn yêu cầu Windows cho kho khóa cục bộ.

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

| Trang tính | Nội dung |
| --- | --- |
| `1_TIN_NHAN_GOC` | Mã tin, nội dung và giờ gửi |
| `2_CHAM_CONG` | Bảng công nhân viên chính thức |
| `3_TONG_KET` | Tổng công theo nhân viên |
| `4_CAN_KIEM_TRA` | Dòng chờ duyệt, chưa cộng công |
| `5_CTV` | Chi tiết và tổng công của CTV |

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

| Thành phần | Windows | Cloud |
| --- | --- | --- |
| Giao diện | EXE, trình duyệt | Web, di động |
| Dữ liệu | SQLite | PostgreSQL |
| Đồng bộ | Task Scheduler | Vercel Cron |
| Lưu trữ | Người dùng sao lưu | 3 tháng lịch |

Hai bản lưu dữ liệu và cấu hình riêng. Bản Windows mở trình duyệt trên máy cục bộ và yêu cầu người vận hành chủ động sao lưu. Cần đăng ký tác vụ Windows hoặc cấu hình Vercel Cron để bật đồng bộ định kỳ. Bản Cloud dọn dữ liệu theo chính sách lưu giữ ba tháng lịch.

Ngay cả khi chạy cục bộ, nội dung tin nhắn có thể được gửi đến dịch vụ AI để phân tích. Cần kiểm tra quyền truy cập và phạm vi dữ liệu trước khi sử dụng.

### Tài liệu theo vai trò

| Vai trò | Tài liệu |
| --- | --- |
| Quản lý | [Đề án PDF](docs/proposal/DE_AN_ATTENDSIFT_AI.pdf) · [Bản Word](docs/proposal/DE_AN_ATTENDSIFT_AI.docx) |
| Nhân sự | [Cài Windows](docs/INSTALL_WINDOWS.md) · [Mẫu báo công](docs/MAU_BAO_CAO_CHAM_CONG.md) |
| Kỹ thuật | [Kiến trúc](docs/ARCHITECTURE.md) · [Cloud](docs/CLOUD_OPERATIONS.md) · [Kiểm thử](docs/TESTING.md) |
| Bảo mật | [Bảo mật](SECURITY.md) · [Quyền riêng tư](docs/PRIVACY_AND_SECURITY.md) · [Mã nguồn](docs/ONLINE_CODE_PRIVACY.md) |

[Mục lục tài liệu](docs/README.md) · [Nhật ký thay đổi](CHANGELOG.md) · [Hướng dẫn đóng góp](CONTRIBUTING.md)

[Kiến trúc và quy trình trong tài liệu gốc](https://github.com/giakhanh22102004abcd-cmyk/AttendSift-AI/blob/8e283a26d2b0e8a7f78453306e3547b2d151356e/README.md#kiến-trúc-và-luồng-dữ-liệu) · [Hướng dẫn tiếng Anh](README_EN.md) · [Quyết định về giấy phép](LICENSE_DECISION.md)

Dự án độc lập. Chatwork và nhà cung cấp AI chưa chứng nhận sản phẩm.

---

[Đặng Gia Khánh](https://giakhanh22102004abcd-cmyk.github.io/) · [Liên hệ](https://giakhanh22102004abcd-cmyk.github.io/#lien-he) · [GitHub](https://github.com/giakhanh22102004abcd-cmyk)
