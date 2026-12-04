# Vận hành website AttendSift AI 1.0.2

## Xác thực hai bước cho quản trị

Đã có đăng nhập bằng mật khẩu + mã Authenticator, chống dùng lại mã và vô hiệu hóa phiên khi thay chính sách bảo mật. Xem [hướng dẫn ghép điện thoại và bật MFA](MFA_SETUP.md). Chủ hệ thống cần thiết lập khóa riêng trên Vercel rồi triển khai; tính năng chưa tự bật khi chỉ cập nhật mã nguồn.

## Khôi phục mật khẩu bằng mã riêng của chủ hệ thống

1. Trên máy riêng, mở terminal tại thư mục mã nguồn và chạy `py -3.11 tools/create_recovery_code.py`. Không chạy qua CI hoặc terminal chia sẻ màn hình.
2. Lưu **OWNER RECOVERY CODE** vào nơi riêng tư ngoài repository. Đây là mã cho phép đặt lại mật khẩu quản trị; không gửi mã vào chat, email hỗ trợ, log hoặc GitHub.
3. Trong Vercel → Environment Variables, tạo `CHAMCONG_RECOVERY_CODE_SHA256` bằng **giá trị hash** mà công cụ in ra. Không nhập mã gốc vào biến này. Chọn đúng môi trường cần dùng và redeploy.
4. Tại `/login`, chọn **Quên mật khẩu?**, nhập mã gốc và mật khẩu mới (12–128 ký tự), xác nhận lại rồi đăng nhập.

Mỗi mã chỉ được dùng một lần. Sau khi sử dụng, tạo mã mới, cập nhật hash trên Vercel và redeploy để chuẩn bị cho lần khôi phục sau. Mã dự phòng do chủ hệ thống giữ không tự hết hạn; nên thay khi nghi bị lộ. Tính năng không gửi email và không biết mật khẩu hiện tại.

Máy chủ chỉ lưu hash mật khẩu mới trong `cc_settings`, đánh dấu hash mã đã dùng và thu hồi mọi phiên đăng nhập cũ trong cùng một giao dịch. Không cần migration mới nếu database đã có schema hiện tại. Mật khẩu đặt lại áp dụng cho các deployment dùng cùng database và cùng hash mật khẩu khởi tạo. Khi chủ hệ thống thay `CHAMCONG_ADMIN_PASSWORD_HASH`, cấu hình khởi tạo mới được ưu tiên thay cho mật khẩu đặt lại gắn với hash cũ. Không đổi session secret khi chỉ khôi phục mật khẩu: các khóa kết nối đang lưu còn dùng secret đó để giải mã.

Nếu chưa cấu hình mã, giao diện thông báo chưa kích hoạt và không cho gửi yêu cầu khôi phục. Mã sai/đã dùng có cùng thông báo; có giới hạn lần thử và kiểm tra Origin/Host. Kiểm tra tự động: `tests/test_password_recovery.py` và `python tools/verify_cloud_recovery_ui.py` với dữ liệu giả lập.

Tham chiếu thiết kế: [OWASP về khôi phục mật khẩu](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html). Mã dự phòng được tạo ngẫu nhiên, không xuất hiện trong URL và không tự đăng nhập sau khi đổi mật khẩu.

## Giao diện đăng nhập có chuyển động

`login-webgl.js` dùng Three.js có sẵn trong repository để dựng lõi đa diện, vòng quỹ đạo, hạt và mặt lưới 3D. `login-scene.js` điều khiển thời gian, phối cảnh theo con trỏ và lớp hạt nền; khi WebGL không khả dụng, hiệu ứng Canvas vẫn hoạt động. Hai phần không truy cập dữ liệu hay gửi API. Hiệu ứng tự chạy khi mở trang và dừng khi tab bị ẩn. Nút điều khiển cho phép tạm dừng hoặc tiếp tục.

## Dependency và cơ sở dữ liệu

