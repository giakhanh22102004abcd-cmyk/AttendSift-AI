# Báo cáo kết quả thực hiện và hoàn thiện V2

**HỆ THỐNG CHẤM CÔNG CHATWORK · ATTENDSIFT AI**

| Thông tin | Nội dung |
| --- | --- |
| Người thực hiện | Đặng Gia Khánh · Bộ phận AI |
| Ngày lập bản chỉnh lý | 22/10/2026 |
| Phạm vi kết quả đối chiếu | Mã nguồn và bằng chứng kỹ thuật đến 21/10/2026 |
| Tài liệu gốc | Báo cáo kết quả và nâng cấp V2, 03 trang, ngày 21/10/2026 |
| Trạng thái sản phẩm | Bản đầu đã có nhóm chức năng chính; đang sửa đổi và hoàn thiện V2 |

## Tóm tắt dành cho quản lý

AttendSift AI đã hình thành sản phẩm hỗ trợ tổng hợp chấm công từ Chatwork, gồm Windows Local và website Cloud. Hệ thống lưu tin nguồn, trích xuất sự kiện bằng AI, đối chiếu người–ngày–thời lượng, cho phép rà soát và xuất Excel 5 sheet. Đây là **báo cáo công việc đã thực hiện và phần cần hoàn thiện**, không phải đề xuất khởi công một hệ thống mới.

**Kết quả kỹ thuật:** bản sửa nghiệp vụ ngày 21/10/2026 có báo cáo 542 kiểm thử đạt, 1 kiểm thử cần PostgreSQL được bỏ qua. EXE tương ứng đã kiểm tra runtime, WebView2 và giao diện ở các kích thước đã ghi nhận. Các số liệu này có phạm vi cụ thể, không chứng minh độ chính xác AI trên toàn bộ dữ liệu nhân sự.

**Mức sẵn sàng:** có cơ sở tổ chức dùng thử có kiểm soát; chưa có đủ bằng chứng để khẳng định đã được Nhân sự nghiệm thu, tiết kiệm bao nhiêu thời gian hoặc được phép dùng chốt công chính thức.

**Nguồn lực và chi tiêu:** giữ số liệu từ ảnh chi phí người thực hiện đã cung cấp: quyền công cụ từ tài nguyên công ty, Gemini miễn phí 0 VNĐ, dự phòng API 500.000 VNĐ, hạ tầng online tối đa 1.800.000 VNĐ. Tổng trần tham khảo 3.000.000 VNĐ; 700.000 VNĐ chưa phân bổ. Ảnh là bảng đề xuất, chưa đủ xác định tổng tiền đã thanh toán.

**Đề nghị:** ghi nhận sản phẩm đã phát triển; thống nhất đầu mối Nhân sự, tập dữ liệu được phép dùng, môi trường chính và tiêu chí nghiệm thu. Chỉ giải ngân theo hạng mục thực sự cần, tận dụng quyền truy cập và hạ tầng hiện có.

<!-- page -->

# 01 · Kết quả đã có và bằng chứng

## Những đầu ra có thể chỉ ra cụ thể

| Nhóm công việc | Kết quả được đối chiếu | Căn cứ |
| --- | --- | --- |
| Thu thập nguồn | Đồng bộ theo phòng; lưu Message ID, nội dung, hash và phiên bản khi tin sửa | Dịch vụ đồng bộ; schema Local / Cloud |
| Nhân sự | Registry có ID, họ tên, tên thường dùng, trạng thái và revision; chặn tạo phiên khi chưa thiết lập | Employee registry; bản sửa phân loại |
| Phân tích | Snapshot kỳ công; AI theo lô; checkpoint; đối chiếu người, ngày, thời lượng và trùng lặp | Export service; reconciliation; validation |
| Rà soát / xuất | Giữ riêng dòng nghi vấn, hỗ trợ sửa / xác nhận / loại; xuất Excel 5 sheet | Luồng review; Excel export |
| Trải nghiệm | Giao diện sáng, điều hướng ba bước, bảng tổng theo workbook, 3D minh họa | Kiểm tra trình duyệt Local và Cloud |
| Phân phối / bảo vệ | EXE sạch; Cloud xác thực và quản lý khóa ở backend; hai kho dữ liệu độc lập | Báo cáo đóng gói; tài liệu vận hành |

