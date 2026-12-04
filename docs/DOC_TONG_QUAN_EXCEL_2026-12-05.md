# Đọc tổng quan file Excel bất thường — 05/12/2026

Tài liệu này ghi lại lần sửa hàm `read_workbook_summary` trong `src/app/workbook_view.py`. Hàm này đọc file Excel để hiện bảng tổng quan nhân viên ở cả bản Local và bản Cloud. Trước khi sửa, nhiều loại file hỏng hoặc khác thường làm máy chủ trả lỗi 500. Một loại file làm dừng hẳn tiến trình máy chủ. Một số file khác, chỉ vài KB, làm máy chủ dùng hàng trăm MiB đến vài GiB bộ nhớ, bắt mọi yêu cầu khác chờ nhiều giây, hoặc để lại chữ của chúng trong bộ nhớ tiến trình cho tới khi khởi động lại. Mọi file thử trong tài liệu là workbook giả lập.

## 1. Tóm tắt

- Mọi lỗi do file gây ra nay được trả lời bằng mã 400 thay cho lỗi 500. Bản Local kèm thông báo của hàm đọc, thường là "File Excel không hợp lệ.", và không ghi dòng lỗi. Bản Cloud kèm thông báo chung "Dữ liệu hoặc cấu hình không hợp lệ." và không ghi sự kiện lỗi nội bộ.
- Hàm đọc lại từng phần của gói, mỗi lần tối đa 1 MiB, trước khi phân tích. Gói chỉ được nhận khi mọi phần được lưu thẳng hoặc nén deflate như Excel ghi, và chứa đúng kích thước và checksum mà gói khai báo. Trước đây một phần mà openpyxl tự đọc có thể chứa nhiều hơn kích thước khai báo: một file 1 MB làm hàm giải nén 1 GiB và dùng khoảng 2 GiB bộ nhớ.
- File có khai báo DTD (`<!ENTITY`, `<!ATTLIST`, `<!ELEMENT`, `<!NOTATION`) ở bất kỳ phần nào bị từ chối trước khi phân tích ([mục 4](#4-vì-sao-chặn-khai-báo-dtd-và-bảng-mã-lạ)). Trước đây:
  - một file 57 KB chứa chuỗi 10.000 thực thể lồng nhau làm dừng tiến trình máy chủ (CVE-2024-8176);
  - một file 8 KB khai báo giá trị mặc định 1 MiB cho một thuộc tính làm tiến trình dùng 640 MiB bộ nhớ;
  - một file 393 KB khai báo 160.000 thuộc tính giữ tiến trình khoảng 5 giây, trong lúc đó mọi yêu cầu khác phải chờ (CVE-2026-45186).
- File có phần khai báo bảng mã ngoài sáu bảng mã mà trình phân tích XML tự đọc bị từ chối trước khi phân tích. Trước đây một tên bảng mã không tồn tại gây lỗi 500, và một file 11 KB để lại một tên dài 4.000.005 ký tự trong kho bảng mã của Python.
- Chữ lấy từ file không còn ở lại trong bộ nhớ qua cảnh báo của openpyxl và Pillow hay qua bộ nhớ đệm biểu thức chính quy. Trước đây mỗi file 40 KB có thuộc tính tùy chỉnh mang tên dài 32 MiB để lại 32 MiB trong tiến trình cho tới khi khởi động lại; mỗi file 13 KB có sheet biểu đồ lặp tên một sheet khác để lại khoảng 17 MiB.
- Workbook ghi theo luồng (sheet không khai báo kích thước, hoặc chỉ khai báo ô A1) nay được đọc đúng thay vì báo lỗi 500.
- Số quá lớn để biểu diễn bằng số thực và tổng ngày nghỉ CTV bị tràn được ghi là chưa biết. Trước đây trường hợp đầu gây lỗi 500, trường hợp sau trả về `Infinity`, giá trị JSON mà trình duyệt không đọc được.
- Lỗi trong chính mã của ứng dụng, kể cả ở bước kiểm tra gói và kiểm tra khai báo XML, vẫn hiện là lỗi máy chủ, không bị che thành "file không hợp lệ".

Hàm được dùng ở bốn đường dẫn:

| Bản | Đường dẫn | Dùng khi |
| --- | --- | --- |
| Local | `GET /api/export/<sid>/workbook-summary` | Xem file Excel của phiên đã xuất |
| Local | `POST /api/dashboard/workbook-summary` | Chọn một file Excel trên máy để xem |
| Cloud | `GET /api/sessions/<sid>/workbook-summary` | Xem file Excel đã lưu của phiên |
| Cloud | `POST /api/dashboard/workbook-summary` | Chọn một file Excel trên máy để xem |

Đường nhập dữ liệu `POST /api/data/import` của bản Local dùng mã khác và không nằm trong lần sửa này ([mục 6](#6-giới-hạn-còn-lại)).

## 2. Trước và sau

Mỗi file thử được đọc trong một tiến trình riêng, một lần bằng hàm ngày 04/12 và một lần bằng hàm hiện tại, để thấy cả trường hợp tiến trình dừng. Một luồng khác chạy cùng lúc đo thời gian nó phải chờ. File thử là workbook giả lập của `tests/test_workbook_view.py`, mỗi file chỉ sửa một chỗ. Số đo của hàm ngày 04/12 với hai file chứa 1 GiB và với trường hợp 5.000 phần tử lấy từ vòng rà soát thứ hai, vì đọc lại chúng bằng hàm cũ cần nhiều bộ nhớ hơn máy đo còn trống.

| Loại file | Hàm ngày 04/12 | Sau khi sửa |
| --- | --- | --- |
| **Gói zip** | | |
| Zip đòi phiên bản giải nén mới hơn | Lỗi 500 | 400 |
| Một phần nén bằng phương pháp không được hỗ trợ | Lỗi 500 | 400 |
| Một phần bị đánh dấu mã hóa | Lỗi 500 | 400 |
| Một phần sai checksum, ở phần openpyxl không đọc | Đọc bình thường | 400 |
| Một phần nén bzip2 hoặc LZMA, hai phương pháp Excel không dùng | Đọc bình thường | 400 |
| Tiêu đề cục bộ của một phần mất chữ ký, ghi tên khác hoặc mang cờ lạ | Đọc bình thường | 400 |
| Một phần chứa ít hơn hoặc nhiều hơn kích thước khai báo | Đọc bình thường | 400 |
| `[Content_Types].xml` nén deflate, thêm 1 GiB số 0 sau nội dung khai báo (file 1 MB) | Đọc bình thường sau khi giải nén 1 GiB: 2,6 giây, đỉnh bộ nhớ 2.085 MiB | 400 sau 0,01 giây, đỉnh 32 MiB |
| Phần openpyxl không đọc, nén bzip2, chứa 1 GiB (file 8 KB) | Đọc bình thường | 400 trước khi giải nén, đỉnh 31 MiB |
| **Khai báo DTD và bảng mã** | | |
| Chuỗi 10.000 thực thể lồng nhau trong một sheet (57 KB) | **Tiến trình máy chủ dừng** (mã 0xC00000FD, tràn ngăn xếp) | 400 |
| Chuỗi thực thể ngắn, mã UTF-8 hoặc UTF-16, kể cả ở phần openpyxl không đọc | Đọc bình thường | 400 |
| Giá trị mặc định 1 MiB cho một thuộc tính, 600 phần tử (8 KB) | Đọc được, đỉnh bộ nhớ 640 MiB | 400, đỉnh 33 MiB |
| Như trên, 5.000 phần tử (8 KB) | Cần khoảng 5 GiB bộ nhớ | 400, đỉnh 33 MiB |
| 160.000 khai báo thuộc tính (393 KB) | Đọc được sau 5,1 giây; luồng khác chờ 5,1 giây | 400 sau 0,01 giây |
| Khai báo kiểu phần tử hoặc ký hiệu (`<!ELEMENT`, `<!NOTATION`) | Đọc bình thường | 400 |
| Khai báo một bảng mã có thật nhưng ngoài sáu bảng mã trình phân tích tự đọc | Đọc bình thường | 400 |
| Khai báo một bảng mã không tồn tại, tên dài 4.000.000 chữ cái (11 KB) | Lỗi 500; tên 4.000.005 ký tự ở lại trong bộ nhớ | 400, không giữ gì |
| **Cấu trúc workbook** | | |
| Phần workbook bị cắt cụt, sheet không phải XML, sheet không có tên | Lỗi 500 | 400 |
| Sheet biểu đồ mang tên một sheet cần đọc | Lỗi 500 | 400 |
| Sheet biểu đồ trùng tên (không phân biệt hoa thường) với một sheet đứng trước, tên dài 240.000 chữ cái (10 KB) | Đọc đúng; 240.049 ký tự ở lại trong bộ nhớ đệm biểu thức chính quy | Đọc đúng, không giữ gì |
| **Nội dung sheet** | | |
| Sheet bị cắt trước dòng đầu, hoặc không đóng thẻ | Lỗi 500 | 400 |
| Ô trỏ tới một chuỗi dùng chung không tồn tại | Lỗi 500 | 400 |
| Mục độ rộng cột thiếu cột đầu, lề trang không phải số | Lỗi 500 | 400 |
| Số dài hơn 4.300 chữ số | 400 kèm thông báo tiếng Anh của Python | 400 |
| Số lớn hơn số thực lớn nhất (400 chữ số) | Lỗi 500 | Đọc được, ô đó là chưa biết |
| Tổng ngày nghỉ CTV vượt số thực lớn nhất | Trả `Infinity`, trình duyệt không đọc được phản hồi | Đọc được, tổng là chưa biết |
| **Cảnh báo của thư viện** | | |
| Thuộc tính tùy chỉnh không có giá trị, tên dài 32 MiB (40 KB) | Đọc được; 32 MiB chữ in ra luồng lỗi chuẩn và ở lại trong bộ nhớ | Đọc được; không in, không giữ gì |
| Ảnh trong sheet biểu đồ lớn hơn 89.478.485 điểm ảnh (9 KB) | Đọc được; một câu cảnh báo 102 ký tự in ra và ở lại trong bộ nhớ, mỗi kích thước ảnh một câu | Đọc được; không in, không giữ gì |
| **File hợp lệ do công cụ khác ghi** | | |
| Workbook ghi theo luồng (sheet chỉ khai báo ô A1) | Lỗi 500 | Đọc đúng |
| Sheet không khai báo kích thước | Lỗi 500 | Đọc đúng |
| Workbook thông thường | Đọc đúng | Đọc đúng, kết quả giống hệt |

"400" ở cột sau khi sửa là lỗi của file: bản Local kèm thông báo "File Excel không hợp lệ.", bản Cloud kèm thông báo chung "Dữ liệu hoặc cấu hình không hợp lệ.". Nếu phần sai checksum là phần openpyxl có đọc, hàm ngày 04/12 đã trả 400. Với file có thuộc tính tùy chỉnh, đỉnh bộ nhớ trong lúc đọc vẫn là 224 MiB ở cả hai hàm; chỗ khác nhau là phần bộ nhớ còn bị giữ sau khi đọc xong.

Với cả 47 loại file hỏng trong `tests/test_workbook_view.py`, đọc theo cùng cách, hàm ngày 04/12 trả lỗi 500 cho 18 loại, đọc như file bình thường 24 loại và trả 400 cho 5 loại. Hàm hiện tại trả 400 cho cả 47 loại.

## 3. Thay đổi trong mã

1. **Lỗi khi mở và phân tích file là lỗi của file.** Trước đây hàm chỉ bắt ba loại lỗi (`BadZipFile`, `OSError`, `KeyError`). Zip và openpyxl báo file hỏng bằng nhiều loại lỗi khác (`ParseError`, `TypeError`, `AttributeError`, `NotImplementedError`…), nên hàm nay bắt mọi lỗi khi mở gói zip và khi openpyxl nạp workbook, rồi trả "File Excel không hợp lệ.".
2. **Lỗi trong sheet được bắt đúng chỗ.** Ở chế độ chỉ đọc, openpyxl phân tích sheet dần trong lúc lấy từng dòng, nên lỗi trong sheet chỉ xuất hiện sau khi nạp xong. Hàm `_parsed` chỉ bọc bước lấy dòng tiếp theo của openpyxl.
3. **Đọc lại từng phần có giới hạn.** Sau bước giới hạn có sẵn (tối đa 1.500 phần, tổng kích thước khai báo 100 MiB), hàm `_pieces` đọc lại từng phần của gói, mỗi lần tối đa 1 MiB:
   - Phần nén bằng phương pháp khác lưu thẳng và deflate bị từ chối trước khi giải nén. Excel chỉ ghi hai phương pháp này, còn zipfile giải nén một phần bzip2 hoặc LZMA trong một lần, bất kể kích thước khai báo.
   - Mỗi lần đọc không xin quá một byte sau kích thước khai báo, nên zlib chỉ giải nén quá vài KiB trước khi phần chứa nhiều hơn khai báo bị từ chối. Mỗi phần phải chứa đúng kích thước và checksum CRC-32 đã khai báo. Nhờ đó openpyxl không gặp phần nào chứa nhiều hơn kích thước khai báo, và giới hạn 100 MiB có hiệu lực thật. Trước đây zipfile có thể giải nén tới 1 GiB một lần khi openpyxl đọc một phần, rồi mới cắt theo kích thước khai báo.
   - Phần không đọc lại được (dữ liệu nén hỏng, bị mã hóa, tiêu đề cục bộ không khớp mục lục của gói) làm file không hợp lệ.
4. **Khai báo DTD.** Trong lúc đọc lại, hàm `_unsafe_to_parse` tìm phần đầu của bốn loại khai báo DTD ở bảng mã UTF-8 (và các bảng mã tương thích ASCII) và UTF-16 cả hai thứ tự byte, kể cả khai báo nằm vắt qua hai lần đọc. Có khai báo thì file bị từ chối trước khi openpyxl phân tích. Hàm tìm theo byte, không phân tích XML, nên dấu khai báo nằm trong chú thích, CDATA hay ảnh cũng làm file bị từ chối ([mục 6](#6-giới-hạn-còn-lại)).
5. **Bảng mã khai báo.** Nếu một phần mở đầu bằng khai báo XML (`<?xml … encoding="…"?>`, ở UTF-8 hoặc UTF-16, có hoặc không có dấu thứ tự byte), hàm `_names_foreign_encoding` đọc tên bảng mã trong đó. Tên phải là một trong sáu bảng mã mà trình phân tích XML tự đọc: UTF-8, UTF-16, UTF-16LE, UTF-16BE, ISO-8859-1, US-ASCII, không phân biệt hoa thường. Tên khác, hoặc khai báo không kết thúc trong 1 MiB đầu, làm file bị từ chối trước khi phân tích. Với tên khác, trình phân tích hỏi kho bảng mã của Python, và kho này giữ mãi mọi tên không tìm thấy ([mục 4](#4-vì-sao-chặn-khai-báo-dtd-và-bảng-mã-lạ)).
6. **Kích thước sheet.** Sheet không khai báo kích thước, hoặc khai báo ô A1 làm chỗ giữ như các trình ghi theo luồng, được đọc theo nội dung thật. Giới hạn 30.000 dòng × 100 cột áp vào phần đọc được. Sheet khai báo kích thước thật vẫn được đọc như khai báo, như trước, và bị từ chối nếu khai báo vượt giới hạn.
7. **Sheet biểu đồ** mang tên một sheet cần đọc làm file không hợp lệ.
8. **Số quá lớn.** Một số không biểu diễn được bằng số thực được ghi là chưa biết, như ô công thức chưa có giá trị lưu sẵn. Tổng ngày nghỉ CTV bị tràn cũng là chưa biết. Khi đó cờ `missing_cached_values` bật để giao diện báo thiếu giá trị.
9. **Cảnh báo của openpyxl và Pillow.** openpyxl cảnh báo bằng chữ lấy từ file, ví dụ tên một thuộc tính tùy chỉnh không có giá trị. Pillow, thư viện openpyxl dùng để mở ảnh trong sheet biểu đồ, cảnh báo ảnh quá lớn kèm số điểm ảnh của nó. Với bộ lọc mặc định của Python, mỗi câu cảnh báo khác nhau được in ra luồng lỗi chuẩn và giữ trong bộ nhớ tới khi tiến trình dừng. Hàm `_quiet_libraries` thêm bộ lọc bỏ qua cảnh báo của hai thư viện này ở lần đọc đầu, và chỉ thêm lại khi mã khác đã gỡ bộ lọc. Bộ lọc áp cho cả tiến trình vì `warnings.catch_warnings` không an toàn khi nhiều luồng cùng chạy.
10. **Bộ nhớ đệm biểu thức chính quy.** Khi một sheet biểu đồ trùng tên (không phân biệt hoa thường) với một sheet đứng trước nó, openpyxl tìm tên mới cho sheet biểu đồ bằng một biểu thức chính quy chứa nguyên tên đó. Module `re` của Python giữ 512 biểu thức đã dịch gần nhất cho tới khi tiến trình dừng. Sau mỗi lần đọc, kể cả khi nạp workbook thất bại, hàm gọi `re.purge()` để xóa bộ nhớ đệm này.
11. **Lỗi trong mã của ứng dụng vẫn là lỗi máy chủ.** Chỉ các bước của thư viện (zipfile, openpyxl) được bọc. Lỗi trong mã kiểm tra gói, kiểm tra khai báo XML hoặc xử lý dòng của ứng dụng không bị đổi thành "File Excel không hợp lệ.".

## 4. Vì sao chặn khai báo DTD và bảng mã lạ

- Chuẩn Open Packaging Conventions (ECMA-376 Phần 2, mục 8.1.4) cấm khai báo DTD trong phần XML mà chuẩn định nghĩa và yêu cầu trình đọc coi khai báo DTD là lỗi (yêu cầu M1.18); chuẩn nêu lý do là tấn công từ chối dịch vụ qua mở rộng thực thể. Cùng mục đó chỉ cho phép phần XML dùng UTF-8 hoặc UTF-16, và cấm khai báo bảng mã nào khác (yêu cầu M1.17).
- 85 file do Excel và WPS lưu, dùng để đối chiếu, gồm 1.821 phần. Không phần nào có khai báo DTD, mọi phần đều được lưu thẳng hoặc nén deflate, và cả 1.569 phần mở đầu bằng khai báo XML đều khai báo UTF-8 (`<?xml version="1.0" encoding="UTF-8" standalone="yes"?>`). Hàm hiện tại không từ chối file nào trong số đó.
- Môi trường ảo của dự án dùng Python 3.11.9, đi kèm expat 2.6.0 (`pyexpat.EXPAT_VERSION`). Ba lỗi sau đã được đo trên môi trường này:
  1. **Chuỗi thực thể lồng nhau (CVE-2024-8176, CVSS 7,5).** Expat trước 2.7.0 mở rộng thực thể lồng nhau bằng đệ quy trên ngăn xếp C. Chuỗi đủ dài làm tràn ngăn xếp: tiến trình dừng ngay (mã 0xC00000FD) mà không có ngoại lệ nào để bắt, nên ứng dụng không thể trả lời, và mọi yêu cầu khác đang chạy trong tiến trình cũng mất.
  2. **Giá trị mặc định của thuộc tính.** `<!ATTLIST>` có thể khai báo giá trị mặc định cho một thuộc tính. Trình phân tích gắn giá trị đó vào mọi phần tử cùng loại, và mỗi phần tử giữ một bản sao riêng: 4 byte `<q/>` thành 1 MiB bộ nhớ. File 8 KB với 600 phần tử dùng 640 MiB; với 5.000 phần tử cần khoảng 5 GiB. Lỗi này không cần thực thể nào, nên chỉ chặn `<!ENTITY` là không đủ.
  3. **Khai báo thuộc tính tốn thời gian bậc hai (CVE-2026-45186).** Expat trước 2.8.1 kiểm tra trùng tên khi ghi nhận khai báo thuộc tính theo thời gian bậc hai. Expat phân tích trong khi giữ khóa GIL của Python, nên mọi luồng khác của tiến trình phải chờ: 160.000 khai báo trong file 393 KB mất 5,1 giây; 320.000 khai báo trong file 789 KB mất từ 20 giây trở lên (đã đo 20,6 và 117 giây, tùy tải của máy).
- Với bảng mã không nằm trong sáu bảng mã nó tự đọc, expat gọi hàm của `pyexpat`, hàm này hỏi kho bảng mã của Python bằng tên lấy từ file. Kho bảng mã (`encodings.search_function`) ghi nhớ mọi tên không tìm thấy cho tới khi tiến trình dừng, nên mỗi file khai báo một tên mới để lại tên đó trong bộ nhớ, dài tới cả phần chứa nó. Hàm ngày 04/12 còn để lọt `LookupError` thành lỗi 500.
- Cách sửa tận gốc cho các lỗi của expat là chạy trên Python có expat mới. Expat 2.7.0 sửa CVE-2024-8176 và CPython đã cập nhật expat 2.7.0 cho các nhánh đang được hỗ trợ ([gh-131261](https://github.com/python/cpython/issues/131261)); expat 2.8.1 sửa CVE-2026-45186. Theo [tệp Changes của libexpat](https://github.com/libexpat/libexpat/blob/master/expat/Changes), các lỗi bảo mật khác được sửa sau 2.6.0 hoặc cần khai báo DTD, nên bị chặn ở đây, hoặc không chạm tới được từ ElementTree của Python: chỉ ảnh hưởng bản 32 bit, cần thực thể ngoài hoặc trình phân tích con, hoặc cần gọi những hàm của expat mà Python không gọi. Một lỗi chạm tới được (ký tự thay thế đơn lẻ trong UTF-8) chỉ làm sai chữ đọc ra, không gây lỗi 500 hay dừng tiến trình.

## 5. Kiểm chứng

Môi trường: Windows 11, Python 3.11.9, expat 2.6.0, openpyxl 3.1.5, Pillow 10.4.0, Flask 3.1.3, dữ liệu giả lập, ngày 05/12/2026.

| Phép kiểm tra | Kết quả |
| --- | --- |
| `python -B -m pytest -q -p no:cacheprovider` | 767 đạt, 2 bỏ qua (kiểm thử Postgres cần cơ sở dữ liệu thử riêng; kiểm thử cửa sổ desktop cần `pywebview`) |
| `tests/test_workbook_view.py`, `tests/test_cloud_dashboard.py` | 184 đạt |
| 47 loại file hỏng, đọc bằng cả hai hàm, mỗi file trong một tiến trình riêng | Hàm ngày 04/12: 18 lỗi 500, 24 đọc như file bình thường, 5 trả 400. Hàm hiện tại: cả 47 trả 400 |
| Bảng trước/sau ở [mục 2](#2-trước-và-sau) | Mỗi file đọc trong một tiến trình riêng |
| 85 file do Excel và WPS lưu | Không file nào bị từ chối |
| Rà soát đối kháng | Ba vòng; mỗi phát hiện được kiểm chứng lại độc lập trước khi sửa |

Các kiểm thử mới:

- 47 loại file hỏng, xếp theo chặng mà hàm gặp lỗi (mở gói, đọc lại từng phần, nạp workbook, đọc dòng tiêu đề, đọc dòng dữ liệu). Mọi loại phải trả "File Excel không hợp lệ.".
- Tám loại, mỗi chặng ít nhất một loại, được gửi qua cả bốn đường dẫn ở [mục 1](#1-tóm-tắt). Mỗi đường dẫn phải trả 400 và không ghi dòng lỗi hay sự kiện lỗi nội bộ. Bản Local còn phải trả đúng thông báo và không đổi file đã lưu.
- Bom zip: một phần chứa 32 MiB số 0 sau nội dung khai báo bị từ chối với đỉnh bộ nhớ dưới 8 MiB; gói vượt 100 MiB bị từ chối trước khi đọc lại, cũng với đỉnh dưới 8 MiB.
- Khai báo DTD nằm vắt qua hai lần đọc 1 MiB, ở UTF-8 và UTF-16, hoặc nằm trong một phần dài hơn hai lần đọc, vẫn bị tìm thấy, dù phần đó được lưu dưới tên nào (ảnh, thiết lập máy in…). openpyxl không được gọi khi gói có khai báo DTD. Ảnh SVG chỉ có dòng `<!DOCTYPE svg …>` vẫn được đọc.
- Tám dạng khai báo bảng mã lạ (UTF-8 và UTF-16 hai thứ tự byte, có hoặc không có dấu thứ tự byte, khai báo dài hơn một lần đọc, khai báo trong sheet) bị từ chối và tên không ở lại kho bảng mã. Bảy trường hợp khai báo bảng mã trình phân tích tự đọc, kể cả ảnh SVG khai báo ISO-8859-1, vẫn được đọc.
- Cảnh báo của openpyxl và Pillow không để lại chữ của file trong bộ nhớ; cảnh báo của mã khác vẫn hiện; bộ lọc chỉ được thêm một lần. Kiểm thử Pillow được bỏ qua khi máy không cài Pillow.
- Biểu thức chính quy dịch từ tên sheet biểu đồ lặp lại không ở lại bộ nhớ đệm, kể cả khi nạp workbook thất bại.
- Giới hạn dòng và cột, với sheet có và không khai báo kích thước, kể cả gói đúng bằng 1.500 phần và 100 MiB.
- Chiều cao dòng, dòng ẩn và ô trống có định dạng nằm ngoài kích thước khai báo không bị tính là nội dung.
- Ô được lưu không theo thứ tự cột vẫn được đọc theo địa chỉ ô.
- Số và tổng ngày nghỉ quá lớn là chưa biết, kể cả khi tổng tràn rồi bị trừ lại.
- Lỗi giả lập trong mã xử lý dòng, kiểm tra checksum, tìm khai báo DTD và kiểm tra khai báo XML vẫn là lỗi máy chủ.

## 6. Giới hạn còn lại

- **Một dấu khai báo DTD ở bất kỳ phần nào làm cả file bị từ chối**, kể cả khi dấu đó nằm trong chú thích, trong CDATA hay trong ảnh (ví dụ ảnh SVG do Illustrator xuất có khai báo thực thể). Ảnh SVG có dòng `<!DOCTYPE svg …>` không kèm khai báo vẫn được đọc. Chữ người dùng gõ vào ô hay chú thích của ô không bị ảnh hưởng, vì Excel và openpyxl ghi `<` thành `&lt;`.
- **Một phần khai báo bảng mã ngoài sáu bảng mã ở [mục 3](#3-thay-đổi-trong-mã) làm cả file bị từ chối**, kể cả ảnh SVG khai báo `windows-1252`. Các phần do Excel và WPS ghi đều khai báo UTF-8.
- **Một phần không đọc lại được, nén khác lưu thẳng và deflate, hoặc chứa khác kích thước hay checksum đã khai báo làm cả file bị từ chối**, kể cả phần mà openpyxl không cần đọc.
- **Bộ lọc cảnh báo áp cho cả tiến trình.** Sau lần đọc tổng quan đầu tiên, mọi cảnh báo của openpyxl và Pillow trong tiến trình, kể cả ở đường nhập dữ liệu, đều bị bỏ qua. Nếu mã khác đặt một bộ lọc hiện cảnh báo đứng trước bộ lọc này, cảnh báo lại được giữ cho tới lần đọc sau khi bộ lọc bị gỡ.
- **Bộ nhớ đệm `re` bị xóa sau mỗi lần đọc**, nên các biểu thức chính quy khác trong tiến trình phải dịch lại ở lần dùng sau. Chi phí này nhỏ so với một lần đọc file.
- **Hai bộ nhớ đệm tên cột của openpyxl không giới hạn số mục** (`get_column_letter`, `column_index_from_string` trong `openpyxl/utils/cell.py`). Số tên cột có thể có là hữu hạn, nên chúng đầy ở khoảng 17 MiB cho cả tiến trình (đo được), không tăng thêm theo số file.
- **Chưa giới hạn thời gian khi đọc file được tạo có chủ đích.** Giới hạn 1.500 phần và 100 MiB vẫn áp dụng, nhưng không chặn được:
  - nhiều mục sheet cùng trỏ tới một phần lớn (openpyxl mở phần đó cho từng mục);
  - sheet lớn không khai báo kích thước (openpyxl đọc hết sheet để tìm kích thước khi nạp);
  - một số biểu thức chính quy của openpyxl chạy theo thời gian bậc hai trên chữ lấy từ file và giữ khóa GIL trong lúc chạy. Ví dụ một vùng in lặp tiêu đề (`_xlnm.Print_Titles`) dài 160.000 ký tự trong file 7 KB giữ cả tiến trình 172 giây; một định dạng số gồm 50.000 dấu `[` dùng cho 30 kiểu ô mất khoảng 30 giây. Hàm ngày 04/12 cũng vậy. Cách chặn chung là đọc trong một tiến trình con có giới hạn thời gian.
- **Sheet không khai báo kích thước và lưu ô không theo thứ tự cột** mất các ô nằm sau ô được ghi cuối cùng trong dòng, vì openpyxl lấy độ rộng dòng theo ô cuối. Sheet có kích thước khai báo được đọc đúng.
- **Sheet khai báo kích thước thật nhỏ hơn nội dung** vẫn được đọc theo khai báo, như trước.
- **Sheet không khai báo kích thước, hoặc chỉ khai báo ô A1, mà có dòng chỉ chứa định dạng sau dòng 30.000** bị tính là vượt giới hạn. Excel và WPS ghi các dòng đó vào kích thước khai báo, nên file của hai chương trình này bị từ chối như trước.
- **Workbook lưu theo định dạng "Strict Open XML Spreadsheet"** được báo là thiếu sheet, vì openpyxl không đọc định dạng này. Hàm ngày 04/12 cũng vậy.
- **Đường nhập dữ liệu `POST /api/data/import` của bản Local chưa được sửa** (`src/services/import_service.py`). File không phải zip vẫn gây lỗi 500. Một file `.xlsx` có sheet `MessageLog` chứa chuỗi 10.000 thực thể lồng nhau vẫn làm dừng tiến trình khi nhập (đã thử: mã 0xC00000FD). Đường này chỉ có ở bản Local và cần mã CSRF của trang.

## 7. Tham khảo

- ECMA-376 Phần 2, Open Packaging Conventions, mục 8.1.4 "XML Usage", yêu cầu M1.17 và M1.18 — [bản chép của c-rex.net (ấn bản 1)](https://c-rex.net/samples/ooxml/e1/Part2/OOXML_P2_Open_Packaging_Conventions_XML_topic_ID0EPSAG.html)
- Library of Congress — [Open Packaging Conventions (ISO/IEC 29500-2)](https://www.loc.gov/preservation/digital/formats/fdd/fdd000363.shtml)
- NIST NVD — [CVE-2024-8176](https://nvd.nist.gov/vuln/detail/cve-2024-8176)
- OSV — [CVE-2024-8176](https://osv.dev/vulnerability/CVE-2024-8176)
- Ubuntu — [CVE-2024-8176](https://ubuntu.com/security/CVE-2024-8176)
- Red Hat — [CVE-2024-8176](https://access.redhat.com/security/cve/CVE-2024-8176)
- Debian — [CVE-2024-8176](https://security-tracker.debian.org/tracker/CVE-2024-8176)
- oss-security — [Thông báo expat 2.7.0, 14/03/2025](https://openwall.com/lists/oss-security/2025/03/14/7)
- CPython — [gh-131261: cập nhật expat 2.7.0](https://github.com/python/cpython/issues/131261)
- NIST NVD — [CVE-2026-45186](https://nvd.nist.gov/vuln/detail/CVE-2026-45186)
- Red Hat — [CVE-2026-45186](https://access.redhat.com/security/cve/CVE-2026-45186)
- Debian — [CVE-2026-45186](https://security-tracker.debian.org/tracker/CVE-2026-45186)
- Ubuntu — [CVE-2026-45186](https://ubuntu.com/security/CVE-2026-45186)
- oss-security — [Thông báo expat 2.8.1, 11/05/2026](https://openwall.com/lists/oss-security/2026/05/11/16)
- Sebastian Pipping — [Expat 2.8.1 released](https://blog.hartwork.org/posts/expat-2-8-1-released/), [Expat 2.8.2 released](https://blog.hartwork.org/posts/expat-2-8-2-released/)
- libexpat — [tệp Changes](https://github.com/libexpat/libexpat/blob/master/expat/Changes)

## 8. Tệp đã thay đổi

| Tệp | Thay đổi |
| --- | --- |
| `src/app/workbook_view.py` | Các thay đổi ở [mục 3](#3-thay-đổi-trong-mã) |
| `tests/test_workbook_view.py` | Kiểm thử cho các loại file ở [mục 2](#2-trước-và-sau), giới hạn đọc và hai đường dẫn của bản Local |
| `tests/test_cloud_dashboard.py` | Kiểm thử hai đường dẫn của bản Cloud với file hỏng |
| `docs/DOC_TONG_QUAN_EXCEL_2026-12-05.md` (mới) | Tài liệu này |
| `CHANGELOG.md`, `docs/README.md`, `docs/TESTING.md`, `docs/THIET_KE_GIAO_DIEN.md` | Ghi nhận thay đổi và liên kết tới tài liệu này |
