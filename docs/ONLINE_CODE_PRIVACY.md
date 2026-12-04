# Giữ kín mã xử lý của website online

Mục tiêu là giữ thuật toán chấm công, prompt AI, xử lý nhận diện và trạng thái nội bộ trên máy chủ. Người dùng website chỉ nhận giao diện và dữ liệu cần dùng. Đây là bảo vệ ranh giới máy chủ/trình duyệt, không phải cam kết ẩn mọi byte mà trình duyệt nhận.

## Phần đã siết trong bản cập nhật

- Chỉ các file có trong `cloud/asset_policy.py` được phát hành làm tài nguyên giao diện. Sau đăng nhập, đường dẫn `/workspace-assets/` vẫn từ chối file backend, file sao lưu, source map và file ngoài danh sách cho phép.
- Công cụ tạo tài nguyên không còn sao chép mọi file trong thư mục nguồn. Nó chỉ xuất file đã duyệt, xóa file sinh cũ ngoài danh sách, từ chối symlink và kiểm tra toàn bộ `public/` cùng `cloud/assets/`. Kiểm tra `public/` đặc biệt cần thiết vì Vercel có thể phục vụ file công khai trực tiếp mà không đi qua Flask.
- Kết quả sự kiện dùng danh sách trường được phép thay cho danh sách một vài trường cấm. Trường nội bộ mới thêm vào sau này mặc định không được trả cho trình duyệt. Không trả raw AI, checkpoint, dấu vết ghép tên, confidence, prompt hoặc dữ liệu chính sách tùy ý.
- API xem phiên chỉ trả thông tin hiển thị, kết quả, tin nguồn cần đối chiếu và các lựa chọn nhân viên cần cho biểu mẫu. Danh sách mã tin đã xử lý được thay bằng số lượng tiến độ; danh sách nhân viên của phiên không mang theo bảng tên thường dùng hoặc metadata của bộ xử lý.
- API cấu hình, tin nhắn, lịch sử và dashboard chỉ xuất những trường giao diện sử dụng. Không trả dữ liệu repository tùy ý hoặc thông tin chi tiết nơi lưu khóa/cấu trúc hosting.
- Giao diện sửa dòng dùng các trường thông thường, không còn bảng JSON kỹ thuật chứa toàn bộ cấu trúc sự kiện. Việc sửa, xác nhận và xuất Excel vẫn do máy chủ kiểm tra.
- JavaScript/CSS phát hành vẫn được rút gọn và không có source map. Mã bảo trì gốc, prompt AI và thuật toán Python không phải tài nguyên tải qua trình duyệt.

## Phần người dùng vẫn nhìn được

HTML/CSS/JavaScript phục vụ giao diện, địa chỉ API và dữ liệu được phép xem vẫn có thể đọc qua trình duyệt, dù đã đăng nhập. Không đưa bí mật hoặc thuật toán cần giữ kín vào những phần này. Chặn F12, nhấp chuột phải hoặc dùng mã hóa JavaScript không tạo ra ranh giới bảo mật thay thế máy chủ.

Backend cần tồn tại trên máy chủ hosting để website chạy. Người có quyền quản trị repository hoặc hosting có thể có quyền xem mã; cần giới hạn các quyền này. Việc giấu backend khỏi người dùng website không có nghĩa mã chỉ tồn tại trên máy cá nhân.

Tin nguồn và dữ liệu chấm công vẫn hiển thị đúng chức năng cho người có quyền. Danh sách đầy đủ để quản lý nhân viên vẫn có ở trang Nhân viên; bản rút gọn của phiên không thay đổi danh sách lưu trong máy chủ. Việc rút gọn API không thay đổi quy tắc tính công hoặc dữ liệu audit gốc.

## Để có hiệu lực trên website thật

1. Giữ repository chứa backend ở chế độ **Private**. Lần kiểm tra không đăng nhập vào GitHub trả `404`; điều này chỉ xác nhận không đọc được repository công khai qua API ở lần đó, không chứng minh mọi quyền truy cập tài khoản đã được rà soát.
2. Push commit cập nhật và triển khai lại Vercel. Chỉ sửa file trên máy chưa thay đổi website đang chạy.
3. Sau triển khai, kiểm tra đường dẫn backend/source map không trả mã nguồn cả trước và sau đăng nhập. Kiểm tra các tài nguyên giao diện được phép vẫn tải được.
4. Gỡ hoặc bảo vệ deployment cũ/preview nếu chúng dùng cùng dữ liệu hoặc còn chứa mã frontend từng cần giữ kín. Repository Private không thu hồi những bản mã đã được người khác tải trước đó.
5. Giữ ZIP mã nguồn và bản sao lưu kỹ thuật ở máy riêng. Không đăng gói nguồn lên website hoặc gửi kèm cho người dùng nếu mục tiêu là giữ kín thuật toán. Đưa EXE chứa thuật toán cho máy khác cũng không bảo đảm giữ kín mã; dùng bản website để thuật toán ở lại máy chủ.

## Kiểm tra có thể chạy lại

```powershell
python -m cloud.asset_policy
python -m pytest -q tests/test_online_source_boundary.py
python tools/verify_cloud_review_ui.py
python tools/verify_cloud_neural_ui.py
```

Các kiểm tra dùng tài khoản, tin nhắn và database giả lập. Không thử mật khẩu, thay dữ liệu hoặc quét tải trên hệ thống thật. Chưa xác nhận triển khai production của bản sửa chỉ bằng các kiểm tra cục bộ này.

Kết quả ngày 21/10/2026: **530 ca đạt, 1 ca bỏ qua** (ca tích hợp Postgres của MFA cần database thử riêng). Kiểm tra trình duyệt sửa dòng, xuất/tải Excel và dashboard Cloud đều đạt; không ghi nhận lỗi JavaScript. [Bản ghi kiểm chứng](verification/online-code-privacy-2026-10-21.json).
