# Bật xác thực hai bước cho website

Website đã hỗ trợ mật khẩu kết hợp mã TOTP từ ứng dụng Authenticator. Tính năng **chỉ có hiệu lực sau khi chủ hệ thống ghép điện thoại, cấu hình khóa trên Vercel và triển khai bản mới**. Chưa cấu hình thì cách đăng nhập bằng mật khẩu hiện tại vẫn hoạt động.

## Thiết lập trên máy riêng

1. Cài dependency Cloud: `py -3.11 -m pip install -r requirements-web.txt`.
2. Trong terminal riêng, chạy `py -3.11 tools/setup_mfa.py`. Không chạy qua CI, chia sẻ màn hình hoặc nhờ công cụ chat chạy hộ; công cụ từ chối terminal không tương tác.
3. Trong Authenticator, thêm tài khoản bằng **khóa thiết lập** được công cụ hiện ra. Chọn mã theo thời gian (TOTP), 6 chữ số, chu kỳ 30 giây; tên gợi ý `AttendSift AI / administrator`.
4. Nhập mã đang hiện trên điện thoại vào terminal để xác minh ghép đúng. Nếu không khớp, công cụ dừng và không in cấu hình kích hoạt. Công cụ không tự lưu file hoặc thay đổi website.
5. Khi xác minh đạt, lưu `CHAMCONG_TOTP_SECRET` và `CHAMCONG_REQUIRE_MFA=1` vào biến môi trường **bí mật** của Vercel cho Production. Giữ khóa riêng trong nơi lưu trữ an toàn; không đưa vào GitHub, chat, ảnh chụp hay dịch vụ tạo QR trực tuyến.
6. Push mã nguồn mới và triển khai lại. Mở `/login` trong cửa sổ riêng tư, kiểm tra đăng nhập bằng mật khẩu + mã điện thoại. Giữ quyền truy cập Vercel để xử lý nếu thiết lập sai. Không đổi `CHAMCONG_SESSION_SECRET` chỉ để bật MFA, vì khóa kết nối đã lưu còn phụ thuộc vào secret này.

Có `CHAMCONG_TOTP_SECRET` hợp lệ thì MFA luôn bật, kể cả khi cờ REQUIRE_MFA là `0`. Đặt cờ thành `1` giúp máy chủ từ chối khởi động nếu khóa bị bỏ sót. Khóa sai định dạng cũng làm máy chủ từ chối khởi động, không tự chuyển sang đăng nhập chỉ bằng mật khẩu.

## Khi đăng nhập

- Cần đúng cả mật khẩu và mã điện thoại. Cùng một thông báo lỗi được dùng cho sai mật khẩu, sai/hết hạn mã hoặc mã đã sử dụng.
- Chấp nhận chu kỳ hiện tại và lệch tối đa một chu kỳ trước/sau để dung sai đồng hồ. Đồng bộ giờ trên điện thoại và máy chủ; nếu vừa dùng mã, đợi mã mới trước lần đăng nhập tiếp theo.
- Mã đã đăng nhập không thể dùng lại. Mốc thời gian đã nhận được lưu bằng giao dịch nguyên tử trong Postgres, dùng chung giữa các worker. Database chỉ lưu dấu vân tay khóa và mốc thời gian, không lưu mã OTP hay khóa TOTP tại đó. Khóa thật nằm trong biến môi trường máy chủ.
- Giới hạn thử đăng nhập hiện có áp dụng cả các lần thử mã OTP. Lỗi database không cho phép bỏ qua MFA.
- Khi bật, đổi hoặc tắt MFA, hoặc thay mật khẩu, phiên cũ không còn được chấp nhận trên bản đang áp dụng cấu hình mới. Cookie chỉ giữ dấu vân tay chính sách, không chứa mật khẩu, khóa TOTP hoặc OTP.

Bản cập nhật này cũng yêu cầu đăng nhập lại các phiên cũ chưa có dấu vân tay chính sách, kể cả khi chưa bật MFA.

## Mất điện thoại hoặc cần đổi khóa

Mã khôi phục mật khẩu **không tắt hoặc bỏ qua MFA**, cũng không tự đăng nhập. Nếu mất điện thoại, chủ hệ thống dùng quyền quản lý Vercel để ghép điện thoại mới bằng công cụ trên, thay khóa và triển khai lại. Nếu cần tắt khẩn cấp, phải bỏ khóa và đặt `CHAMCONG_REQUIRE_MFA=0` rồi triển khai; đây là thay đổi bảo mật tại hosting, không có nút tắt MFA từ trình duyệt. Bật lại sau khi xử lý xong.

Không xóa dấu vân tay/mốc MFA trong database để sử dụng lại mã. Thay khóa khi nghi bị lộ. Bật MFA riêng cho tài khoản GitHub, Vercel và dịch vụ dữ liệu; MFA của ứng dụng không bảo vệ tài khoản hosting bị chiếm quyền.

## Phạm vi bảo vệ

Đây vẫn là một tài khoản quản trị chung, chưa phải hệ thống phân quyền nhiều người. TOTP không chống được mọi hình thức lừa lấy mã, mã độc trên máy hoặc đánh cắp phiên đã đăng nhập. Retire hoặc bảo vệ các deployment cũ/preview có thể truy cập cùng database: cấu hình MFA mới không tự sửa mã đang chạy ở deployment cũ.

Kiểm tra bằng dữ liệu giả lập: `tests/test_cloud_mfa.py` và `python tools/verify_cloud_mfa_ui.py`. Kiểm tra đồng thời thật với Postgres: `tests/test_mfa_postgres.py`, chạy khi có `CHAMCONG_TEST_DATABASE_URL` trỏ tới database thử riêng; CI Linux có dịch vụ Postgres cho kiểm tra này. Không trỏ biến kiểm thử vào database thật.

Thiết kế dựa trên [PyOTP](https://pyauth.github.io/pyotp/): giữ bí mật khóa, chống dùng lại mã và giới hạn lần thử. Không dùng mã minh họa hoặc khóa trong fixture làm khóa thật.
