# Bàn giao README, giao diện và đề án

Ngày biên soạn: **21/10/2026**. Tài liệu mô tả bản thay đổi trong workspace; không xác nhận website production đã được triển khai.

## Hồ sơ có thể sử dụng ngay

| File | Mục đích |
| --- | --- |
| [README tiếng Việt](../../README.md) / [English](../../README_EN.md) | Giới thiệu sản phẩm, cài đặt, kiến trúc, bằng chứng và giới hạn |
| [Đề án PDF](DE_AN_ATTENDSIFT_AI.pdf) | Hồ sơ 13 trang để trình duyệt / in |
| [Đề án Word](DE_AN_ATTENDSIFT_AI.docx) | Bản chỉnh sửa; phân trang có thể thay đổi theo phần mềm |
| [Đề án HTML](DE_AN_ATTENDSIFT_AI.html) | Bản xem offline, sơ đồ nhúng sẵn, có nút in / xuất PDF |
| [Nguồn đề án](DE_AN.md) | Nguồn nội dung quản lý phiên bản; sửa tại đây rồi dựng lại |
| [Ảnh desktop](../images/workspace-overview.png) / [Quy trình trên điện thoại](../images/workspace-mobile-journey.png) | Xem bố cục mới bằng dữ liệu giả lập |

Đề án có **User Flow, System Flow, Data Flow** và sơ đồ kiến trúc, cùng phạm vi, ngân sách, recovery, validation, mô hình dữ liệu, bảo mật, kế hoạch pilot và nghiệm thu. Đã phân biệt thiết kế đề xuất trong PDF gốc với schema thực tế của mã nguồn.

Ngân sách giữ trần tham khảo 3.000.000 VNĐ, trong đó 2.300.000 VNĐ là các khoản có dự toán và 700.000 VNĐ chưa phân bổ. Các khoản chưa phải cam kết chi hoặc báo giá thị trường. Hồ sơ được bàn giao riêng, không thêm route công khai ngân sách vào ứng dụng.

## Phần website đã chỉnh

Tổng quan có khối **chuẩn bị nhân sự → đồng bộ tin nhắn → đối chiếu và xuất công**; mỗi bước mở đúng trang nghiệp vụ. Giữ giao diện sáng, vàng FFCC00, bảng công theo người và điểm nhấn 3D. Giữ hai khối cuối trang mở theo cặp và cân bằng chiều cao trên desktop. Cùng mã giao diện được đồng bộ sang Local và Cloud, có cập nhật phiên bản tài nguyên để tránh cache cũ.

Không thay đổi quy tắc chấm công hoặc schema trong lần chỉnh giao diện này. Các ảnh mới dùng fixture giả lập, không đọc database hay workbook thật của người vận hành.

## Kết quả kiểm chứng

| Kiểm tra | Kết quả |
| --- | --- |
| Toàn bộ pytest | **542 đạt, 1 bỏ qua**, kiểm tra cần PostgreSQL |
| Responsive Local / Cloud | Đạt 320, 390, 768, 1024, 1440, 1920 px; khối đối chiếu có giới hạn cuộn, hai bên cân bằng |
| Khối quy trình mới | Ba nút mở đúng trang ở cả hai môi trường; không phát sinh POST trong kịch bản điều hướng |
| Dashboard Cloud hiện có | Điều hướng, Excel, mô phỏng, phân trang và review context đạt kịch bản trình duyệt |
| Lỗi JavaScript trong các kịch bản trên | Không ghi nhận |
| Hồ sơ PDF | 13 trang; kiểm tra vùng nội dung, trích xuất tiếng Việt và đủ ba luồng |
| Bản Word | Đọc được cấu trúc tài liệu và đủ 4 ảnh sơ đồ nhúng; chưa nghiệm thu hiển thị trên mọi bản Word / WPS |

Bản ghi máy đọc được: [verification](../verification/workspace-proposal-2026-10-21.json). Kết quả trình duyệt dùng dữ liệu giả lập và không gọi API Chatwork / AI thật; không phải phép đo độ chính xác mô hình hoặc kiểm thử xâm nhập. Lần này không dựng lại EXE; gói EXE cũ chưa chứa khối điều hướng mới.

## Dựng lại hồ sơ

Trong môi trường Python dành cho biên soạn, cài phụ thuộc tùy chọn rồi chạy từ thư mục repository:

```powershell
python -m pip install -r tools/requirements-docs.txt
python tools/build_proposal.py
```

Cần Microsoft Edge để render. Công cụ tạo lại SVG / PNG sơ đồ, HTML, PDF và Word từ `DE_AN.md`; kiểm tra nội dung không vượt vùng in an toàn. Không cần khóa API hoặc truy cập dữ liệu thật.

Để kiểm tra giao diện, dùng môi trường có phụ thuộc ứng dụng và Playwright:

```powershell
python tools/verify_workspace_journey.py
python tools/verify_responsive_workflows.py
python tools/verify_cloud_neural_ui.py
python tools/check_documentation.py
python tools/check_release_encoding.py .
python tools/release_audit.py .
python -m cloud.asset_policy
```

Các công cụ trình duyệt cần chạy lần lượt. Báo cáo tạm nằm trong `artifacts/` và không được đưa vào bộ phân phối công khai.

## Triển khai

Thay đổi đã được chuẩn bị ở mã nguồn Local / Cloud. Chưa push hoặc triển khai production trong lần bàn giao này. Với quy trình GitHub Desktop hiện dùng, **Push origin** rồi kiểm tra deployment Vercel; không chỉ sao chép riêng file README hoặc thư mục HTML của đề án lên website.

Khi cần cập nhật bộ Local cho máy khác, dựng lại và kiểm tra EXE theo [hướng dẫn đóng gói](../BUILD_CHAMCONG_MAU_TRANG.md); giữ dữ liệu cũ và sao lưu trước khi thay ứng dụng.