`requirements.txt` tại gốc chứa trực tiếp các dependency Cloud để bộ đọc requirements của Vercel xử lý được. `requirements-web.txt` tham chiếu ngược về file gốc cho pip và bộ cài dev. Không chuyển file gốc thành `-r requirements-web.txt`: deployment đã gặp `PYTHON_REQUIREMENTS_PARSE_ERROR` với cấu trúc đó.

Website dùng Flask trên Vercel và PostgreSQL trên Neon. Local Windows dùng SQLite riêng; hai bản không tự trao đổi dữ liệu.

Dùng `.env.example` và phần kiểm tra cấu hình trong `cloud/app.py` làm tham chiếu. Thiết lập DATABASE_URL, session secret, password hash quản trị, allowed hosts và CRON_SECRET qua biến môi trường hosting; không đưa giá trị thật vào repository. Retention dùng bảng đã có, không cần migration riêng. Cài mới database vẫn cần chạy `python -m cloud.migrate` trong môi trường đã cấu hình.

## Khi bảng Chính thức trống nhưng CTV có dữ liệu

Đăng nhập quản trị không tự tạo danh sách nhân viên. Mở tab Nhân viên để kiểm tra họ tên, tên thường dùng và trạng thái hoạt động. Phiên phân tích giữ bản danh sách tại thời điểm tạo; nhập/sửa danh sách sau đó không thay đổi phân nhóm hoặc file Excel cũ. Sau khi sửa danh sách, tạo phiên mới cùng tháng rồi phân tích và xuất lại.

Dashboard cảnh báo danh sách hiện tại trống, phiên được tạo với danh sách trống, hoặc phiên dùng phiên bản danh sách cũ. Nếu danh sách không thay đổi mà tổng chính thức vẫn trống, kiểm tra các dòng chính thức ở sheet 4_CAN_KIEM_TRA và tên thường dùng. Không tự chuyển toàn bộ CTV sang chính thức. File tải lên để xem chỉ được đọc, không tự đối chiếu lại với danh sách hiện tại.

Trang đăng nhập dùng `cloud/templates/login.html` và `cloud/static/login.css`, `login.js`. Chạy `python tools/sync_cloud_ui.py` sau khi sửa tài nguyên Cloud để cập nhật đường phân phối `cloud/assets/` (workspace assets) and `public/static/` (login assets only). Kiểm tra bằng `python tools/verify_cloud_login_ui.py` (cần dependency UI test và Edge).

## Kiểm tra deployment

Cloud sử dụng giao diện Neural Terminal chung với Local. Sau khi chỉnh các tài nguyên giao diện dùng chung trong `static/`, chạy `python tools/sync_cloud_ui.py` để đồng bộ sang `cloud/static/` và `cloud/assets/` (workspace assets) and `public/static/` (login assets only). Giữ `cloud.js` cho các thao tác Cloud; `neural-cloud.js` chuyển dữ liệu Cloud sang định dạng dashboard chung. Không thay bằng `app.js` của Local.

Dashboard đọc số tin của phòng đang chọn, tối đa 500 mốc tin gần nhất, tối đa 100 phiên và thống kê hoạt động 7 ngày. Bảng tổng theo người đọc trực tiếp file Excel đã xuất trong Neon (có kiểm tra hash), hoặc file người dùng chọn; file tải lên chỉ được đọc trong bộ nhớ. Phiên đang phân tích không dùng kết quả phiên cũ thay thế.

Kiểm tra giao diện bằng `python tools/verify_cloud_neural_ui.py` sau khi cài requirements dev và UI test, trên máy có Microsoft Edge. Công cụ dùng dữ liệu giả lập, kiểm tra desktop/mobile, các tab cũ, hiệu ứng 3D, lỗi JavaScript/CSP và các yêu cầu mạng lỗi; ảnh và báo cáo nằm trong `artifacts/cloud-neural/` (không đưa lên Git).

