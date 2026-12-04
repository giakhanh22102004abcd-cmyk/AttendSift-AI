# Báo cáo kết quả và chi phí V2

Hồ sơ chỉnh lý ngày **22/10/2026**, dựa trên PDF 3 trang do người dùng cung cấp, ảnh chi phí đã gửi và bằng chứng kỹ thuật ngày 21/10/2026. Đây là báo cáo kết quả công việc và phần cần hoàn thiện; đề án kỹ thuật trước đây được giữ riêng.

- [Báo cáo PDF — 8 trang](BAO_CAO_V2_DANH_GIA_VA_CHI_PHI.pdf).
- [Bản Word chỉnh sửa](BAO_CAO_V2_DANH_GIA_VA_CHI_PHI.docx).
- [HTML xem / in offline](BAO_CAO_V2_DANH_GIA_VA_CHI_PHI.html).
- [Nguồn nội dung](BAO_CAO_KET_QUA_V2.md).
- [Đánh giá chi tiết bản gốc và cách chỉnh lý](DANH_GIA_V2.md).
- [Bản ghi kiểm tra](../verification/v2-report-2026-10-22.json).

## Phạm vi kiểm tra

PDF đạt kiểm tra 8 trang, vùng nội dung không chồng chân trang, font nhúng Arial / Consolas, tiếng Việt và các số tiền trong ảnh. Đã xem các trang tóm tắt, đánh giá, chi phí, dự toán và nguồn tham khảo trên bản render. Word đọc được cấu trúc và bảng; chưa nghiệm thu phân trang trên từng phiên bản Word / WPS.

Số liệu **542 đạt, 1 bỏ qua** là bằng chứng kỹ thuật ghi ngày 21/10, không phải kết quả chạy lại khi biên soạn báo cáo này. Lần này không sửa logic, không gọi API thật, không mua dịch vụ và không triển khai website.

## Quy tắc số liệu chi phí

Các mức 0 / 500.000 / 1.800.000 / 3.000.000 VNĐ lấy từ ảnh người dùng; 700.000 VNĐ là phần trần chưa phân bổ. Quyền ChatGPT lấy từ nguồn lực công ty theo ảnh, không có giá mới được tự gán. Tổng thực chi và hoàn ứng chưa xác định từ bảng dự toán; không đổi số liệu trống thành 0 hoặc coi hạn mức là khoản đã thanh toán.

## Dựng lại

Từ thư mục repository, dùng môi trường biên soạn có Microsoft Edge:

```powershell
python -m pip install -r tools/requirements-docs.txt
python tools/build_v2_report.py
python tools/check_documentation.py
```

Công cụ xuất lại PDF, Word, HTML và bản ghi kiểm tra từ Markdown. Ảnh kiểm tra nằm trong `artifacts/report-v2/` và không nằm trong gói phân phối. Các bản PDF / Word dễ tìm được chép ra thư mục cha của repository khi bàn giao; sau khi sửa cần chép lại bản mới.

Hai nguồn tham khảo bên ngoài là DORA ROI và Atlassian DevEx 2026; chỉ áp dụng cách lập luận, không sao chép số liệu ngành thành kết quả dự án. Bản PDF tham chiếu trên ổ D được giữ nguyên.
