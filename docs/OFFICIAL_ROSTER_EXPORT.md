# Giữ đủ nhân viên chính thức trong báo cáo

Bản sửa ngày 22/10/2026 xử lý hai vấn đề: thiếu nhân viên không có sự kiện được tính và tên Chatwork đầy đủ có thứ tự khác tên trong danh sách.

## Bảng tổng kết

`3_TONG_KET` lấy đủ nhân viên đang hoạt động trong **snapshot danh sách của phiên**. Người chưa có sự kiện hợp lệ vẫn có dòng với OT / nghỉ bằng 0, kèm ghi chú để xem sheet kiểm tra khi có dữ liệu chờ xác minh.

Không tạo sự kiện giả trong `2_CHAM_CONG`, không chuyển dòng chờ kiểm tra thành công đã xác nhận. Nhân viên đã ngừng hoạt động trong snapshot không được thêm vào bảng chỉ vì còn trong danh sách lịch sử. Hai người trùng tên có nhãn ID riêng để công thức không cộng nhầm. Các phiên cũ giữ nguyên snapshot của mình.

## Tên đầy đủ bị đảo thứ tự

Ví dụ giả lập: danh sách ghi **Lê Thị Mai Bình**, Chatwork ghi **Binh Le Thi Mai**. Hệ thống hỗ trợ đối chiếu đủ từ của tên từ ba từ trở lên, khi phần cuối được chuyển lên trước; không dùng sửa lỗi chính tả, sắp xếp tùy ý các từ hoặc tên ngắn bị đảo để tự chọn người.

Nếu dạng không dấu khớp nhiều nhân viên, kết quả vẫn cần xác nhận. Hai tên có dấu khác nhau vẫn được phân biệt. Account ID mâu thuẫn tiếp tục giữ dòng để kiểm tra; tên người gửi báo hộ không tự chứng minh công thuộc người đó.

Tên thường dùng được người phụ trách đăng ký vẫn là cách rõ ràng để lưu tên Chatwork khác với tên chính thức. Danh sách nhân viên phải có đúng người; việc đối chiếu tên không tự tạo một nhân viên mới hoặc biến người ngoài danh sách thành chính thức.

## Cập nhật website

1. Đưa bản mã nguồn mới lên môi trường Cloud bằng quy trình triển khai đang dùng.
2. Trong **Nhân viên**, kiểm tra danh sách riêng của website; nhập bổ sung người còn thiếu hoặc thêm tên Chatwork vào tên thường dùng của đúng người.
3. Tạo **phiên phân tích mới** cho kỳ cần xuất rồi tải Excel mới. Mã revision mới tránh dùng lại kết quả của chính sách cũ.

File bổ sung nhân sự thật được bàn giao riêng bên ngoài repository. Import chỉ thêm người chưa có, không ghi đè / kích hoạt lại người cũ; cần kiểm tra trạng thái và tên thường dùng trên web khi nhân viên đã tồn tại. Local và Cloud có kho riêng, vì vậy danh sách đã có ở EXE không chứng minh đã có trên website.

## Kiểm chứng

554 kiểm thử đạt, 1 kiểm thử cần PostgreSQL bị bỏ qua. Có hồi quy cho nhân viên không phát sinh, người có dòng pending, tên trùng, công thức / cache Excel, đối chiếu tên đầy đủ đảo thứ tự, xung đột Account ID và luồng Cloud từ phân tích tới workbook. Báo cáo: [bản ghi kiểm chứng](verification/official-roster-2026-10-22.json).

Kiểm thử dùng dữ liệu giả lập, không chứng minh dữ liệu hay deployment online đã được thay đổi. Không dựng lại EXE trong lần sửa dành cho website này.
