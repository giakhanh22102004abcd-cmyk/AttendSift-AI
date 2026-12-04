# Rà soát bảo mật ngày 20/10/2026

Đã sửa các điểm tìm thấy trong mã nguồn và kiểm tra lại bằng dữ liệu giả lập. Đây là đợt rà soát có giới hạn, không phải chứng nhận hệ thống không thể bị tấn công.

## Các thay đổi của đợt này

- Token CSRF và Bearer token chứa ký tự ngoài ASCII được từ chối an toàn. Trước đây `compare_digest` có thể phát sinh lỗi và trả `500`; nay CSRF sai trả `403`, Cron sai trả `401`. Không phát hiện vượt đăng nhập từ lỗi này.
- Chặn yêu cầu ghi có `Sec-Fetch-Site: cross-site` hoặc `same-site` trên cả Cloud và Local. Khi trình duyệt không gửi header này, kiểm tra Origin và CSRF hiện có vẫn hoạt động. Đăng nhập và khôi phục cũng chịu kiểm tra Fetch Metadata.
- Chatwork không tự theo HTTP redirect, tránh chuyển tiếp `X-ChatWorkToken` sang địa chỉ chuyển hướng. Kết nối AI đã tắt redirect từ trước.
- Nâng các thư viện có cảnh báo đã biết; bản Windows và Cloud dùng cùng các bản vá liên quan.

