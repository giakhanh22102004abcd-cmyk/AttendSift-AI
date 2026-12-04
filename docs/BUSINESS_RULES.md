# Quy tắc chấm công được triển khai (không phải quy định pháp luật)

## Cập nhật ngày 22/10/2026: nghỉ có loại và định dạng Excel

Khi đã thiết lập danh sách nhân viên, yêu cầu ngôi thứ nhất ghi rõ ngày và loại `phép năm` hoặc `không lương` được đối chiếu người gửi rồi ghi vào đúng cột. Khoảng ngày được tách theo từng ngày; sáng/chiều được ghi 0,5 ngày. Tin không rõ loại nghỉ hoặc xin nghỉ theo giờ vẫn cần kiểm tra, không tự suy ra nghỉ không lương. Quy tắc này thay thế cách giữ mọi tin phép năm làm tin nguồn trong chế độ có danh sách nhân viên; chế độ cũ không có danh sách vẫn giữ nguyên.

Tin ghép về sớm và nghỉ được tách theo ngày, loại và thời lượng của từng yêu cầu. Theo cập nhật 27/10, “sẽ làm bù” là lựa chọn có làm bù: thời lượng nghỉ được ghi vào nhóm có bù, không cần xác nhận hoàn tất và không tự tạo/trừ OT. Ngày nhắc sau “bù cho…” không phải ngày đi trễ/về sớm. Thời gian gửi hiển thị theo UTC+7.

Trong tin có nhiều ngày nghỉ, nhãn trong ngoặc áp dụng cho mệnh đề chứa ngày đó. Ví dụ “nghỉ chiều 23/10 (làm bù), nghỉ cả ngày 26/10 (không lương)” không được biến thành hai ngày không lương. Theo xác nhận của người phụ trách, chỉ ghi nhận Có/Không làm bù theo tin; không bắt xác nhận cách bù. Nhãn này không tự sinh phút OT, trừ OT hoặc quy đổi ngày nghỉ thành phút đã bù. OT có bằng chứng ở một tin khác vẫn được giữ nguyên. Nếu trong một mệnh đề có các loại nghỉ mâu thuẫn, phải kiểm tra thay vì tự chọn loại.

Cả năm sheet có Excel Table và đường viền. Table chi tiết và tổng kết bao gồm các cột bổ sung cuối bảng; sheet CTV có Table riêng cho chi tiết và tổng theo người. Tiêu đề được gộp và căn giữa toàn chiều rộng. Các lần OT cùng loại nhưng khác ngày được giữ riêng.

**Bổ sung 27/10/2026:** “Em xin nghỉ…” được nhận dạng như “Em xin phép nghỉ…” khi người gửi khớp nhân sự. Yêu cầu nêu rõ nghỉ sáng/chiều một ngày và ghi “nghỉ bù” được lưu đúng loại **Nghỉ bù, 0,5 ngày**; không tự đổi thành phép năm/không lương hoặc trừ OT khi chưa có căn cứ nguồn OT. Nếu cùng ngày có nhãn loại nghỉ mâu thuẫn thì giữ kiểm tra. Lựa chọn “làm bù” và loại “nghỉ bù” được giữ riêng theo nội dung nguồn.

Tin ghép ngôi thứ nhất chỉ có một người được đối chiếu lại theo người gửi, ngày và từng yêu cầu. Các diễn giải AI trùng/sai loại được giữ để truy vết nhưng không tạo thêm công; cảnh báo AI cũ được bỏ khi yêu cầu đã xác minh đầy đủ. Về sớm chưa nêu có làm bù hay không vẫn chờ kiểm tra và chưa cộng vào nhóm phút nghỉ. Mâu thuẫn Chatwork ID thật vẫn giữ kiểm tra, không xác nhận chỉ vì trùng tên. Trường hợp nguồn ghi CTV nhưng danh sách đang là chính thức cần lưu đúng **ngày bắt đầu chính thức** rồi tạo phiên mới; không sửa dữ liệu nhân sự thật bằng quy tắc gắn tên trong mã nguồn.

