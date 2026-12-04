# Giao diện sáng · Vàng FFCC00

Toàn bộ AttendSift AI dùng nền trắng và xám sáng, chữ tối, vàng `#FFCC00` làm màu nhận diện. Nút chính có nền vàng và chữ tối; mục đang chọn dùng nền vàng nhạt. Chữ nhấn dùng vàng sẫm để đọc rõ trên nền trắng. Trạng thái thành công, cảnh báo và lỗi có màu riêng để dễ phân biệt khi thao tác.

| Vai trò | Màu |
| --- | --- |
| Nhấn chính | `#FFCC00` |
| Nền trang | `#F5F7FA` |
| Nền khối và ô nhập | `#FFFFFF` |
| Chữ chính | `#202632` |
| Chữ phụ | `#566171` |
| Chữ nhấn | `#806000` |
| Mục đang chọn | `#FFF5CB` |
| Đường phân cách | `#D9E0E8` |
| Viền ô nhập và nút phụ | `#808D9F` |
| Thành công / lỗi | `#187044` / `#AA3028` |

Đã phối đồng bộ trang đăng nhập, MFA/khôi phục, tổng quan, tin nhắn, xuất công, lịch sử, thiết lập, nhân viên, hộp thoại, biểu đồ, hiệu ứng 3D và favicon. Ô ngày/tháng/giờ dùng giao diện sáng của trình duyệt. Hạt 3D dùng cách hòa màu phù hợp nền trắng để vẫn nhìn thấy mô hình. Thứ tự bố cục, ID điều khiển và xử lý chấm công được giữ nguyên.

Màu chung của workspace nằm trong `static/brand-theme.css`, cùng các biến cỡ chữ, khoảng cách và bo góc. Lớp bố cục `static/workspace-shell.css` nạp sau cùng và dùng các biến này; xem [thiết kế giao diện làm việc](THIET_KE_GIAO_DIEN.md). Trang đăng nhập dùng `cloud/static/login-theme.css` riêng để không phát hành stylesheet workspace trước đăng nhập. Các CSS thành phần và bộ vẽ canvas/WebGL cũng dùng cùng tông màu. Chạy `python tools/sync_cloud_ui.py` để đồng bộ và tạo tài nguyên phát hành; quy tắc bảo vệ file vẫn áp dụng.

Đã kiểm tra Local/Cloud tại 320, 390, 768, 1024, 1440 và 1920 px: không tràn ngang, không lỗi JavaScript trong kịch bản. Kiểm tra trình duyệt MFA, khôi phục, sửa dòng và xuất/tải Excel đạt. Có ảnh kiểm tra cả bảy trang ở máy tính và điện thoại. Đã đo 1.098 mẫu chữ, nút và form bằng màu thực tế sau khi trình duyệt áp dụng CSS: thấp nhất **4,59:1**. Đây là kiểm tra mẫu, không phải chứng nhận toàn bộ trạng thái giao diện. Các kiểm tra phân phối tài nguyên, ranh giới mã máy chủ và dashboard đạt 43/43.

Ảnh dùng dữ liệu giả lập, không chứa dữ liệu nhân viên thật. Thay đổi chưa tự áp dụng lên production khi mới lưu/commit tại máy; cần Push và triển khai lại Vercel.

![Tổng quan trên máy tính](images/light-overview.png)

![Trang đăng nhập](images/light-login.png)

![Thiết lập trên điện thoại](images/light-settings-mobile.png)