| Thư viện | Trước | Sau | Ví dụ cảnh báo đã đối chiếu |
| --- | --- | --- | --- |
| requests | 2.32.5 | 2.34.2 | [GHSA-gc5v-m9x4-r6x2](https://github.com/advisories/GHSA-gc5v-m9x4-r6x2) |
| cryptography | 46.0.3 | 50.0.2 | [GHSA-g6cj-pr64-35w5](https://github.com/advisories/GHSA-g6cj-pr64-35w5) |
| idna | 3.10 | 3.20 | [GHSA-65pc-fj4g-8rjx](https://github.com/advisories/GHSA-65pc-fj4g-8rjx) |
| urllib3 | 2.5.0 | 2.8.0 | [GHSA-8988-9cw3-xx77](https://github.com/advisories/GHSA-8988-9cw3-xx77) |

Một cảnh báo thư viện không đồng nghĩa ứng dụng đã bị khai thác; mức ảnh hưởng phụ thuộc đường xử lý thực tế. Ví dụ ứng dụng dùng Fernet, không sử dụng chức năng giải mã PKCS7 được nêu trong một số cảnh báo cryptography.

## Bằng chứng kiểm tra

- `python -m pytest -q`: **482 ca đạt**, gồm 19 ca mới về token bất thường, giả cookie, thiếu phiên máy chủ, yêu cầu ghi từ website khác và redirect Chatwork. Dữ liệu và khóa đều giả lập; không thử mật khẩu trên website thật.
- Kiểm tra trình duyệt đăng nhập Cloud: desktop, mobile, phản hồi sai mật khẩu và chuyển vào ứng dụng đều đạt; không lỗi JavaScript.
- Kiểm tra trình duyệt Cloud Neural: xuất Excel giả lập, các trang chức năng, hiệu ứng và kích thước màn hình đều đạt; không request lỗi hoặc POST ngoài ý muốn.
- Kiểm tra bố cục Local và Cloud ở chiều rộng 320, 390, 768, 1024, 1440, 1920 px đều đạt; không lỗi JavaScript.
- EXE Windows được tạo lại và chạy trong thư mục thử riêng: nạp WebView/requests/openpyxl/template đạt, máy chủ loopback khởi động được, token lỗi và yêu cầu ghi cross-site bị chặn. Kiểm tra này không xác nhận cửa sổ WebView2 nhúng trên mọi máy người nhận.
- OSV Query API: không có cảnh báo trả về cho **25 gói trong cây phụ thuộc Cloud đã cài** và **24 phiên bản khai báo của bản desktop** tại thời điểm kiểm tra. Cây Cloud được kiểm tra trên Windows/Python 3.11; chưa thực thi môi trường triển khai Linux/Python 3.12.
- Các GET chỉ đọc trên `attend-sift-ai.vercel.app`: `/login` trả `200`; các API cấu hình, phiên, nhân viên, hoạt động và `/workspace-assets/cloud.js` trả `401` khi chưa đăng nhập. `/static/cloud.js` trả `404`; các đường dẫn `.env`, `.git/config`, `cloud/app.py` không trả nội dung file. Kiểm tra này phản ánh bản đang chạy lúc rà soát, chưa chứng minh bản vá mới đã triển khai.

Các kiểm tra hồi quy hiện có cũng bao phủ phiên hết hạn, đăng xuất vô hiệu hóa cookie đã sao chép, giới hạn đăng nhập, khôi phục dùng một lần, đường dẫn tài nguyên, không lộ lỗi database, bảo vệ công thức Excel và xử lý workbook tải lên có giới hạn. Truy vấn SQL được rà soát dùng tham số; Cloud không nhận địa chỉ AI tùy ý từ trình duyệt.

## Giới hạn và việc cần vận hành

- Bản sửa cần được **Push origin và triển khai lại Vercel** để có hiệu lực trên website. Chưa xác nhận trạng thái triển khai của commit mới bằng phiên quản trị thật.
- Ứng dụng dùng một quyền quản trị chung, chưa có phân quyền nhiều người. Bản cập nhật tiếp theo đã bổ sung [MFA bằng Authenticator](MFA_SETUP.md); cần chủ hệ thống ghép điện thoại, cấu hình và triển khai trước khi có hiệu lực. Các con số kiểm thử trong báo cáo này thuộc đợt trước khi bổ sung MFA.
- Chưa kiểm tra trực tiếp cấu hình tài khoản GitHub/Vercel/Neon, firewall/WAF, quyền cộng tác viên, backup và toàn bộ lịch sử Git. Bật MFA cho các tài khoản quản lý; giữ repository Private nếu cần giữ kín nguồn; chỉ cấp quyền cho người cần dùng. Nếu khóa từng công khai, cần thu hồi và cấp lại khóa.
- Không thực hiện dò mật khẩu, thử tải lớn/DoS hoặc thay đổi dữ liệu thật. Chưa kiểm chứng khả năng chống mọi kiểu tấn công mạng, chuỗi cung ứng hoặc thiết bị bị chiếm quyền.
- Trình duyệt luôn có thể đọc HTML/CSS/JavaScript và dữ liệu đã được máy chủ gửi cho nó. Logic nghiệp vụ trên máy chủ không được phân phối qua các tài nguyên này. Tệp EXE chạy trên máy khác cũng có thể bị phân tích; không xem đóng gói EXE hay rút gọn JavaScript là ranh giới bảo mật.
- Tiếp tục theo dõi cảnh báo Dependabot và cập nhật thư viện; kết quả OSV hôm nay không bảo đảm không phát sinh lỗ hổng mới.

Tham khảo kiểm soát: [OWASP CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## Đợt bổ sung MFA

Đã thêm đăng nhập mật khẩu + TOTP, chống dùng lại mã qua Postgres và ràng buộc phiên với mật khẩu/cấu hình MFA. Khôi phục mật khẩu không tắt hoặc bỏ qua MFA. Chủ hệ thống phải [ghép điện thoại và bật cấu hình](MFA_SETUP.md); chưa xác nhận kích hoạt trên website thật.

Kết quả cục bộ: **516 ca đạt, 1 ca bỏ qua**. Ca bỏ qua cần Postgres thử riêng để kiểm tra nhiều worker cùng tranh chấp một mã; CI Linux đã được cấu hình dịch vụ Postgres cho ca này, chưa có kết quả chạy CI của commit mới. Không xem kiểm tra giả lập là thay thế kiểm tra Postgres thật.

Kiểm tra trình duyệt MFA, đăng nhập cũ và khôi phục đều đạt; MFA không tràn ngang ở 320/390/768/1440 px, không lỗi JavaScript. PyOTP 2.10.0 được ghim phiên bản; truy vấn OSV riêng cho phiên bản này không trả cảnh báo tại thời điểm kiểm tra. [Bản ghi kiểm chứng](verification/mfa-2026-10-20.json).
