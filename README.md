<div align="center">

# AttendSift AI

**Từ tin nhắn Chatwork đến bảng chấm công có thể đối chiếu**

[Bài viết đầy đủ trên Notion](https://www.notion.so/42dadf769ce08138827ae0818b2ec643) · [Hồ sơ tác giả](https://github.com/giakhanh22102004abcd-cmyk) · Vai trò: **Trưởng nhóm**

| **542** | **5** | **2** | **100%** |
|:---:|:---:|:---:|:---:|
| kiểm thử đạt | sheet Excel bàn giao | bản: Windows và Cloud | dòng công có Source ID |

</div>

## Tóm tắt

AttendSift AI biến tin nhắn báo công trên Chatwork thành bảng chấm công đối chiếu được. Hệ thống đồng bộ tin nguồn, dùng mô hình ngôn ngữ trích xuất sự kiện theo schema cố định, kiểm tra từng sự kiện bằng luật nghiệp vụ (bằng chứng, ngày, danh tính, thời lượng, trùng lặp), chuyển trường hợp chưa rõ cho người phụ trách xác nhận, rồi xuất Excel 5 sheet. Nguyên tắc: AI trích xuất, quy tắc kiểm tra, con người xác nhận.

## 1. Giới thiệu

**Bài toán.** Tin báo công có thể báo hộ cả nhóm, chứa nhiều người, nhiều ngày, tên thường gọi; ngày gửi khác ngày làm. Nhân sự phải tính công tháng cho cả nhân viên chính thức và cộng tác viên.

**Mục tiêu.**

1. Trích xuất sự kiện chấm công theo schema.
2. Kiểm tra mọi sự kiện trước khi cộng công.
3. Giữ riêng trường hợp nghi vấn.
4. Bàn giao Excel có căn cứ.

## 2. Phương pháp và kiến trúc

- **Đồng bộ:** Chatwork API → SQLite/PostgreSQL, không gọi AI.
- **Snapshot:** tin nhắn và danh sách nhân viên theo phiên.
- **Trích xuất:** adapter AI, chia lô, checkpoint.
- **Kiểm tra:** đối chiếu nguồn và luật nghiệp vụ; nghi vấn chuyển người xác nhận.

## 3. Kết quả

| Hạng mục | Kết quả |
|---|---|
| Kiểm thử | 542 đạt, 1 bỏ qua (cần PostgreSQL), bản 21/10/2026 |
| Đầu ra | Excel 5 sheet: tin gốc, chấm công, tổng kết, cần kiểm tra, CTV |
| Triển khai | EXE Windows và website Cloud |

## 4. Giới hạn và hướng tiếp theo

**Giới hạn.**

- Chưa có benchmark độc lập về độ chính xác trích xuất.
- Chatwork trả tối đa 100 tin mỗi lần gọi.
- Đang ở giai đoạn pilot.

**Hướng tiếp theo.**

1. Đánh giá độ chính xác trên dữ liệu đã gán nhãn.
2. Đo thời gian Nhân sự tiết kiệm.
3. Cải thiện đồng bộ bù.

## 5. Tài liệu tham khảo

1. Chatwork. *Chatwork API Reference: Get room messages.*
2. Grishman R. (2015). *Information Extraction.* IEEE Intelligent Systems.
3. Monarch R. (2021). *Human-in-the-Loop Machine Learning.* Manning.
4. Amershi S. et al. (2019). *Guidelines for Human-AI Interaction.* CHI.

Đề án: [docs/proposal/DE_AN.md](docs/proposal/DE_AN.md) · Quy tắc nghiệp vụ: [docs/BUSINESS_RULES.md](docs/BUSINESS_RULES.md).

---

## 6. Phụ lục kỹ thuật

Cài đặt, cách dùng, cấu trúc mã nguồn và kiểm thử.

### Tổng quan sản phẩm

AttendSift AI hỗ trợ người phụ trách nhân sự thu thập tin báo công, trích xuất sự kiện bằng AI và kiểm tra với dữ liệu nguồn trước khi xuất Excel. Sản phẩm có bản **Windows Local** và **Cloud**, dùng chung trải nghiệm làm việc với kho dữ liệu riêng.

[Sử dụng trên Windows](docs/INSTALL_WINDOWS.md) · [Website Cloud](https://attend-sift-ai.vercel.app) · [Đề án dự án](docs/proposal/DE_AN.md) · [English](README_EN.md)

![Tổng quan sáng với quy trình ba bước; toàn bộ số liệu trong ảnh là giả lập](docs/images/workspace-overview.png)

> **Trạng thái:** triển khai để kiểm chứng và vận hành pilot. Chưa có benchmark độc lập về độ chính xác AI hoặc hiệu quả tiết kiệm thời gian. Kết quả cần được người phụ trách rà soát trước khi sử dụng.

### Nội dung

[Giá trị sử dụng](#giá-trị-sử-dụng) · [Quy trình](#quy-trình-sử-dụng) · [Đầu ra](#đầu-ra-bàn-giao) · [Cài đặt](#cài-đặt) · [Kiến trúc](#kiến-trúc-và-luồng-dữ-liệu) · [Kiểm chứng](#kiểm-chứng) · [Tài liệu](#tài-liệu-và-vận-hành)

### Giá trị sử dụng

Tin báo hộ cả nhóm thường chứa nhiều người, nhiều ngày và tên thường gọi. Ngày gửi có thể khác ngày làm việc; một nhãn “CTV” cũng không đại diện cho mọi người trong báo cáo. AttendSift AI xử lý từng sự kiện trong ngữ cảnh nguồn và giữ dấu vết để đối chiếu.

| Nhu cầu | Cách sản phẩm hỗ trợ |
| --- | --- |
| Giữ căn cứ của bảng công | Tin gốc, Source ID và snapshot theo phiên |
| Nhận diện đúng nhân sự | Danh sách chính thức có ID, tên thường dùng và phiên bản |
| Tách chính thức và CTV | Đối chiếu từng người; yêu cầu thiết lập danh sách trước khi phân tích |
| Kiểm tra trường hợp chưa rõ | Giữ riêng dòng nghi vấn, chưa cộng vào tổng công |
| Bàn giao dễ kiểm tra | Excel 5 sheet, kết quả và lịch sử phiên có thể tra lại |
| Theo dõi trên nhiều thiết bị | Giao diện sáng, điều hướng theo nghiệp vụ, 3D minh họa |

#### Ví dụ về nguyên tắc xử lý

Danh sách giả lập có **Nguyễn Minh Quân** và **Trần Đức Quân**:

```text
Team Demo: ngày 14/10
Minh Quân OT 2h
Đức Quân OT 1h
Quân OT 30p
Lan Demo (CTV) OT 45p
```

Hai dòng đầu được đối chiếu riêng thành 120 và 60 phút theo ngày 14/10. Dòng chỉ ghi “Quân” cần xác nhận đúng người; ngày làm giống nhau chưa đủ phân biệt hai nhân viên. Nhãn CTV được xét cho Lan Demo trong chính dòng của người đó. Các kiểm tra nguồn, thời lượng và trùng lặp vẫn phải đạt trước khi cộng công.

Đây là ví dụ quy tắc, không phải phép đo độ chính xác mô hình. Xem [quy tắc nghiệp vụ](docs/BUSINESS_RULES.md) và [test hồi quy](tests/test_public_regressions.py).

### Quy trình sử dụng

1. **Thiết lập:** cấu hình Chatwork, phòng chấm công và nhà cung cấp AI; kiểm tra kết nối.
2. **Chuẩn bị nhân sự:** nhập đầy đủ danh sách chính thức, ID và tên thường dùng. Máy mới cần nhập hoặc chuyển danh sách riêng.
3. **Đồng bộ:** tải và kiểm tra tin nguồn trong kỳ. Đồng bộ không gọi AI.
4. **Phân tích:** chọn tháng, tạo phiên với snapshot tin và danh sách nhân viên; ứng dụng trích xuất rồi kiểm tra sự kiện.
5. **Đối chiếu:** sửa, xác nhận hoặc loại dòng nghi vấn dựa trên tin nguồn.
6. **Xuất và lưu:** tải Excel, kiểm tra các sheet và lưu bản được người phụ trách phê duyệt.

Tổng quan đưa ba thao tác thường dùng lên đầu: **chuẩn bị nhân sự → đồng bộ tin nhắn → đối chiếu và xuất công**. Bảng tổng theo người đọc dữ liệu từ workbook. Hoạt ảnh 3D minh họa luồng dữ liệu, không thể hiện suy nghĩ của mô hình hoặc tự xác nhận công.

### Đầu ra bàn giao

| Sheet | Vai trò |
| --- | --- |
| `1_TIN_NHAN_GOC` | Tin nguồn, thời gian gửi, Source ID |
| `2_CHAM_CONG` | Chi tiết nhân viên chính thức |
| `3_TONG_KET` | Tổng hợp nhân viên chính thức |
| `4_CAN_KIEM_TRA` | Trường hợp cần rà soát, chưa tính vào tổng công |
| `5_CTV` | Chi tiết và tổng hợp riêng cho CTV |

Khoảng lấy tin phục vụ phân tích bắt đầu từ **ngày 15 tháng trước đến cuối tháng được chọn**; chỉ sự kiện thuộc kỳ được tính công. Thay đổi danh sách nhân viên cần tạo phiên mới, không tự sửa báo cáo cũ.

### Cài đặt

#### Windows Local — gói EXE

Yêu cầu Windows 10/11 x64. Giải nén toàn bộ gói **chamcongmautrang**, mở **`chamcongmautrang.exe`**. Máy nhận không cần Python. Dùng **`MO_BANG_TRINH_DUYET.bat`** để mở qua trình duyệt; cửa sổ nhúng sử dụng Microsoft Edge WebView2.

Ứng dụng tạo database `data/chamcong.db` cạnh EXE; gói sạch không kèm dữ liệu, danh sách nhân viên hoặc khóa riêng của máy phát hành. Cần Internet khi gọi Chatwork/AI. Khi cập nhật, đóng ứng dụng, sao lưu và làm theo [hướng dẫn bộ Local](docs/BUILD_CHAMCONG_MAU_TRANG.md). ZIP mã nguồn GitHub không chứa EXE.

#### Chạy từ mã nguồn

```powershell
git clone https://github.com/giakhanh22102004abcd-cmyk/AttendSift-AI.git
cd AttendSift-AI
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.venv\Scripts\python.exe tools/run_local.py
```

Mở **http://127.0.0.1:8766**. Xem [cài đặt Windows](docs/INSTALL_WINDOWS.md) khi chuyển máy hoặc xử lý môi trường.

#### Cloud

Website Cloud cần đăng nhập quản trị và cấu hình hosting, PostgreSQL, mã hóa khóa dịch vụ, Chatwork, AI cùng lịch Cron. Có thể bật TOTP theo [hướng dẫn MFA](docs/MFA_SETUP.md). Cách triển khai nằm trong [Cloud Operations](docs/CLOUD_OPERATIONS.md) và [.env.example](.env.example).

| Đặc tính | Windows Local | Cloud |
| --- | --- | --- |
| Giao diện | EXE / trình duyệt localhost | Trình duyệt máy tính / điện thoại |
| Lưu trữ | SQLite tại máy | PostgreSQL phía máy chủ |
| Lịch đồng bộ | Windows Task Scheduler khi được đăng ký | Vercel Cron khi được cấu hình |
| Dữ liệu và cấu hình | Riêng máy Local | Riêng môi trường Cloud |
| Lưu giữ | Người vận hành quản lý sao lưu | Có chính sách dọn dữ liệu 3 tháng lịch |

Hai bản **không tự đồng bộ** database hoặc danh sách nhân viên. Chạy Local vẫn có thể gửi nội dung tới API bên ngoài khi phân tích.

### Kiến trúc và luồng dữ liệu

```mermaid
flowchart LR
    CW[Chatwork API] --> SY[Đồng bộ và lưu phiên bản tin]
    SY --> DB[(SQLite / PostgreSQL)]
    DB --> SS[Snapshot tin và danh sách nhân viên]
    SS --> AI[Adapter AI: trích xuất theo schema]
    AI --> VA[Đối chiếu nguồn và kiểm tra nghiệp vụ]
    VA --> OK[Chính thức / CTV đủ căn cứ]
    VA --> RE[Cần người kiểm tra]
    RE --> CO[Sửa / xác nhận / loại]
    CO --> VA
    OK --> XL[Excel 5 sheet]
    RE --> XL
    XL --> UI[Tổng quan chỉ đọc]
```

| Thành phần | Trách nhiệm | Nguồn |
| --- | --- | --- |
| Export service | Snapshot, chia lô AI, checkpoint và kết quả | [export_service.py](src/services/export_service.py) |
| Employee registry | ID, tên thường dùng, trạng thái và revision | [employee_registry.py](src/services/employee_registry.py) |
| Reconciliation / validation | Kiểm tra bằng chứng, ngày, người, thời lượng và trùng lặp | [source_reconciliation.py](src/services/source_reconciliation.py) · [validation.py](src/services/validation.py) |
| Excel / workbook view | Tạo báo cáo và đọc số liệu hiển thị | [excel_export.py](src/utils/excel_export.py) · [workbook_view.py](src/app/workbook_view.py) |
| Cloud repository | Lưu trữ và phiên xử lý phía máy chủ | [schema.sql](cloud/schema.sql) |
| Giao diện dùng chung | Điều hướng, biểu mẫu, đối chiếu và mô phỏng | [static/](static/) |

Python · Flask · SQLite/PostgreSQL · openpyxl · JavaScript/WebGL · PyInstaller. **User Flow, System Flow, Data Flow**, mô hình dữ liệu và phương án pilot nằm trong [đề án](docs/proposal/DE_AN.md).

### Kiểm chứng

Bản sửa nghiệp vụ ngày **21/10/2026** có bằng chứng **542 kiểm thử đạt, 1 bỏ qua** do cần PostgreSQL; EXE tương ứng đã qua runtime, cửa sổ WebView2 và các trang nghiệp vụ ở 320/390/1440 px. Kết quả thuộc bản đóng gói được ghi trong [báo cáo kiểm chứng](docs/verification/chamcongmautrang-2026-10-21-phan-loai.json), không phải chứng nhận cho mọi máy Windows hoặc mọi triển khai.

Kiểm tra giao diện và tài liệu lần này được ghi riêng tại [báo cáo bàn giao](docs/proposal/DELIVERY.md). [Hướng dẫn kiểm thử](docs/TESTING.md) mô tả cách chạy lại và các phụ thuộc tùy chọn.

```powershell
python -m pytest -q
python tools/check_documentation.py
python tools/check_release_encoding.py .
python tools/release_audit.py .
```

#### Giới hạn vận hành

- Chatwork trả tối đa 100 tin mỗi lần gọi endpoint hiện dùng; đồng bộ bù không bảo đảm khôi phục mọi tin bỏ lỡ. [Tài liệu Chatwork](https://developer.chatwork.com/reference/get-rooms-room_id-messages).
- Danh sách chính thức thiếu người có thể ảnh hưởng phân nhóm. Tên trùng hoặc bằng chứng mâu thuẫn cần xác nhận.
- Bản tạm và dòng chưa xác minh cần được kiểm tra trước khi dùng cho nghiệp vụ nhân sự/lương.
- Mã giao diện tải xuống trình duyệt có thể được xem. Logic xử lý và khóa được giữ phía máy chủ; EXE cũng không bảo đảm chống phân tích mã tuyệt đối.
- Cloud dọn dữ liệu theo [chính sách 3 tháng](docs/RETENTION_3_MONTHS.md); cần chủ động lưu báo cáo và tổ chức sao lưu.

### Tài liệu và vận hành

| Đối tượng | Điểm bắt đầu |
| --- | --- |
| Ban quản lý / người duyệt | [Đề án PDF](docs/proposal/DE_AN_ATTENDSIFT_AI.pdf) · [Word chỉnh sửa](docs/proposal/DE_AN_ATTENDSIFT_AI.docx) |
| Người phụ trách chấm công | [Hướng dẫn Windows](docs/INSTALL_WINDOWS.md) · [Mẫu báo công](docs/MAU_BAO_CAO_CHAM_CONG.md) |
| Kỹ sư triển khai | [Kiến trúc](docs/ARCHITECTURE.md) · [Cloud](docs/CLOUD_OPERATIONS.md) · [Kiểm thử](docs/TESTING.md) |
| Người phụ trách bảo mật | [Bảo mật](SECURITY.md) · [Quyền riêng tư](docs/PRIVACY_AND_SECURITY.md) · [Ranh giới mã nguồn online](docs/ONLINE_CODE_PRIVACY.md) |
| Toàn bộ tài liệu | [Mục lục](docs/README.md) · [Changelog](CHANGELOG.md) · [Đóng góp](CONTRIBUTING.md) |

Tham khảo cách tổ chức trải nghiệm từ [Linear](https://linear.app/features) và [Notion Projects & Tasks](https://www.notion.com/en-gb/help/guides/getting-started-with-projects-and-tasks): ưu tiên quy trình, hành động chính và chi tiết theo nhu cầu. Đây là lựa chọn tham khảo thiết kế, không phải xếp hạng hai website hàng đầu hoặc quan hệ đối tác.

Không đưa `.env`, token, database, danh sách nhân viên, log hoặc workbook thật vào repository. Khi [báo lỗi](https://github.com/giakhanh22102004abcd-cmyk/AttendSift-AI/issues), dùng dữ liệu giả lập và bước tái hiện. Repository chưa công bố giấy phép mã nguồn mở; xem [quyết định giấy phép](LICENSE_DECISION.md).

**AttendSift AI · Đặng Gia Khánh / Bộ phận AI**
Dự án độc lập, không được Chatwork hoặc nhà cung cấp AI chứng nhận.