## Các thay đổi V2 có căn cứ ngày 21/10

Đã có sửa nhận ngày làm từ tiêu đề `Team ...: 20/10`, giới hạn nhãn CTV theo từng người, kiểm tra OT trùng và chặn danh sách chính thức chưa được thiết lập. Có thao tác xuất danh sách để chuyển máy; các sửa đổi giao diện và tài liệu được ghi riêng. Không suy ra rằng mọi môi trường đang chạy đều đã nhận các thay đổi này.

| Bằng chứng kỹ thuật | Phạm vi đúng của kết luận |
| --- | --- |
| 542 đạt, 1 bỏ qua | Bộ kiểm thử nguồn ghi ngày 21/10; không phải tỷ lệ chính xác chấm công |
| EXE runtime / WebView2 đạt | Áp dụng đúng EXE có SHA256 trong báo cáo đóng gói |
| Responsive Local / Cloud | Các kích thước và kịch bản đã ghi; không phải mọi thiết bị |
| Commit giao diện và font | Bản nguồn đã lưu; chưa là chứng cứ website production đã triển khai |

Ngày bắt đầu công tác 14/09/2026 là thông tin người thực hiện cung cấp trong báo cáo gốc. Các mốc 06/10 và 21/10 là mốc tài liệu / bằng chứng; không tự chuyển thành ngày phát hành hay nghiệm thu. Chi tiết hệ thống nằm trong đề án kỹ thuật 13 trang đi kèm hồ sơ. [N1–N4]

<!-- page -->

# 02 · Đánh giá thực tế và tồn tại

## Nhận định tổng thể

Sản phẩm có đầu ra và bằng chứng kiểm tra đủ để tiếp tục đánh giá trong môi trường được kiểm soát. Điểm mạnh là truy vết nguồn, tách kết quả nghi vấn và giữ người phụ trách trong vòng phê duyệt. Phần chưa được chứng minh nằm ở **chất lượng trên tập dữ liệu thật, độ đầy đủ lịch sử, phục hồi và hiệu quả chi phí**; không thể lấp bằng số lượng test hoặc hình thức giao diện.

| Vấn đề cần kiểm chứng | Tác động thực tế | Cách kiểm tra / điều kiện dùng |
| --- | --- | --- |
| Tên trùng / tên thường gọi | Có thể gán nhầm công giữa hai nhân viên | Nhân sự xác nhận đúng ID; cùng ngày chưa đủ xác định người |
| Tin báo nhiều ngày, nhiều người | Có thể dùng ngày gửi hoặc lan nhãn CTV sai người | Đối chiếu từng người, từng tiêu đề ngày và từng dòng |
| Khoảng trống lịch sử | Bảng đủ hình thức nhưng thiếu tin | Kiểm tra nguồn; endpoint Chatwork chỉ trả tối đa 100 tin mỗi lần |
| AI trả sai / lỗi quota | Tăng thời gian sửa, có thể thiếu sự kiện | Đo sai lệch; giữ checkpoint / lỗi; không coi kết quả thô là công đã duyệt |
| Local và Cloud độc lập | Danh sách và kết quả có thể khác nhau | Chọn môi trường chính; ghi quy trình chuyển danh sách và tạo phiên mới |
| Dữ liệu nhân sự gửi API | Dữ liệu có thể rời máy / máy chủ | Duyệt nhà cung cấp và điều kiện dữ liệu trước dùng thật |

## Các giới hạn cần nói rõ với người sử dụng

