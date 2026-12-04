# Bộ Local chamcongmautrang

Bộ portable dành cho Windows 10/11 x64, giao diện sáng trên tất cả các trang. Máy nhận giải nén rồi chạy `chamcongmautrang.exe`, không cần Python. Dữ liệu mới được tạo cạnh EXE; bộ bàn giao không sao chép database, API key, nhân viên hoặc mã nguồn rời từ máy build.

Gói có `HUONG_DAN.txt`, `MO_BANG_TRINH_DUYET.bat` khi cần chạy trình duyệt và `TAO_LOI_TAT_DESKTOP.bat` để người dùng tự tạo shortcut có icon ngoài Desktop. Ảnh chỉ dùng cho icon và màn hình khởi động, không thay nền trắng của các trang làm việc.

## Ảnh và biểu tượng

Ảnh được tạo lại bằng công cụ **imagegen tích hợp**, dựa trên ảnh cây hoa hồng và thác nước người dùng gửi trong Codex. Không dùng CLI/API key. Đã lưu tài nguyên vào dự án; bản EXE không phụ thuộc thư mục Codex của máy build.

- [Ảnh khởi động](../tools/desktop_assets/anh_nen.png).
- [Biểu tượng ICO nhiều kích thước](../tools/desktop_assets/chamcongmautrang.ico).

Prompt đã dùng:

```text
Use case: compositing. Asset type: desktop EXE opening splash/background. Input image 1 is the user's reference and edit target. Preserve the supplied fantasy landscape as closely as possible: a central old tree covered in green leaves and pink flowers, moss-covered floating rocky ledge with thin waterfalls flowing down, misty turquoise mountains, pale sky and two small birds at the right. Keep the tree, pink flowers, waterfalls, mountains, lighting and painterly realism unchanged; no extra characters, buildings, objects, text, UI, logos, or watermark. Produce a clean portrait image with the same framing and proportions as the attached image, suitable as the EXE splash background and to derive a small Windows icon. This should look like the supplied artwork, not a new design.
```

## Build và kiểm tra

Trong PowerShell tại thư mục dự án, dùng Python của môi trường đã cài `requirements-build.txt`:

```powershell
$env:CHAMCONG_BUILD_NAME='chamcongmautrang'
$env:CHAMCONG_BUILD_ICON=(Resolve-Path tools/desktop_assets/chamcongmautrang.ico).Path
$env:CHAMCONG_BUILD_SPLASH=(Resolve-Path tools/desktop_assets/anh_nen.png).Path
python -m PyInstaller --noconfirm --clean --distpath artifacts/chamcongmautrang-build --workpath build-mautrang ChamCong.spec
```

Chạy `--check-runtime` và `--check-desktop` với EXE đã chép sang thư mục thử nghiệm riêng. Kiểm tra thêm giao diện sáng bằng trình duyệt trỏ vào EXE chạy `--headless`, rồi dừng đúng tiến trình thử nghiệm. Không chạy EXE trong thư mục phân phối sạch trước khi nén, vì ứng dụng sẽ tạo các thư mục dữ liệu.

`tools/package_portable.py` chỉ nhận EXE có SHA256 trùng báo cáo kiểm tra, với ba cờ `runtime_passed`, `desktop_passed`, `tests_passed` đều đúng. Công cụ chỉ chép EXE, ảnh/icon, hướng dẫn, shortcut và thông tin gói vào thư mục mới; không chép workspace hoặc mã nguồn. ZIP và EXE đều có SHA256 để đối chiếu sau khi chuyển máy.

## Kết quả ngày 21/10/2026

EXE đã được chép sang thư mục thử nghiệm mới và chạy đạt kiểm tra thư viện, mẫu Excel, cửa sổ WebView2 nhúng và các biểu mẫu. Kiểm tra riêng xác nhận ảnh khởi động tải được rồi chuyển sang trang Local. Bản EXE chạy qua trình duyệt đạt cả sáu mục điều hướng ở chiều rộng 390/1440 px, không tràn ngang hoặc lỗi JavaScript trong kịch bản.

Bộ kiểm thử nguồn đạt 531, bỏ qua một kiểm tra cần PostgreSQL. WebView2 cần chạy ngoài sandbox để khởi tạo trong môi trường kiểm tra này; kiểm tra ngoài sandbox đã đạt. Đã đối chiếu ảnh, icon và stylesheet sáng trong EXE; EXE có tài nguyên biểu tượng Windows.

[Báo cáo và SHA256 của EXE](verification/chamcongmautrang-2026-10-21.json).

## Bản sửa phân loại và ngày OT

Danh sách chính thức chưa thiết lập sẽ chặn tạo phiên kể cả khi gửi cờ xác nhận danh sách trống. Với danh sách đã thiết lập nhưng mọi người đã ngừng hoạt động, lựa chọn tiếp tục báo cáo CTV vẫn cần xác nhận riêng. Mục Nhân viên có nút xuất JSON để chuyển danh sách sang máy khác; file này chỉ được tạo khi người dùng bấm và không nằm trong bộ ZIP sạch.

Tiêu đề `Team ...: 20/10` được nhận là ngày làm việc, không dùng ngày gửi 21/10. Nhãn CTV trong trích dẫn nguyên báo cáo không được áp sang đồng nghiệp. Các dòng OT rõ ràng vẫn được đối chiếu nếu một dòng khác sai định dạng; các diễn giải AI không có người tương ứng trong nguồn được giữ làm truy vết thay vì cộng công.

Sau khi cập nhật, nhập/kiểm tra danh sách chính thức và **tạo phiên mới** cho kỳ cần xuất lại. Phiên cũ và file Excel cũ không tự bị sửa. Không thay thư mục dữ liệu của bản đang dùng bằng bộ sạch; chỉ thay EXE sau khi đóng ứng dụng và sao lưu.

Người dùng đã xác nhận `1hh` trong tin ngày 19/10 là **1 giờ / 60 phút**. Bộ đọc hỗ trợ đúng cách viết đã xác nhận này; các thời lượng sai định dạng khác vẫn cần kiểm tra. Tin gốc được giữ nguyên.

Bản sửa đạt **542 kiểm thử**, một kiểm tra PostgreSQL được bỏ qua trong môi trường này. EXE cuối cùng đã qua kiểm tra runtime, cửa sổ WebView2, sáu mục điều hướng tại 320/390/1440 px; mã phiên phân tích mới đã được đối chiếu trong EXE. Thao tác chặn danh sách chưa thiết lập và xuất JSON chuyển máy cũng được kiểm tra trên trình duyệt.

[Báo cáo và SHA256 bản sửa phân loại](verification/chamcongmautrang-2026-10-21-phan-loai.json).
