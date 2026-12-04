# Rà soát README — 18/10/2026

## Mục tiêu lần sửa này

Giúp người mới hiểu bài toán, kiểm tra cách xử lý một tin nhắn và chọn cách chạy phù hợp. Cả README tiếng Việt và tiếng Anh dùng cùng ví dụ, đầu ra, thông tin triển khai và giới hạn.

| Nội dung | Thay đổi và bằng chứng |
| --- | --- |
| Giá trị sản phẩm | Mở đầu bằng vấn đề báo hộ, ngày làm và danh tính; liên kết thẳng website và hướng dẫn Windows |
| Ví dụ xử lý | Minh Quân/Đức Quân được tách riêng; Quân nhập nhằng chờ kiểm tra; Lan không có trong danh sách xếp CTV theo quy tắc. Liên kết `tests/test_public_regressions.py` |
| Đầu ra | Giải thích 5 sheet và bảng tổng đọc từ workbook; ghi rõ điều kiện chưa cộng vào tổng |
| Phạm vi triển khai | Local và Cloud đều có Neural Terminal; dữ liệu và cấu hình không tự đồng bộ |
| Chạy Windows | Đường dẫn `UngDung/ChamCong.exe`, `BAT_DAU.bat` và cách chạy trình duyệt dự phòng khớp công cụ đóng gói |
| Kiểm chứng | Công bố 429 test và SHA-256 EXE; tách kết quả kiểm tra trình duyệt với WebView2 nhúng chưa đạt |
| Phần lịch sử | Chuyển thông tin thay đổi giao diện và sửa lỗi sang CHANGELOG; bỏ chi tiết chế độ giao diện đã loại khỏi phần giới thiệu |

## Những việc README chưa thể thay thế

- Chưa có benchmark AI trên tập dữ liệu thật có đáp án được người phụ trách đối chiếu.
- Chưa đo thời gian thao tác trước và sau bằng quy trình lặp lại được.
- WebView2 nhúng cần được nghiệm thu trên máy người nhận; kiểm tra headless đã đạt không thay thế điều này.
- Website có đăng nhập quản trị, chưa phải sandbox công khai cho người xem tự trải nghiệm.
- Giấy phép sử dụng chưa được chủ dự án quyết định.

Không gắn điểm 9/10, chứng nhận cộng đồng hoặc nhãn sẵn sàng production. Đánh giá độc lập cần phản hồi người dùng và kết quả vận hành. [Phạm vi kiểm thử](TESTING.md) · [Bản ghi Windows](verification/windows-2026-10-18.json).