Đồng bộ bù không bảo đảm lấy lại mọi tin vượt cửa sổ API. Thay danh sách hoặc sửa logic không tự sửa báo cáo cũ. Hoạt ảnh 3D là minh họa; không thể hiện suy nghĩ hoặc chứng nhận độ đúng của mô hình. Mã giao diện trình duyệt vẫn có thể xem; backend và kiểm soát truy cập mới là ranh giới bảo vệ xử lý / khóa.

Cloud có chính sách dọn dữ liệu 3 tháng lịch; không mặc định đã có sao lưu trước khi xóa. Cần nghiệm thu khôi phục và lưu báo cáo cần giữ. Dòng chưa xác minh, bản tạm và kết quả chưa được Nhân sự duyệt chưa nên dùng để chốt công. [N3, N5, S3]

**Kết luận đánh giá:** chức năng đã phát triển cần được ghi nhận; quyết định dùng chính thức cần thêm bằng chứng vận hành và xác nhận của đơn vị sử dụng.

<!-- page -->

# 03 · Chi tiêu và nguồn lực hiện tại

**CĂN CỨ: ẢNH CHI PHÍ ĐÃ ĐƯỢC NGƯỜI THỰC HIỆN CUNG CẤP**

Phần này giữ đúng số tiền và điều kiện trong ảnh, đồng thời làm rõ đâu là nguồn lực sẵn có, đâu là khoản dự phòng. Không quy đổi bảng đề xuất thành hóa đơn đã thanh toán.

| Khoản mục trong ảnh | Số tiền / nguồn lực | Cách ghi nhận trong báo cáo |
| --- | --- | --- |
| Quyền ChatGPT Pro · 03 tháng | Bố trí từ tài nguyên công ty hiện có | Ảnh chưa ghi số tiền. Không tự cộng giá mua mới hoặc coi là khoản cá nhân đã ứng |
| Gemini API · hiện dùng free | 0 VNĐ theo ảnh | Mô tả phương án miễn phí trong phát triển / kiểm thử; không đại diện tổng chi phí dự án |
| Gemini API · dự phòng trả phí | Tối đa 500.000 VNĐ | Khoản dự phòng cho pilot 03 tháng, chỉ kích hoạt khi có nhu cầu và được duyệt |
| VPS · tối đa | 1.800.000 VNĐ / 12 tháng | Dự toán online; ảnh dự kiến kích hoạt tháng 2–3 nếu triển khai online |
| Tổng trần pilot | 3.000.000 VNĐ | Hạn mức tham khảo, không phải số tiền phải chi ngay |

## Tổng hợp đúng bản chất

Hai hạng mục đã có mức tiền dự kiến là **500.000 + 1.800.000 = 2.300.000 VNĐ**. Phần còn lại **700.000 VNĐ chưa phân bổ**, được giữ trong trần tham khảo; không gán thêm một dịch vụ chưa được nêu.

Ảnh chưa thể hiện chứng từ, ngày trả, người trả hoặc số tiền thực trả của từng khoản. Vì vậy, **tổng thực chi và khoản cá nhân cần hoàn ứng chưa xác định từ tài liệu hiện có**; không ghi là 0 đồng, 2,3 triệu hoặc 3 triệu. Được cấp quyền dùng công cụ cũng chưa chứng minh chi phí mua công cụ mới phát sinh riêng cho dự án.

## Theo dõi khi phát sinh thanh toán

Mỗi khoản bổ sung cần có: nội dung, kỳ sử dụng, ngày trả, người / đơn vị trả, số tiền gốc, số VNĐ thực trả, phần phân bổ cho dự án và chứng từ. Khoản cá nhân đã ứng được ghi riêng với công ty thanh toán trực tiếp; hoàn ứng không tính thêm một lần vào tổng chi phí. Tài nguyên dùng chung cần có căn cứ phân bổ, không tính trọn cho dự án này.

<!-- page -->

# 04 · Dự toán và nguyên tắc giải ngân

**2.300.000 VNĐ CÓ HẠNG MỤC · 700.000 VNĐ CHƯA PHÂN BỔ**

## Chọn phương án theo nhu cầu thực tế