1. Kiểm tra deployment đúng commit và trạng thái Ready.
2. Đăng nhập website, kiểm tra phòng và nhà cung cấp AI.
3. Đồng bộ, đối chiếu số tin và bộ lọc. Thời gian hiển thị GMT+7.
4. Xem log `/api/cron/sync`; HTTP 200 chỉ xác nhận yêu cầu hoàn tất, vẫn cần kiểm tra kết quả nghiệp vụ.
5. Giữ `cloud/static/cloud.js` và `public/static/cloud.js` cùng nội dung; tải lại Ctrl+F5.

## Cron và retention

Lịch `0 6 * * *` trong vercel.json tương ứng mốc dự kiến 13:00 giờ Việt Nam mỗi ngày. Cấu hình lịch không cam kết thời điểm thực thi chính xác của hosting.

Endpoint yêu cầu Bearer CRON_SECRET tối thiểu 32 ký tự. Cron đã xác thực được ngoại lệ host khi deployment URL thay đổi. Không đưa token vào URL hoặc ảnh hỗ trợ.

## Sửa lỗi “Host không hợp lệ” trên Vercel

Khi `VERCEL=1`, ứng dụng tự thêm chính xác các hostname từ `VERCEL_URL`, `VERCEL_BRANCH_URL` và `VERCEL_PROJECT_PRODUCTION_URL` vào danh sách cho phép. Không tin `X-Forwarded-Host`, không mở toàn bộ `*.vercel.app`. Các biến này phải là hostname thuần, không có `https://`, cổng hoặc đường dẫn.

Với tên miền riêng, đặt `CHAMCONG_ALLOWED_HOSTS` thành danh sách hostname cách nhau bằng dấu phẩy, ví dụ `attend-sift-ai.vercel.app,attendance.example.com`. Khi chạy ngoài Vercel, biến này vẫn bắt buộc. Nếu Vercel chưa cung cấp biến hệ thống, bật **Automatically expose System Environment Variables** trong Project Settings rồi redeploy. Sau khi sửa biến môi trường phải tạo deployment mới.

Kiểm tra `/login` trên URL production và deployment mới: trả 200; `/` khi chưa đăng nhập chuyển tới `/login`; `/api/config` khi chưa đăng nhập trả 401. Host ngoài danh sách phải tiếp tục trả 403. Không cần thay session secret hoặc mật khẩu để sửa lỗi host.

Tham chiếu: [biến hệ thống Vercel](https://vercel.com/docs/environment-variables/system-environment-variables), [an toàn Host header trong Flask](https://flask.palletsprojects.com/en/stable/web-security/#host-header-validation).

Mỗi lần cron hợp lệ: dọn dữ liệu quá hạn trong một giao dịch PostgreSQL, ghi số lượng dọn, rồi đồng bộ Chatwork. Nếu đồng bộ sau đó lỗi, bước dọn đã hoàn tất. Nếu dọn lỗi, rollback giao dịch dọn và cron trả lỗi. Phiên đang có lease được hoãn tới lần sau.

Đọc [chính sách 3 tháng](RETENTION_3_MONTHS.md) trước khi triển khai. Ứng dụng không tự khôi phục dữ liệu đã xóa. Tải báo cáo cần giữ; chỉ dựa vào backup nhà cung cấp khi đã kiểm tra điều kiện tài khoản.

## Dung lượng và nghiệm thu

Theo dõi Storage và hạn mức thực tế trong console Neon/Vercel. Dữ liệu 3 tháng vẫn có thể vượt quota nếu lượng tin hoặc file lớn. PostgreSQL có thể tái sử dụng chỗ trống sau DELETE; dung lượng hiển thị không nhất thiết giảm ngay.

Trên PostgreSQL staging độc lập, tạo dữ liệu trước, đúng và sau cutoff; thử cron hợp lệ và không hợp lệ; đối chiếu file, phiên, message version và settings. Không dùng production để thử xóa.

Xác nhận API thật bằng tài khoản được phép và mở Excel bằng Microsoft Excel. Ghi ngày, phiên bản và kết quả trong biên bản bàn giao.
