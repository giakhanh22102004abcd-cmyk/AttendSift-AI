# Khi AI đọc sai một tin, cái sai có lọt vào bảng công không?

Ngày 27/12/2026. Bảng công sai một dòng là một người bị trả thiếu hoặc thừa tiền. AI nào cũng có lúc đọc sai, nên câu hỏi đáng đo không chỉ là AI đúng bao nhiêu phần trăm, mà là khi nó sai thì ứng dụng có giữ lại được không.

**Tóm tắt**

| Tin có cái sai lọt vào bảng công, hoặc mất giờ công mà không ai được nhắc | Dùng thẳng AI | Bản trước | Bản này |
| --- | ---: | ---: | ---: |
| Câu theo mẫu trong quy tắc · 4.854 tin | 83,5% | 0,1% (7 tin) | **0** |
| Câu nói tự do dùng khi phát triển · 7.200 tin | 100% | 46,8% | **0** |
| Câu nói tự do để riêng · 4.800 tin | 100% | 63,1% | **0** |
| Tin dễ hiểu lầm dùng khi phát triển · 1.800 tin | 100% | 25,4% | **0** |
| Tin dễ hiểu lầm để riêng · 800 tin | 100% | 12,5% | **0** |

AI trong phép đo này là **mô phỏng**, không gọi dịch vụ nào. Bảng nói về lưới an toàn của ứng dụng, không nói về độ chính xác của một mô hình cụ thể. Độ chính xác trên tin thật vẫn chưa được đo.

## Cách đo

[`tools/measure_ai_errors.py`](../tools/measure_ai_errors.py) làm bốn việc:

1. **Dựng tin nhắn kèm đáp án.** Người và nhóm đều giả lập, có hai cặp trùng tên gọi. Có 9 mẫu câu lấy từ [quy tắc nghiệp vụ](BUSINESS_RULES.md), 20 mẫu câu nói tự do như trong nhóm chat, và 26 mẫu tin dễ hiểu lầm: dự định, lời xin, câu hỏi, đã hủy, hoặc nhắc hai người mà chỉ một người làm.
2. **Dựng câu trả lời của AI từ đáp án, rồi làm sai đúng một chỗ:** thiếu một dòng, chép lặp, sai số phút, sai ngày, gán nhầm người, bịa thêm người, tỏ ra chắc với tin mơ hồ, hoặc hiểu lầm cả câu.
3. **Đưa qua nguyên đường ống của ứng dụng** (`ExportService.analyze`): đối chiếu tin gốc, danh sách nhân sự, kiểm tra dữ liệu.
4. **Chấm từng tin:** `sửa đúng` (bảng công đúng hết), `chờ duyệt` (có dòng hỏi lại, chưa dòng sai nào được cộng) hoặc `lọt`.

### Bộ câu để riêng đã được dùng thế nào

Mỗi bộ để riêng được viết và khóa bằng một commit trước khi chạy lần đầu, để không vô tình sửa mã cho vừa câu thử.

- **Câu nói tự do:** lần chạy đầu 0 tin lọt trên 1.920, và khi AI trả lời đúng thì 37,5% câu được nhận tự động. Các luật thêm sau đó nâng số này lên 75%, vẫn không có tin nào lọt.
- **Tin dễ hiểu lầm:** bộ thứ nhất lọt 50% ở lần chạy đầu (160 trên 320 tin). Bộ đó được chuyển sang phần phát triển, mã có thêm một luật chung, rồi bộ thứ hai được viết và khóa. Lần chạy đầu của bộ thứ hai: 0 trên 320.

## Bản trước hỏng ở đâu

- **Giờ công biến mất trong im lặng.** "Hôm qua Bình ở lại làm thêm 2 tiếng" không có chữ "OT" hay "tăng ca", nên dòng đúng của AI bị loại như một tin không liên quan. "Ghi giúp Nam và Yến mỗi bạn 1h30 OT" bị đọc thành người tên "Ghi giúp Nam", rồi hai dòng đúng bị loại vì "không có trong danh sách".
- **Số sai được cộng luôn.** "Oanh: OT 3h ngày 24/10" chưa có mẫu đọc, nên AI ghi 210 phút vẫn được nhận.
- **Bộ đọc tin tự đọc sai.** "OT 17h30-19h" bị đọc thành 17 giờ 30 phút. "OT 2h 30p" mất 30 phút. "An không OT, Bình OT 2h" sinh ra một cộng tác viên tên "An không OT", và "Bỏ OT 2h của An" sinh ra một người tên "Bỏ".
- **Dòng tăng ca bịa cho một tin xin về sớm** được cộng, dù tin không nhắc tới tăng ca.
- **Tăng ca của ngày chưa tới** được cộng: tin gửi ngày 14 ghi "Nam OT 2h ngày 17/10".

## Luật mới

Câu nào bộ đọc tin tự đọc được thì số được lấy từ tin gốc. Những dòng còn lại phải trả lời được bằng chữ trong tin; không trả lời được thì chờ kiểm tra. Ứng dụng không tự sửa số của câu mình không hiểu.

