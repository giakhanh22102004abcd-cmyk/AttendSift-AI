"""Package a verified Windows EXE without source, credentials or existing data."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = 'chamcongmautrang'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--verification', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--background', type=Path)
    parser.add_argument('--icon', type=Path)
    args = parser.parse_args()
    report = json.loads(args.verification.read_text(encoding='utf-8-sig'))
    if not all(report.get(key) is True for key in ('runtime_passed', 'desktop_passed', 'tests_passed')):
        raise SystemExit('Runtime, native desktop and source checks must pass.')
    if args.exe.read_bytes()[:2] != b'MZ' or report.get('exe_sha256') != digest(args.exe):
        raise SystemExit('Verification does not match this Windows executable.')
    if args.output_dir.exists():
        raise SystemExit('Use a new output folder; existing application data must not be overwritten.')
    archive_path = args.output_dir.with_suffix('.zip')
    if archive_path.exists():
        raise SystemExit('ZIP destination already exists; choose a fresh output folder.')
    args.output_dir.mkdir(parents=True)
    executable = args.output_dir / (NAME + '.exe')
    shutil.copyfile(args.exe, executable)
    if args.background:
        shutil.copyfile(args.background, args.output_dir / 'anh_nen.png')
    if args.icon:
        shutil.copyfile(args.icon, args.output_dir / (NAME + '.ico'))
    guide = '''CHẤM CÔNG MÀU TRẮNG — ATTENDSIFT AI

1. Giải nén toàn bộ ZIP vào một thư mục có quyền ghi, ví dụ Documents.
2. Mở chamcongmautrang.exe. Không cần cài Python.
3. Muốn có biểu tượng ngoài Desktop: chạy TAO_LOI_TAT_DESKTOP.bat.
4. Nếu cửa sổ ứng dụng không mở, dùng MO_BANG_TRINH_DUYET.bat.
   Cửa sổ nhúng dùng Microsoft Edge WebView2 trên Windows 10/11 x64.
5. Vào Nhân viên để nhập danh sách; Thiết lập để kết nối Chatwork và AI.
6. Đồng bộ tin → chọn tháng → phân tích → kiểm tra → xuất Excel.

Giao diện sáng trên mọi trang. Ảnh nền dùng ở màn hình khởi động và icon EXE.
Gói chạy sạch không kèm mã nguồn rời, API key hoặc dữ liệu nhân viên của máy cũ.
Máy mới cần nhập kết nối riêng; gọi Chatwork và AI cần Internet.
Dữ liệu Local không tự đồng bộ với website. File Excel xuất vào Downloads.

GIỮ DỮ LIỆU
Sau khi chạy, dữ liệu được lưu cạnh EXE trong data, config, backups, logs, outputs.
Muốn chuyển toàn bộ dữ liệu của chính bạn: đóng ứng dụng rồi sao lưu cả thư mục.
Khi cập nhật, chỉ thay EXE sau khi sao lưu; không xóa các thư mục dữ liệu cũ.
Không chạy cùng một thư mục bằng nhiều máy qua ổ mạng.
'''
    (args.output_dir / 'HUONG_DAN.txt').write_text(guide, encoding='utf-8-sig')
    browser = '@echo off\r\ncd /d "%~dp0"\r\nstart "" "%~dp0chamcongmautrang.exe" --headless --port 8766\r\ntimeout /t 5 /nobreak >nul\r\nstart "" "http://127.0.0.1:8766"\r\n'
    (args.output_dir / 'MO_BANG_TRINH_DUYET.bat').write_bytes(browser.encode('ascii'))
    shortcut = '''@echo off
set "CHAMCONG_PORTABLE_DIR=%~dp0"
powershell -NoProfile -Command "$w = New-Object -ComObject WScript.Shell; $s = $w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'chamcongmautrang.lnk')); $s.TargetPath = Join-Path $env:CHAMCONG_PORTABLE_DIR 'chamcongmautrang.exe'; $s.WorkingDirectory = $env:CHAMCONG_PORTABLE_DIR; $s.IconLocation = $s.TargetPath + ',0'; $s.Save()"
if errorlevel 1 (echo Could not create Desktop shortcut.) else (echo Desktop shortcut created.)
pause
'''
    (args.output_dir / 'TAO_LOI_TAT_DESKTOP.bat').write_bytes(shortcut.replace('\n', '\r\n').encode('ascii'))
    manifest = {
        'application': NAME, 'theme': 'light', 'platform': 'Windows 10/11 x64',
        'version': (ROOT / 'VERSION').read_text(encoding='utf-8').strip(),
        'source_commit': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']).decode().strip(),
        'exe_sha256': digest(executable), 'python_required': False,
        'source_files_included': False, 'credentials_included': False,
        'employee_data_included': False, 'code_signed': False,
        'verification': report,
    }
    (args.output_dir / 'THONG_TIN_GOI.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    (args.output_dir / (NAME + '.exe.sha256')).write_text(digest(executable) + '  ' + executable.name + '\n', encoding='ascii')
    with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(args.output_dir.iterdir()):
            if not path.is_file():
                raise SystemExit('Unexpected directory in the clean handoff.')
            archive.write(path, NAME + '/' + path.name)
    with zipfile.ZipFile(archive_path) as archive:
        if archive.testzip() is not None:
            raise SystemExit('ZIP integrity check failed.')
    archive_path.with_suffix('.zip.sha256').write_text(digest(archive_path) + '  ' + archive_path.name + '\n', encoding='ascii')
    print(f'PASS: clean portable ZIP at {archive_path}, {archive_path.stat().st_size} bytes.')


if __name__ == '__main__':
    main()
