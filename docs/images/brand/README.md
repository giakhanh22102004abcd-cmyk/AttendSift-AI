# Bộ nhận diện trên GitHub

Logo, banner đầu README và ảnh xem trước khi chia sẻ đường dẫn repository. Tất cả được vẽ bằng SVG trong `tools/build_readme_assets.py`, không dùng ảnh hay phông tải từ nguồn ngoài và không chứa dữ liệu thật.

| Tệp | Kích thước | Dùng ở |
| --- | --- | --- |
| `banner-vi.png` | 1920 × 600 | Đầu [README.md](../../../README.md) |
| `banner-en.png` | 1920 × 600 | Đầu [README_EN.md](../../../README_EN.md) |
| `social-preview.png` | 1280 × 640 | Ảnh xem trước của repository khi chia sẻ đường dẫn |
| `logo.png` | 512 × 512 | Ảnh đại diện, slide, tài liệu |

Mỗi ảnh PNG có tệp SVG nguồn cùng tên trong thư mục này.

## Nhận diện

- **Tên:** AttendSift AI. *Attend* là chấm công, *Sift* là sàng lọc: sàng lọc tin nhắn Chatwork thành bảng chấm công có căn cứ.
- **Biểu tượng:** đồng hồ trên nền vàng, giống favicon của ứng dụng (`static/favicon.svg`).
- **Màu:** vàng `#ffcc00` và mực `#202632` của `static/brand-theme.css`. Banner dùng nền tối để nổi rõ ở cả giao diện sáng và tối của GitHub.
- **Phông:** Segoe UI, như giao diện ứng dụng.
- **Hình minh họa:** tin nhắn → AI và quy tắc → workbook 5 sheet. Ba dòng đã xác nhận, một dòng có dấu hỏi chờ người phụ trách. Hình không có chữ nên dùng chung cho hai ngôn ngữ.

## Dựng lại

Trên Windows có Microsoft Edge, sau khi cài `requirements-ui-test.txt`:

```powershell
.venv\Scripts\python.exe tools/build_readme_assets.py --brand
```

Lệnh chỉ ghi vào thư mục này; ảnh trong `docs/images/story/` không đổi.

## Đặt ảnh xem trước trên GitHub

GitHub không lấy ảnh xem trước từ mã nguồn. Chủ repository mở **Settings › General › Social preview › Edit › Upload an image…** rồi chọn `docs/images/brand/social-preview.png`. GitHub khuyên dùng ảnh 1280 × 640 và nhận tệp dưới 1 MB.