| Phương án | Phần dự toán đã có căn cứ | Điều kiện và khoản còn phải làm rõ |
| --- | --- | --- |
| A · Tiếp tục Local | Dự phòng API tối đa 500.000 VNĐ; chưa kích hoạt VPS | Dùng máy và quyền công cụ hiện có; ghi nhận công sức, sao lưu và khoản khác nếu phát sinh |
| B · Online trên hạ tầng công ty | API tối đa 500.000 VNĐ; hạ tầng dùng lại nếu phù hợp | Kiểm tra quyền dùng, bảo mật, tài nguyên và chi phí nội bộ; không mặc định hosting bằng 0 |
| C · Cần mua VPS mới | API 500.000 + VPS 1.800.000 = 2.300.000 VNĐ | Cần báo giá, phạm vi, thuế / phí; VPS là gói 12 tháng, không phải giá 03 tháng |

Các số trên là phần dự toán trong ảnh, không phải tổng chi phí sở hữu đã được tính đủ. Nếu có thêm chi phí công cụ, domain, database, sao lưu hoặc vận hành, phải ghi bổ sung và xét lại trần; không âm thầm lấy 700.000 VNĐ bù mọi khoản phát sinh.

## Điểm duyệt chi

1. **API:** xác định model / dịch vụ được phép dùng, mục đích, hạn mức và người theo dõi. Cảnh báo khi gần hạn mức; trước khi vượt mức phải có quyết định bổ sung. Đây là quy trình đề nghị, chưa khẳng định ứng dụng có cơ chế chặn tiền tự động.
2. **Hạ tầng:** chỉ mua sau khi chọn online và xác nhận hạ tầng hiện có không đáp ứng. Đối chiếu hosting, database, sao lưu và kỳ thanh toán; không tự mua song song VPS và gói hosting khác.
3. **700.000 VNĐ còn lại:** chưa giải ngân khi chưa có hạng mục, lý do và phê duyệt. Không cộng lần nữa ngoài trần 3.000.000 VNĐ.

## Điều kiện dịch vụ cần cân nhắc

Theo điều khoản Gemini, Unpaid Services không phù hợp để gửi thông tin cá nhân, nhạy cảm hoặc bí mật; phương án free chỉ nên dùng dữ liệu giả lập / đã loại thông tin riêng theo điều kiện được chấp thuận. Dữ liệu nhân sự thật cần nhà cung cấp và chế độ xử lý được công ty duyệt, không chờ hết quota mới xét bảo vệ dữ liệu. Vercel Hobby dành cho sử dụng cá nhân phi thương mại; cần kiểm tra gói phù hợp nếu vận hành cho công ty. [S4–S6]

<!-- page -->

# 05 · Ưu tiên hoàn thiện V2

## Phân biệt phần đã sửa với phần cần nghiệm thu

Các sửa ngày làm, phạm vi CTV theo người, OT trùng và chặn registry trống đã có bằng chứng kỹ thuật. Bước tiếp theo là chứng minh các thay đổi hoạt động đúng trên tập kiểm tra được Nhân sự chấp thuận và trong môi trường được chọn; không báo cáo lại toàn bộ như chức năng mới chưa từng làm.

| Mức | Đầu việc tiếp theo | Chủ trì / phối hợp đề nghị | Điều kiện hoàn thành |
| --- | --- | --- | --- |
| P0 | Chốt danh sách chính thức, hai người trùng tên, phạm vi dữ liệu gửi AI | Nhân sự + kỹ thuật | Danh sách và quy tắc nhận diện được xác nhận |
| P0 | Tập đối chiếu người–ngày–loại–thời lượng | Nhân sự lập chuẩn, kỹ thuật chạy đối chiếu | Có đáp án chuẩn, sai lệch và kết quả sửa |
| P0 | Kiểm tra nguồn thiếu, nhãn CTV, cộng trùng | Kỹ thuật + người duyệt | Không đưa dòng thiếu căn cứ trong tập nghiệm thu vào tổng công |
| P1 | Mất mạng, quota, tiếp tục phiên, bỏ lỡ lịch | Kỹ thuật | Có log và kết quả từng tình huống; nhận biết phần không phục hồi được |
| P1 | Chuyển máy, sao lưu / khôi phục, giữ báo cáo | Kỹ thuật + người vận hành | Khôi phục thử thành công ở môi trường riêng |
| P1 | Usage API, chi phí và thời gian review | Người theo dõi chi phí + Nhân sự | Có bảng ghi nhận theo phiên và theo kỳ |
| P2 | Tinh chỉnh trải nghiệm theo phản hồi | Kỹ thuật + người dùng | Giảm bước thừa; giữ truy vết và quyền phê duyệt |