| Câu hỏi | Ví dụ bị giữ lại |
| --- | --- |
| Tin có nói tới việc này không? | Dòng tăng ca từ tin xin về sớm |
| Số phút này ở đâu ra? | Tin ghi 2h, dòng ghi 240 phút |
| Ngày này ở đâu ra? | Tin ghi 14/10, dòng ghi 15/10 |
| Người này có làm không? | "Chị An duyệt cho Bình OT 2h" mà dòng ghi An |
| Giờ này đã làm chưa? | "xin OT", "không OT", "OT 2h được không ạ?", "OT 2h bị hủy", tăng ca ghi ngày chưa tới |
| Tin có chắc không? | "gần 2 tiếng", "OT 20h", "sửa lại An OT 1h", "chắc An phải OT" |
| "Hôm nay" là ngày nào? | "Hôm nay An OT 2h" gửi lúc 0 giờ 20 |
| Có gì trong tin mà chưa có dòng? | Tin nhắc hai người, AI trả một; "14/10 và 15/10" mà chỉ có dòng cho ngày 14 |

Ngoài ra bộ đọc tin hiểu thêm cách viết thường gặp:

- Thời lượng: "2 tiếng rưỡi", "nửa tiếng", "từ 18h đến 20h", "2h 30p".
- Ngày: "hôm qua", "tối nay", "(14/10)", "thứ 4 14/10", "ngày 14.10", "ngày 14 tháng 10".
- Nhiều người: "mỗi bạn 1h30", "OT 14/10: An 2h, Bình 1h30", và danh sách dưới tiêu đề "Team Bếp OT ngày 14/10".

Các bước kiểm tra thêm không làm chậm phân tích. Phần lặp lại nay chỉ tính một lần mỗi lượt, nên đối chiếu một kỳ 1.500 tin giả lập mất khoảng 13 giây, bản trước mất từ 29 đến 39 giây trên cùng một máy, chưa kể thời gian gọi AI.

Mã: [`source_evidence.py`](../src/services/source_evidence.py), [`spoken_time.py`](../src/services/spoken_time.py), [`source_reconciliation.py`](../src/services/source_reconciliation.py), [`analysis_run.py`](../src/services/analysis_run.py). Bản Windows và bản Cloud dùng chung. Phiên cũ giữ nguyên kết quả; tạo phiên mới để dùng luật mới.

## Cái giá phải trả

Giữ lại thì có người phải xem. Tỉ lệ tin phải chờ duyệt ở bản này:

| | AI sai một chỗ | AI trả lời đúng |
| --- | ---: | ---: |
| Câu theo mẫu trong quy tắc | 34,2% | 22,2% |
| Câu nói tự do dùng khi phát triển | 27,1% | 0% |
| Câu nói tự do để riêng | 87,5% | 25,0% |
| Tin dễ hiểu lầm dùng khi phát triển | 94,4% | 50,0% |
| Tin dễ hiểu lầm để riêng | 100% | 87,5% |

22,2% ở dòng đầu là những tin thật sự chưa đủ căn cứ: tên trùng hai người, hoặc không ghi ngày làm. Hai dòng cuối cao vì ứng dụng không tự kết luận những câu như "Lẽ ra An OT 2h hôm qua nhưng khách hủy tiệc"; bản trước cũng giữ lại 69,2% và 87,5%.

## Giới hạn

- Câu trong phép đo do nhóm viết, không phải tin thật. Tin thật có thêm lỗi gõ, tiếng lóng và nhiều câu chen nhau.
- 0 tin lọt trong phép đo không có nghĩa là không bao giờ lọt. Lần chạy đầu của bộ tin dễ hiểu lầm thứ nhất cho thấy một kiểu câu chưa từng nghĩ tới vẫn có thể qua mặt các luật.
- Mỗi tin chỉ có một lỗi. Hai lỗi trong cùng một tin chưa được đo.
- Báo cáo không có chữ nào về tăng ca, như "Team Bếp: ngày 14/10 / An 2h", vẫn chỉ được lưu làm tin nguồn theo quy tắc nghiệp vụ, kể cả khi AI hiểu đó là tăng ca.
- Người bị bỏ sót chỉ được nhắc lại khi có tên trong danh sách nhân viên. Cộng tác viên bị bỏ sót trong một câu lạ thì chưa nhận ra được.

## Chạy lại

Mỗi lệnh mất khoảng một phút, không cần tài khoản nào.

```bash
python -m pip install -r requirements-dev.txt
python -B tools/measure_ai_errors.py --per-cell 100
python -B tools/measure_ai_errors.py --per-cell 100 --set held-out
python -B -m pytest -q tests/test_source_evidence.py
```

Kết quả đầy đủ trước và sau: [`ai-errors-2026-12-27.json`](verification/ai-errors-2026-12-27.json). Để đo bản trước, chép công cụ này vào cây mã ở commit `f5b8a54` rồi chạy cùng lệnh.