| Đầu vào | Quy tắc kỳ vọng | Lưu ý kiểm tra |
|---|---|---|
| Một tin nêu 3 người OT 2h | 3 dòng, **mỗi người 120 phút** | Không chia 120/3 và không gán cho người gửi |
| Tin có cả ngày A và B | Dòng ngày A/B riêng theo ngữ cảnh | Ngày gửi không phải ngày sự kiện |
| Tiêu đề `Team ...: 20/10` | Ngày làm việc là 20/10 kể cả khi gửi 21/10 | Không bắt buộc phải có chữ “ngày” |
| Trích dẫn cả báo cáo có một người CTV | Nhãn CTV chỉ áp dụng cho người được gắn nhãn | Không dùng cả đoạn tin làm nhãn CTV cho đồng nghiệp |
| Một dòng có thời lượng không đọc được | Giữ dòng đó để kiểm tra; vẫn đối chiếu các dòng rõ ngày/người/phút | Riêng `1hh` đã được người dùng xác nhận là 1 giờ vào 21/10/2026; không tự đoán các kiểu sai khác |
| Bản cài mới chưa thiết lập danh sách | Chặn tạo phiên, yêu cầu thêm/nhập nhân viên | Không cho bấm xác nhận rồi tự đưa toàn bộ vào CTV |
| Tin nêu hai nhóm khác thời lượng | Áp phút tương ứng từng nhóm | Không sao chép thời lượng cuối cho nhóm khác |
| Báo cáo cho người thứ ba | Ghi nhân viên được nêu, không mặc định người gửi | Đối chiếu tên ngắn/tài khoản cẩn thận |
| Họ tên viết tắt | Giữ tên gốc nếu có bằng chứng OT | Không tự đoán mã nhân viên hoặc nhập nhằng danh tính |
| Danh tính không khớp danh sách chính thức | Xếp CTV theo quy tắc sản phẩm và xuất riêng sheet 5 | Danh sách thiếu có thể phân loại sai; cần quản trị dữ liệu |
| Tên khớp danh sách nhưng nguồn ghi CTV | Giữ nhóm chính thức theo danh sách, đưa sự kiện vào kiểm tra | Chưa cộng công khi còn xung đột |
| Tên khớp nhiều người | Chờ bằng chứng hoặc xác nhận đúng ID | Không dùng ID người báo hộ để xác minh cả nhóm |
| Tin chỉ xin nghỉ hoặc phép năm | Chỉ giữ tin nguồn, không tự cộng ngày nghỉ | Quy tắc hiện tại của sản phẩm, không phải chính sách chung |
| Tự báo về sớm 30 phút không làm bù | Ghi 30 phút có lương khi ngày/người/nội dung đủ căn cứ | Không trừ công, không cộng OT, không tự tạo ngày trống |
| Dòng thiếu căn cứ hoặc kiểm tra không hợp lệ | Xuất ở sheet kiểm tra; chưa cộng vào tổng | Người phụ trách sửa/xác nhận rồi xuất lại |
| Tin không có tuyên bố chấm công | Chỉ lưu nguồn | Không tạo công/OT do AI suy diễn |

**Về “nguyên văn”:** lớp lưu trữ tin gốc dùng nội dung Chatwork. Dòng hiển thị Excel có thể loại phần **tiêu đề người gửi bị sao chép trùng** ở đầu tin. Không nên tuyên bố bản Excel bảo toàn 100% byte-for-byte của mọi dữ liệu nếu chưa kiểm thử đối chiếu. Nếu cần bản chứng cứ bất biến, kiểm tra `body` và hash của bản ghi trong cơ sở dữ liệu gốc.

**Chất lượng nguồn:** Chatwork API hiện chỉ tải được một cửa sổ tin nhất định qua từng lần truy vấn; khi lịch sử trước đó chưa được thu thập đầy đủ, xuất Excel phải ghi rõ rủi ro thiếu dữ liệu. Không lấy khoảng trống nguồn làm bằng chứng vắng mặt.

Các quy tắc này mô tả phiên hiện tại có danh sách nhân viên; nhánh tương thích không có registry có thể giữ cách xử lý CTV cũ. Tạo phiên mới để dùng quy tắc mới. Xem [chính sách nghỉ có lương](CHINH_SACH_NGHI_30_PHUT_CO_LUONG.md) và [AI/bằng chứng](ARCHITECTURE.md).
# Bổ sung ngày 06/11/2026

- Khi chọn tháng xuất công, lấy thêm tin gửi trong 5 ngày đầu tháng kế tiếp (hết ngày 05, giờ Việt Nam). Chỉ cộng sự kiện có ngày làm việc thuộc tháng đang xuất; ngày gửi không thay thế ngày báo cáo. Tin phải có trong kho đã đồng bộ.
- Khoảng nghỉ ghi đầy đủ như `19/10–22/10` được tách thành ngày 19, 20, 21, 22; tổng 4 ngày nếu nghỉ cả ngày. Không tự bỏ các ngày nằm giữa hai mốc. `19/10–23/10` là 5 ngày; không tự ép theo con số ngày khai báo nếu mốc ngày khác nhau.
- Danh sách tin trên website mặc định thu gọn nội dung, nhấn từng tin để xem hoặc đóng lại; vẫn giữ bộ lọc và thứ tự mới nhất trước.
- File Excel chấm công không hiển thị cột Source ID và Event ID. Hai mã vẫn giữ trong cơ sở dữ liệu, snapshot và kết quả phân tích để đối chiếu/chống trùng; chỉ loại cột khi dựng file xuất. Từng sheet mở từ đầu bảng, giữ font nội dung 12 và tiêu đề 14/20.
- Bố cục đọc trên máy tính: năm sheet được phân bổ độ rộng gần nhau, cột tin nhắn rộng hơn cột số; bảng chi tiết mở ở ít nhất 80% thay cho 65%. Dòng tiêu đề tính theo số dòng chữ, có khoảng trống cho nút lọc; dòng dữ liệu tự tăng chiều cao đến giới hạn 409 điểm của Excel thay cho mức chặn 120 điểm. Cần cuộn dọc khi có nhiều dòng; Excel không tự biết kích thước màn hình người mở. Ngày liên quan xuống dòng theo từng ngày. Bảng tổng kết không cắt ngắn phần ngày nghỉ và lý do; loại nghỉ trống không hiển thị chữ `None`.
- Hiệu chỉnh theo ảnh WPS màn hình 1920 px: một đơn vị độ rộng cột tương ứng khoảng 10 px trên ảnh, thay cho ước tính 7 px trước đó. Tổng độ rộng hiển thị mục tiêu không vượt 1700 px, chừa khoảng trống cho mép bảng và thanh cuộn; không mở rộng riêng cột tin nhắn quá mức làm mất cột cuối. Đây là bố cục cho tỷ lệ trong ảnh, không phải khả năng tự nhận diện mọi màn hình của Excel.
