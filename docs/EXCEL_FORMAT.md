# Mẫu Excel thống nhất — cập nhật 27/10/2026

Mục tiêu là giúp nhân sự đối chiếu tin, kiểm tra từng dòng và đọc tổng công thuận tiện, đồng thời giữ nguyên quy tắc tính toán. Mã truy vết nằm cuối bảng để các thông tin nghiệp vụ xuất hiện trước.

| Sheet | Mục đích | Nội dung chính |
|---|---|---|
| `1_TIN_NHAN_GOC` | Đối chiếu bằng chứng | Ngày giờ gửi, người gửi, nội dung, ngày công liên quan; Source ID cuối bảng. Bỏ cột trạng thái Thông tin/Có sự kiện và cột đếm sự kiện. |
| `2_CHAM_CONG` | Kiểm tra chi tiết nhân viên chính thức | Ngày công, nhân viên, loại nghỉ, lý do ngắn, làm bù, phép năm, không lương và OT tính lương; số ngày nghỉ trước nội dung gốc; Event ID/Source ID cuối bảng. Bỏ Hình thức bù, Ghi chú, Cần kiểm tra, OT thực tế và cột nghỉ 30 phút có lương/nghỉ sinh lý. |
| `3_TONG_KET` | Tổng hợp theo nhân viên | Giờ nghỉ, ngày phép, số lần đi trễ/về sớm, OT nghỉ bù và OT tính lương; bỏ OT thực tế cả phút lẫn giờ. Tổng số ngày nghỉ đứng trước nội dung lý do. |
| `4_CAN_KIEM_TRA` | Xử lý vấn đề cần xác nhận | Người, ngày, vấn đề và trạng thái xử lý; Source ID cuối bảng. |
| `5_CTV` | Theo dõi cộng tác viên riêng | Chi tiết và tổng theo người có Số phút OT, Số giờ OT = phút OT ÷ 60. Bỏ số ngày nghỉ, mã nhân sự, cột nghỉ 30 phút và phần giải thích phân loại. |

Font **Arial** xuyên suốt: nội dung **12**, tiêu đề cột **14 đậm**, tiêu đề chính **20 đậm**. Nền tiêu đề xanh xám nhạt `D8E6EF`, dòng dữ liệu `EAF0F4` xen nền dịu `F7F9FA`, chữ tối. Màu tab giống nhau. Không dùng Table Style tối để ghi đè màu ô.

Khung ngoài đen đậm, đường kẻ giữa ô đen mảnh. Tiêu đề chính căn giữa, không có “Bản tạm/Ghi tạm”. Cột “Làm bù” và các tiêu đề khác không có dấu hỏi. Bỏ toàn bộ dòng giải thích dưới tiêu đề ở cả năm sheet. Việc bỏ dòng này không xác nhận dữ liệu: các dòng còn thiếu bằng chứng vẫn nằm ở bảng kiểm tra và không được cộng vào tổng.

Cố định bốn hàng đầu ở mọi sheet; bật xuống dòng, giới hạn chiều rộng và tính chiều cao dòng theo nội dung, tối đa 120 point để tin dài không kéo giãn toàn bảng. Cột số rộng 14, tên 24, lý do 30, nội dung gốc 42. Lý do hiển thị tối đa 100 ký tự; tin gốc đầy đủ vẫn được giữ trong ô và có thể mở rộng để đọc. Không sửa bằng chứng nguồn trong cơ sở dữ liệu. Khi in, lặp bốn hàng tiêu đề và dùng trang ngang.

Ngày được tạo bởi báo cáo hiển thị `dd/mm/yyyy`, giờ gửi riêng. Riêng thời điểm gửi ở bảng kiểm tra được ghi thành chữ hai dòng: `dd/mm/yyyy` rồi `hh:mm:ss`, định dạng ô Text, để WPS không thay ngày giờ bằng `####` do định dạng ngày dạng số. Ngày ở các bảng dùng tính toán/lọc vẫn giữ dạng ngày; dữ liệu gốc không đổi. Chuỗi ngày liên quan và ngày trong ghi chú hiển thị theo Việt Nam. Không sửa chữ ngày tháng nằm trong tin gốc; ngày AI sai vẫn được giữ ở bảng kiểm tra để sửa.

“Số lần về sớm”, “Số lần đi trễ”, “Số ngày nghỉ”, “Tổng số ngày nghỉ” dùng tên thống nhất, bỏ “mọi loại”. Cột nghỉ 30 phút có lương/nghỉ sinh lý và tổng phút nghỉ có lương được bỏ khỏi file, nhưng chính sách tính toán bên trong giữ nguyên, không chuyển thời gian được trả lương sang phút nghỉ không bù. Bảng kiểm tra bỏ “/ Ghi chú” khỏi tiêu đề chính và dùng “Vấn đề cần xác nhận”.

Kết quả công thức được tính trước khi bỏ cột, sau đó ánh xạ sang bố cục cuối để Excel vẫn có kết quả lưu sẵn. Bộ đọc tổng quan dùng OT thực tế nếu đọc file cũ có cột này; với mẫu mới, dùng OT tính lương đang hiển thị. CTV không còn số ngày nghỉ trong file nên bộ đọc không tự suy ra ngày nghỉ từ tin gốc.

Số giữ kiểu số để cộng và lọc; định dạng địa phương Việt Nam với nhóm hàng nghìn và tối đa hai chữ số thập phân khi cần, không ép đuôi `,00`. Ví dụ theo thiết lập dấu phân cách Việt Nam: `3,5`, `45,6`, `1.999`. Excel/WPS có thể dùng dấu phân cách của hệ điều hành; không thay số thành chuỗi chỉ để đổi dấu. Giá trị tính toán đầy đủ được giữ nguyên.

Khi chuyển cột, công thức được chuyển theo và bộ nhớ kết quả Excel được tạo lại. Bộ đọc tổng quan hỗ trợ cả bố cục cũ lẫn mới. Những file đã tải trước đó không tự thay đổi; cần xuất file mới sau triển khai.
