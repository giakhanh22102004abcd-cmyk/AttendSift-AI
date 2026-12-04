# Phân loại theo ngày chính thức

Trong **Nhân viên → Sửa**, trường **Chính thức từ ngày** xác định mốc chuyển từ CTV sang nhân viên chính thức. Ví dụ dữ liệu giả lập: nhập `01/11/2026` thì ngày làm việc tháng 10 thuộc CTV, từ ngày 01/11 thuộc chính thức, kể cả khi tin báo tháng 10 được gửi sang tháng 11. Nhãn CTV cũ trong tin không ghi đè một mốc chính thức đã được người quản lý xác định; bằng chứng tên hoặc tài khoản mâu thuẫn vẫn phải kiểm tra.

Trường này không bắt buộc. Bỏ trống giữ cách xử lý cũ của danh sách. Khi chỉnh ngày bắt đầu, các phiên và file đã xuất không tự đổi vì từng phiên giữ bản chụp danh sách riêng. Cần tạo phiên phân tích mới sau khi lưu nhân viên. Nhân viên chưa đến ngày chính thức trong kỳ không được thêm vào tổng kết nhân viên chính thức của kỳ đó.

Trường dữ liệu riêng là `official_from` dạng `YYYY-MM-DD`, được kiểm tra ngày hợp lệ và giữ khi xuất/nhập danh sách. Nhập danh sách vẫn không ghi đè người đã có; muốn cập nhật ngày của người đang tồn tại phải bấm **Sửa** rồi **Lưu nhân viên**. Không đưa danh sách thật hoặc các ngày chuyển trạng thái của nhân sự lên GitHub.

Với tin đi trễ/về sớm ghi rõ “sẽ làm bù” hoặc “bù cho…”, hệ thống ghi nhận lựa chọn **Có làm bù** cùng thời lượng nghỉ; không yêu cầu xác nhận đã hoàn thành. Đây là phân nhóm phút nghỉ theo thông báo, không phải bằng chứng giờ làm bù thực tế và không tự tạo hoặc tiêu thụ OT. Ngày nhắc sau “bù cho…” là ngữ cảnh bù, không thay thế ngày đi trễ/về sớm. Yêu cầu không nêu cách bù, ngày hoặc người rõ ràng vẫn cần kiểm tra.