## Ba mốc thực hiện đề nghị

**Mốc A · Chuẩn bị:** phân công đầu mối, chọn Local hoặc Cloud, chốt tập mẫu và ngân sách. **Mốc B · Chạy song song:** đối chiếu với cách chấm hiện tại, ghi sai lệch và thời gian sửa; chưa bỏ quy trình cũ. **Mốc C · Đánh giá:** kiểm tra phục hồi, chi phí, tồn đọng; lập biên bản tiếp tục / điều chỉnh / dừng.

Lịch cụ thể bắt đầu khi quản lý chấp thuận phạm vi và các bên bố trí được dữ liệu / thời gian. Chưa có căn cứ ấn định ngày nghiệm thu hoặc cam kết thời lượng cho người chưa được phân công. Mô hình pilot 03 tháng trong đề án là khung tham khảo, không phải bằng chứng 03 tháng đã diễn ra.

<!-- page -->

# 06 · Đo kết quả và đề nghị quản lý

## Bộ chỉ tiêu gắn với giá trị sử dụng

| Chỉ tiêu | Cách ghi nhận đề nghị | Trạng thái hiện có |
| --- | --- | --- |
| Đúng sự kiện / không bỏ sót | Đối chiếu tập chuẩn theo người, ngày, loại và thời lượng; báo cả số sai và số thiếu | Chưa có số đo tập dữ liệu thật được duyệt |
| Dòng phải sửa / còn nghi vấn | Số dòng sửa hoặc giữ review trên tổng dòng được kiểm tra, ghi rõ mẫu số | Chưa có baseline |
| Thời gian mỗi kỳ | Đo từ chuẩn bị đến bản được duyệt, gồm chạy AI, chờ, review và sửa | Chưa có phép đo trước–sau tương đương |
| Khả năng truy vết | Tỷ lệ dòng dùng tính công trong tập nghiệm thu có Source ID đối chiếu được | Có cơ chế; cần xác nhận trên tập nghiệm thu |
| Chi phí mỗi phiên / kỳ | API thực dùng + phần công cụ / hạ tầng được phân bổ; ghi người trả | Có dự toán; thực chi chưa xác định từ ảnh |
| Phục hồi / độ đầy đủ | Ghi riêng ca mất mạng, bỏ lịch, quota và khoảng trống lịch sử | Cần nghiệm thu vận hành |

So sánh cùng phạm vi kỳ công, số tin và tiêu chí duyệt. Không dùng số dòng mã, lượng gọi AI hoặc số test thay cho kết quả nghiệp vụ. Đánh giá thời gian cần tính cả công sửa lỗi / review để tránh chuyển việc từ khâu tổng hợp sang khâu kiểm tra. Cách đo này là đề nghị áp dụng, không phải số liệu AttendSift AI đã đạt. [S1, S2]

**Chưa công bố ROI hoặc tỷ lệ tiết kiệm.** Muốn tính ROI cần lợi ích được xác nhận và tổng chi phí cùng kỳ, gồm công sức triển khai / vận hành nếu được định giá. Khi đủ dữ liệu và chi phí lớn hơn 0: ROI = (lợi ích được xác nhận − tổng chi phí) / tổng chi phí. Thời gian được giải phóng chưa tự động trở thành khoản tiền tiết kiệm thực thu.

## Đề nghị cấp quản lý thống nhất

Ghi nhận các đầu ra đã có; chỉ định đầu mối Nhân sự và kỹ thuật; chọn môi trường chính; duyệt phạm vi dữ liệu và dịch vụ AI; thống nhất ngưỡng nghiệm thu sau khi có baseline. Chi theo nhu cầu được duyệt, tận dụng hạ tầng hiện có và theo dõi mức trần trong ảnh.

Tạm dừng dùng kết quả chính thức nếu có sai công chưa giải thích được, thiếu nguồn quan trọng, gửi dữ liệu chưa được phép hoặc vượt mức chi được duyệt. Việc dùng chốt công chỉ bắt đầu sau xác nhận của đơn vị chịu trách nhiệm, không chỉ theo đánh giá của người lập trình.

<!-- page -->

# 07 · Đối chiếu báo cáo thực tế và căn cứ

## Hai tài liệu được chọn để tham khảo

**S1 · DORA / Google Cloud — ROI of AI-assisted Software Development.** Tài liệu có khung xem xét chi phí và lợi ích của AI; phần giới thiệu chính thức được cập nhật 22/04/2026, hướng dẫn công khai ngày 09/06/2026. Báo cáo AttendSift áp dụng cách tách chi phí, lợi ích và giả định; không vay mượn ROI của tổ chức khác.

**S2 · Atlassian — State of Developer Experience 2026.** Phần công khai phân biệt lợi ích ở từng thao tác với trở ngại của toàn quy trình. Báo cáo AttendSift bổ sung thời gian review / sửa và đầu mối nghiệm thu; không suy ra độ chính xác chấm công từ khảo sát ngành.

Đây là **hai nguồn tham khảo phù hợp**, không có căn cứ gọi là bảng xếp hạng số 1–2 toàn cầu. Đối chiếu dựa trên phần công khai chính thức và hướng dẫn đi kèm; không tuyên bố đã đọc toàn bộ nội dung tải qua biểu mẫu. Các cách áp dụng là nhận định biên soạn, không phải chứng nhận của DORA / Atlassian cho dự án.

| Mã | Nguồn tra cứu và vai trò |
| --- | --- |
| S1 | [DORA ROI report](https://dora.dev/ai/roi/report/) · [Hướng dẫn Google Cloud](https://cloud.google.com/blog/products/ai-machine-learning/how-to-measure-the-business-value-of-generative-ai/) — giá trị và chi phí |
| S2 | [Atlassian DevEx 2026](https://www.atlassian.com/teams/software-development/state-of-developer-experience-2026) — kết quả toàn quy trình |
| S3 | [Chatwork Messages API](https://developer.chatwork.com/reference/get-rooms-room_id-messages) — giới hạn nguồn |
| S4 | [Gemini API Terms](https://ai.google.dev/gemini-api/terms) — điều kiện dữ liệu |
| S5 | [Gemini API Pricing](https://ai.google.dev/gemini-api/docs/pricing) — free / paid, usage |
| S6 | [Vercel Hobby](https://vercel.com/docs/plans/hobby) — phạm vi gói hosting |

**Căn cứ nội bộ:** N1: PDF gốc 03 trang do người thực hiện gửi. N2: ảnh chi phí trong trao đổi, trần 3.000.000 VNĐ. N3: đề án kỹ thuật 13 trang ngày 21/10/2026 và mã nguồn tương ứng. N4: báo cáo kiểm chứng EXE / giao diện ngày 21/10. N5: tài liệu kiến trúc, nghiệp vụ và retention trong repository.

Các nguồn online được kiểm tra ngày 22/10/2026; điều khoản và giá cần kiểm tra lại khi mua. Không có hóa đơn / báo cáo usage kèm hồ sơ để xác nhận tổng thực chi. Bản chỉnh lý không sửa file gốc, không thay đổi ứng dụng, không phát sinh mua dịch vụ hoặc triển khai production.
