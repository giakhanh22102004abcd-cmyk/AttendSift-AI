"""Build public README assets from synthetic data, never from a user's database.

Optional tooling: requirements-ui-test.txt + Pillow. Screenshots use installed
Edge. Generated workbook is held in memory; no employee workbook is committed.
"""
from pathlib import Path
from io import BytesIO
from html import escape
import argparse
import json
import logging
import sys
import tempfile
import textwrap
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / 'docs' / 'images' / 'story'


def fixtures():
    people = [dict(id=code, employee_code=code, full_name=name, aliases=[],
                   active=True, chatwork_account_id=account) for code, name, account in [
        ('DEMO01', 'Nguyễn Minh Quân', '101'),
        ('DEMO02', 'Trần Đức Quân', '102'),
        ('DEMO03', 'Lê Thu Bình', '103')]]
    def message(mid, name, body, day, account):
        return dict(message_id=mid, room_id='123', account_id=account, name=name,
                    body=body, send_time=f'2026-10-{day:02d}T16:30:00+07:00')
    messages = [
        message('DEMO-S01', 'Người báo cáo Demo',
                'Team Demo: ngày 14/10\nMinh Quân OT 2h\nĐức Quân OT 1h\nQuân OT 30p\nLan Demo (CTV) OT 45p', 15, '999'),
        message('DEMO-S02', 'Lê Thu Bình', 'Em xin phép về sớm 30 phút không làm bù.', 14, '103'),
        message('DEMO-S03', 'Lê Thu Bình', 'Em xin phép về sớm 30 phút không làm bù.', 16, '103'),
        message('DEMO-S04', 'Lê Thu Bình', 'Em xin phép nghỉ sáng ngày 15/10 (phép năm).', 14, '103'),
        message('DEMO-S05', 'Người báo cáo Demo', 'Nhắc cả nhóm kiểm tra lại báo cáo tháng.', 16, '999')]
    return {'initialized': True, 'revision': 1, 'employees': people}, messages


def svg(name, width, height, content):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">'
        '<style>text{font-family:Segoe UI,Arial,sans-serif} .muted{fill:#9aafc0} .ink{fill:#edf5fa}</style>'
        + content + '</svg>', encoding='utf-8')


def diagrams():
    svg('cover.svg', 1440, 590, '''
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#08151f"/><stop offset="1" stop-color="#123336"/></linearGradient><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#8dbdbb" stroke-opacity=".06"/></pattern></defs>
<rect width="1440" height="590" rx="24" fill="url(#bg)"/><rect width="1440" height="590" rx="24" fill="url(#grid)"/>
<rect x="48" y="44" width="8" height="25" rx="3" fill="#63ebc4"/><text x="70" y="64" font-size="21" fill="#e7f5f3" letter-spacing="3">ATTENDSIFT AI</text>
<text x="48" y="110" font-size="15" fill="#9db8bb" letter-spacing="2">CHATWORK → ATTENDANCE WORKFLOW</text>
<text x="44" y="191" font-size="54" font-weight="700" fill="#f3f8f9">Tin nhắn rời rạc.</text>
<text x="44" y="258" font-size="54" font-weight="700" fill="#63ebc4">Bảng công có căn cứ.</text>
<text x="48" y="310" font-size="22" fill="#c5d8dc">AI đọc nội dung. Quy tắc kiểm tra.</text>
<text x="48" y="344" font-size="22" fill="#c5d8dc">Con người xác nhận điều chưa rõ.</text>
<rect x="48" y="387" width="562" height="70" rx="12" fill="#112b33" stroke="#2b4f56"/>
<text x="67" y="416" font-size="18" fill="#eff8f6">Giữ tin nguồn · Tách tên trùng · Xuất Excel 5 sheet</text>
<text x="67" y="442" font-size="16" fill="#9db8bb">Windows Local / Cloud · Dữ liệu trong hình là giả lập</text>
<text x="48" y="535" font-size="17" fill="#9db8bb">Đặng Gia Khánh / Bộ phận AI</text>
<rect x="666" y="44" width="726" height="502" rx="18" fill="#0c1b25" stroke="#32505b"/>
<circle cx="689" cy="67" r="4" fill="#63ebc4"/><text x="704" y="73" font-size="15" fill="#a9c2c8">MỘT TIN NHẮN. HAI HƯỚNG XỬ LÝ.</text>
<rect x="690" y="94" width="678" height="122" rx="10" fill="#18323e"/>
<text x="708" y="120" font-size="15" fill="#9db8bb">01 / CHATWORK · DEMO-S01 · Ngày sự kiện: 14/10</text>
<text x="708" y="156" font-size="22" fill="#edf5fa">Minh Quân OT 2h</text><text x="708" y="189" font-size="22" fill="#edf5fa">Quân OT 30p</text>
<path d="M1028 217v22m-235 0h471m-471 0v18m471-18v18" stroke="#497681" fill="none" stroke-width="2"/>
<rect x="690" y="257" width="330" height="144" rx="10" fill="#11362f" stroke="#286252"/>
<text x="708" y="286" font-size="15" fill="#63ebc4">02 / KHỚP DUY NHẤT</text><text x="708" y="320" font-size="20" fill="#edf5fa">Nguyễn Minh Quân</text><text x="708" y="356" font-size="30" font-weight="700" fill="#63ebc4">120 phút OT</text><text x="708" y="382" font-size="16" fill="#b4d4c9">Giữ Source ID để đối chiếu</text>
<rect x="1036" y="257" width="332" height="144" rx="10" fill="#352c1d" stroke="#76603d"/>
<text x="1054" y="286" font-size="15" fill="#f4cc80">02 / CÓ HAI NGƯỜI TÊN QUÂN</text><text x="1054" y="320" font-size="20" fill="#edf5fa">Cần xác nhận nhân viên</text><text x="1054" y="356" font-size="27" font-weight="700" fill="#f4cc80">Chưa tính công</text><text x="1054" y="382" font-size="16" fill="#d3c5aa">Giữ riêng tại sheet kiểm tra</text>
<path d="M855 402v21m346-21v21M855 423h346m-173 0v15" stroke="#497681" fill="none" stroke-width="2"/>
<rect x="690" y="439" width="678" height="83" rx="10" fill="#142a36"/>
<text x="708" y="469" font-size="16" fill="#a9c2c8">03 / EXCEL · 5 SHEET</text><text x="708" y="500" font-size="20" fill="#edf5fa">Tin gốc → Chi tiết → Tổng kết / Kiểm tra / CTV</text>
''')
    blocks = [('01', 'Tin nguồn', 'Giữ nội dung và Source ID'),
              ('02', 'Đối chiếu', 'Người · ngày · thời lượng'),
              ('03', 'Phân nhóm', 'Chính thức · CTV · cần kiểm tra'),
              ('04', 'Excel', '5 sheet để đọc và đối chiếu')]
    parts = ['<rect width="1440" height="350" rx="22" fill="#f1f6fa"/>',
             '<text x="40" y="60" fill="#142d40" font-size="29" font-weight="700">Kiến trúc bắt đầu từ câu hỏi của con người</text>']
    for i, (number, title, subtitle) in enumerate(blocks):
        x = 40 + i * 350
        parts.append(f'<rect x="{x}" y="104" width="310" height="162" rx="14" fill="white" stroke="#cadce7"/>'
                     f'<text x="{x+22}" y="139" fill="#137f75" font-size="18">{number}</text>'
                     f'<text x="{x+22}" y="183" fill="#142d40" font-size="27" font-weight="600">{title}</text>'
                     f'<text x="{x+22}" y="225" fill="#4b6476" font-size="16">{escape(subtitle)}</text>')
        if i < 3:
            parts.append(f'<path d="M{x+318} 185h23m-8-7 8 7-8 7" fill="none" stroke="#137f75" stroke-width="2"/>')
    parts.append('<text x="40" y="311" fill="#4b6476" font-size="19">AI gợi ý sự kiện. Quy tắc kiểm tra. Người phụ trách xác nhận trường hợp chưa rõ.</text>')
    svg('journey.svg', 1440, 350, ''.join(parts))


BRAND_OUT = ROOT / 'docs' / 'images' / 'brand'
BRAND, INK = '#ffcc00', '#202632'  # --brand and --ink of static/brand-theme.css
BRAND_FONT = "'Segoe UI','Segoe UI Variable',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif"
BRAND_COPY = {
    'vi': {'tagline': ['Từ tin nhắn Chatwork đến bảng chấm công', 'có thể đối chiếu.'],
           'social': ['Từ tin nhắn Chatwork', 'đến bảng chấm công', 'có thể đối chiếu.'],
           'values': ['AI trích xuất', 'Quy tắc kiểm tra', 'Người xác nhận'],
           'label': 'AttendSift AI — Từ tin nhắn Chatwork đến bảng chấm công có thể đối chiếu'},
    'en': {'tagline': ['From Chatwork messages to attendance', 'reports with traceable evidence.'],
           'sentence': 'From Chatwork messages to attendance reports with traceable evidence',
           'values': ['AI extraction', 'Rule checks', 'Human review'],
           'label': 'AttendSift AI — From Chatwork messages to attendance reports with traceable evidence'},
}


def brand_document(width, height, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
            f'<style>text{{font-family:{BRAND_FONT}}}</style>{body}</svg>')


def brand_mark(x, y, size):
    """The application's favicon (static/favicon.svg), drawn at any size."""
    return (f'<g transform="translate({x} {y}) scale({size / 32:g})">'
            f'<rect width="32" height="32" rx="8" fill="{BRAND}"/>'
            f'<circle cx="16" cy="16" r="10" fill="none" stroke="{INK}" stroke-width="2"/>'
            f'<path d="M16 9v7l5 3" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/></g>')


def brand_background(width, height, radius):
    return ('<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#171c26"/><stop offset="1" stop-color="#28303e"/></linearGradient>'
            '<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">'
            '<path d="M32 0H0V32" fill="none" stroke="#ffffff" stroke-opacity=".05"/></pattern>'
            f'<radialGradient id="glow" cx=".78" cy=".5" r=".5"><stop offset="0" stop-color="{BRAND}" stop-opacity=".18"/>'
            f'<stop offset="1" stop-color="{BRAND}" stop-opacity="0"/></radialGradient></defs>'
            + ''.join(f'<rect width="{width}" height="{height}" rx="{radius}" fill="url(#{fill})"/>'
                      for fill in ('bg', 'grid', 'glow')))


def brand_flow(x, y):
    """Messages -> AI and rules -> a five-sheet workbook, 520 x 248. It has no words, so both languages share it:
    three rows are confirmed and one waits for a person with a question mark."""
    parts = []
    for index, top in enumerate((8, 92, 176)):
        parts.append(f'<rect x="0" y="{top}" width="184" height="64" rx="16" fill="#2c3444" stroke="#3d475a" stroke-width="1.5"/>'
                     f'<path d="M22 {top + 63}l-8 13 20-13" fill="#2c3444" stroke="#3d475a" stroke-width="1.5" stroke-linejoin="round"/>'
                     f'<rect x="15" y="{top + 61}" width="22" height="4" fill="#2c3444"/>'
                     f'<circle cx="30" cy="{top + 32}" r="13" fill="{(BRAND, "#9fb2c8", "#ffe27a")[index]}"/>'
                     f'<rect x="54" y="{top + 20}" width="{(104, 92, 112)[index]}" height="8" rx="4" fill="#8592a6"/>'
                     f'<rect x="54" y="{top + 36}" width="{(70, 82, 58)[index]}" height="8" rx="4" fill="#5c677a"/>')
    parts.append(f'<g fill="none" stroke="{BRAND}" stroke-width="2.5" stroke-linecap="round" opacity=".85">'
                 '<path d="M190 40C216 40 210 124 236 124"/><path d="M190 124H236"/>'
                 '<path d="M190 208C216 208 210 124 236 124"/></g>'
                 f'<circle cx="276" cy="124" r="40" fill="{BRAND}"/><path d="M256 106h40l-14 18v16l-12 6v-22z" fill="{INK}"/>'
                 f'<path d="M312 78l3 7 7 3-7 3-3 7-3-7-7-3 7-3z" fill="{BRAND}"/>'
                 f'<path d="M296 64l2 4 4 2-4 2-2 4-2-4-4-2 4-2z" fill="{BRAND}" opacity=".7"/>'
                 f'<g fill="none" stroke="{BRAND}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
                 '<path d="M322 124H350"/><path d="M343 117l8 7-8 7"/></g>'
                 '<rect x="358" y="0" width="162" height="248" rx="14" fill="#ffffff"/>'
                 '<path d="M358 14a14 14 0 0 1 14-14h134a14 14 0 0 1 14 14v20H358z" fill="#eef2f6"/>'
                 '<rect x="372" y="13" width="48" height="8" rx="4" fill="#b3bdca"/>'
                 '<rect x="432" y="13" width="30" height="8" rx="4" fill="#b3bdca"/>')
    for row, top in enumerate((46, 88, 130, 172)):
        waiting = row == 2
        if waiting:
            parts.append(f'<rect x="364" y="{top}" width="150" height="34" rx="8" fill="#fff5cb"/>')
        parts.append(f'<rect x="372" y="{top + 13}" width="{(56, 48, 60, 44)[row]}" height="8" rx="4" fill="#c4cdd8"/>'
                     f'<rect x="440" y="{top + 13}" width="28" height="8" rx="4" fill="#dde3ea"/>')
        if waiting:
            parts.append(f'<circle cx="494" cy="{top + 17}" r="10" fill="#ffffff" stroke="#d9a400" stroke-width="1.5"/>'
                         f'<text x="494" y="{top + 22}" font-size="14" font-weight="700" fill="#805600" text-anchor="middle">?</text>')
        else:
            parts.append(f'<circle cx="494" cy="{top + 17}" r="10" fill="#187044"/>'
                         f'<path d="M489 {top + 17}l3.5 3.5 6.5-7" fill="none" stroke="#ffffff" stroke-width="2.2" '
                         'stroke-linecap="round" stroke-linejoin="round"/>')
    for tab in range(5):
        left, active = 368 + tab * 30, tab == 0
        parts.append(f'<rect x="{left}" y="214" width="26" height="22" rx="5" fill="{BRAND if active else "#eef2f6"}"/>'
                     f'<text x="{left + 13}" y="230" font-size="12" font-weight="600" text-anchor="middle" '
                     f'fill="{INK if active else "#566171"}">{tab + 1}</text>')
    return f'<g transform="translate({x} {y})">{"".join(parts)}</g>'


def brand_values(x, y, size, items):
    dot = f'<tspan fill="{BRAND}"> · </tspan>'
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="#a9b4c4">{dot.join(escape(item) for item in items)}</text>'


def brand_banner(language):
    copy = BRAND_COPY[language]
    body = [brand_background(1280, 400, 28), brand_mark(64, 70, 80),
            f'<text x="168" y="131" font-size="60" font-weight="700" fill="#ffffff" letter-spacing="-.5">'
            f'AttendSift<tspan fill="{BRAND}"> AI</tspan></text>']
    body += [f'<text x="64" y="{216 + index * 42}" font-size="30" fill="#e2e7ee">{escape(line)}</text>'
             for index, line in enumerate(copy['tagline'])]
    body += [brand_values(64, 326, 22, copy['values']), brand_flow(700, 76)]
    return brand_document(1280, 400, ''.join(body), copy['label'])


def brand_social():
    vi, en = BRAND_COPY['vi'], BRAND_COPY['en']
    body = [brand_background(1280, 640, 0), brand_mark(88, 84, 96),
            f'<text x="84" y="276" font-size="84" font-weight="700" fill="#ffffff" letter-spacing="-1">'
            f'AttendSift<tspan fill="{BRAND}"> AI</tspan></text>']
    body += [f'<text x="88" y="{350 + index * 48}" font-size="38" fill="#e2e7ee">{escape(line)}</text>'
             for index, line in enumerate(vi['social'])]
    body += [f'<text x="88" y="520" font-size="25" fill="#a9b4c4">{escape(en["sentence"])}</text>',
             brand_values(88, 574, 24, vi['values']), brand_flow(712, 200)]
    return brand_document(1280, 640, ''.join(body), vi['label'])


def brand_assets():
    """Logo, README banners (vi/en) and the GitHub social preview, drawn as SVG and rendered by Edge.
    Banners keep transparent rounded corners; the social preview fills its 1280 x 640 frame."""
    from PIL import Image
    from playwright.sync_api import sync_playwright
    BRAND_OUT.mkdir(parents=True, exist_ok=True)
    sources = {'logo': (brand_document(512, 512, brand_mark(0, 0, 512), 'AttendSift AI'), 512, 512, 1, True),
               'banner-vi': (brand_banner('vi'), 1280, 400, 1.5, True),
               'banner-en': (brand_banner('en'), 1280, 400, 1.5, True),
               'social-preview': (brand_social(), 1280, 640, 1, False)}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        for name, (text, width, height, scale, transparent) in sources.items():
            source, render = BRAND_OUT / f'{name}.svg', BRAND_OUT / f'{name}.png'
            source.write_text(text, encoding='utf-8')
            page = browser.new_page(viewport={'width': width, 'height': height}, device_scale_factor=scale)
            page.goto(source.as_uri(), wait_until='load')
            page.screenshot(path=str(render), omit_background=transparent)
            page.close()
            image = Image.open(BytesIO(render.read_bytes()))
            image.save(render, optimize=True)
        browser.close()


def workbook_images():
    from PIL import Image, ImageDraw, ImageFont
    import openpyxl
    from cloud.app import finalize
    from src.utils.excel_export import export_to_excel
    roster, messages = fixtures()
    events = finalize([], messages, 10, 2026, 'DEMO-PUBLIC', employee_registry=roster)
    official = [e for e in events if e.get('classification') == 'official' and not e.get('needs_review')]
    assert sum(e.get('ot_minutes', 0) for e in official) == 180
    assert sum(e.get('paid_break_minutes', 0) for e in official) == 60
    assert len([e for e in events if e.get('classification') == 'unresolved']) == 1
    stream = BytesIO()
    export_to_excel(events, {'month': 10, 'year': 2026, 'snapshot': messages,
        'session_id': 'DEMO-PUBLIC', 'is_draft': True,
        'ai_settings': {'employee_registry': roster}}, stream)
    wb = openpyxl.load_workbook(BytesIO(stream.getvalue()), data_only=True)
    font_dir = Path('C:/Windows/Fonts')
    def font(size, bold=False):
        if font_dir.exists():
            return ImageFont.truetype(str(font_dir / ('arialbd.ttf' if bold else 'arial.ttf')), size)
        return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf', size)
    specs = [
        ('01-source.png', '1_TIN_NHAN_GOC', '01 / Tin nhắn gốc',
         'Ngày gửi giữ riêng với ngày sự kiện; tin báo hộ không biến thành công của người gửi.',
         [1, 4, 5, 7], [190, 260, 750, 300]),
        ('02-attendance.png', '2_CHAM_CONG', '02 / Chi tiết chính thức',
         'Cột được chọn từ workbook; nghỉ có lương tách khỏi phút thiếu giờ và OT.',
         [2, 5, 6, 7, 15, 20, 28], [185, 180, 285, 180, 210, 210, 250]),
        ('03-summary.png', '3_TONG_KET', '03 / Tổng kết',
         'Chỉ cộng sự kiện đủ căn cứ: 180 phút OT chính thức và 60 phút nghỉ có lương.',
         [1, 8, 9, 12, 15], [360, 240, 300, 300, 300]),
        ('04-review.png', '4_CAN_KIEM_TRA', '04 / Cần kiểm tra',
         'Tên “Quân” khớp hai nhân viên: giữ căn cứ, chờ chọn đúng người; chưa cộng công.',
         [1, 3, 4, 5, 6], [190, 190, 220, 650, 350]),
        ('05-contractors.png', '5_CTV', '05 / Cộng tác viên',
         'OT CTV 45 phút được giữ riêng, không cộng vào tổng OT chính thức.',
         [2, 3, 4, 5, 7], [290, 230, 230, 220, 630])]
    for filename, sheetname, title, subtitle, columns, widths in specs:
        sheet = wb[sheetname]
        width, height = sum(widths) + 80, 830
        image = Image.new('RGB', (width, height), '#f2f6f9')
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, width, 160), fill='#102a3d')
        draw.text((40, 26), title, font=font(34, True), fill='white')
        draw.text((40, 87), subtitle, font=font(21), fill='#c6e3ee')
        draw.text((40, 170), 'DỮ LIỆU GIẢ LẬP · Trình bày rút gọn từ workbook do mã nguồn xuất', font=font(18, True), fill='#137f75')
        x = 40
        for col, cell_width in zip(columns, widths):
            draw.rectangle((x, 212, x + cell_width, 296), fill='#205277')
            header = str(sheet.cell(4, col).value or '')
            for n, line in enumerate(textwrap.wrap(header, max(12, cell_width // 14))[:3]):
                draw.text((x + 12, 226 + n * 22), line, font=font(19, True), fill='white')
            x += cell_width
        y = 296
        for row in range(5, min(sheet.max_row + 1, 10)):
            if sheetname == '5_CTV' and sheet.cell(row, 1).value is None:
                break
            if not any(sheet.cell(row, col).value is not None for col in columns):
                continue
            rowheight = 82 if sheetname != '1_TIN_NHAN_GOC' else 90
            x = 40
            for col, cell_width in zip(columns, widths):
                draw.rectangle((x, y, x + cell_width, y + rowheight), fill='#d9eff6' if row % 2 else 'white', outline='#c9dce6')
                value = sheet.cell(row, col).value
                if hasattr(value, 'strftime'):
                    value = value.strftime('%d/%m/%Y')
                raw = str(value if value is not None else '')
                lines = []
                for line in raw.splitlines():
                    lines += textwrap.wrap(line, max(12, cell_width // 12)) or ['']
                shown = lines[:3]
                if len(lines) > 3:
                    shown[-1] = shown[-1].rstrip() + '…'
                for n, line in enumerate(shown):
                    draw.text((x + 12, y + 11 + n * 22), line, font=font(19), fill='#183446')
                x += cell_width
            y += rowheight
        draw.text((40, height - 76), 'Các ảnh không chứa tên nhân viên, khách hàng hoặc tin nhắn thật.', font=font(19), fill='#4b6476')
        draw.text((40, height - 42), 'Minh họa được dựng từ giá trị workbook; không phải ảnh chụp Microsoft Excel hoặc WPS.', font=font(17), fill='#4b6476')
        image.save(OUT / filename, optimize=True)
    wb.close()
    (OUT / 'demo-manifest.json').write_text(json.dumps({
        'synthetic': True, 'source_count': len(messages), 'official_ot_minutes': 180,
        'official_paid_break_minutes': 60, 'contractor_ot_minutes': 45,
        'unresolved_events': 1, 'notes': 'No live API calls; no production database.'}, indent=2), encoding='utf-8')


def screenshots():
    from playwright.sync_api import sync_playwright
    from werkzeug.serving import make_server
    from src.app.server import create_app
    from unittest.mock import Mock, patch
    roster, messages = fixtures()
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with tempfile.TemporaryDirectory(prefix='attendsift-docs-') as temp:
        app = create_app(temp)
        services = app.extensions['services']
        services['config'].set('chatwork_room_id', '123')
        services['config'].set('chatwork_room_name', 'Nhóm Demo — dữ liệu giả lập')
        services['employees'].import_entries([{k: v for k, v in person.items() if k != 'id'}
                                               for person in roster['employees']])
        services['db'].now_vn = lambda: '2026-10-16T16:00:00+07:00'
        from src.models.database import MessageRepository
        MessageRepository(services['db']).save_messages_batch(messages)
        export = services['export']
        # Checkpoints and history use synthetic extraction, never a remote provider.
        with patch.object(export.config_repo, 'get_ai_provider', return_value={
                'provider': 'custom', 'model': 'demo-offline', 'api_key': 'synthetic-offline-only', 'base_url': ''}):
            sid = export.create_session(10, 2026, True)['session_id']
            adapter = Mock()
            adapter.analyze_attendance.return_value = []
            with patch('src.services.export_service.create_ai_adapter', return_value=adapter):
                export.analyze(sid)
        server = make_server('127.0.0.1', 0, app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        errors = []
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(channel='msedge', headless=True)
                cover_page = browser.new_page(viewport={'width': 1440, 'height': 590}, device_scale_factor=2)
                cover_page.goto((OUT / 'cover.svg').as_uri(), wait_until='load')
                cover_page.screenshot(path=str(OUT / 'cover.png'))
                cover_page.close()
                context = browser.new_context(viewport={'width': 1600, 'height': 1000}, locale='vi-VN', device_scale_factor=1)
                context.route('**/*', lambda route: route.continue_() if
                    route.request.url.startswith(('http://127.0.0.1:', 'data:', 'blob:')) else route.abort())
                page = context.new_page()
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}', wait_until='networkidle')
                page.locator('.nav-item').nth(4).wait_for(state='visible')
                page.locator('.nav-item[data-section="sync"]').click()
                page.locator('#sync-section').wait_for(state='visible')
                page.wait_for_timeout(1500)
                for section in ['sync', 'export', 'history', 'settings', 'employees']:
                    page.locator(f'.nav-item[data-section="{section}"]').click()
                    page.locator(f'#{section}-section').wait_for(state='visible')
                    page.wait_for_timeout(700)
                    if section == 'export':
                        page.locator('#month').fill('2026-10')
                    page.screenshot(path=str(OUT / f'ui-{section}.png'))
                assert not errors, errors
                context.close()
                context = browser.new_context(viewport={'width': 1600, 'height': 1000},
                                              locale='vi-VN', device_scale_factor=2)
                context.route('**/*', lambda route: route.continue_() if
                    route.request.url.startswith(('http://127.0.0.1:', 'data:', 'blob:')) else route.abort())
                page = context.new_page()
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}', wait_until='networkidle')
                for section in ['export', 'employees']:
                    page.locator(f'.nav-item[data-section="{section}"]').click()
                    page.locator(f'#{section}-section').wait_for(state='visible')
                    page.wait_for_timeout(500)
                    page.locator('.workspace').screenshot(path=str(OUT / f'ui-{section}-focus.png'))
                assert not errors, errors
                context.close()
                browser.close()
        finally:
            server.shutdown()
            thread.join(timeout=5)
            server.server_close()
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--screenshots', action='store_true')
    parser.add_argument('--brand', action='store_true',
                        help='only rebuild the logo, README banners and social preview in docs/images/brand')
    args = parser.parse_args()
    if args.brand:
        brand_assets()
        print('Brand assets generated:', BRAND_OUT)
        raise SystemExit
    OUT.mkdir(parents=True, exist_ok=True)
    diagrams()
    workbook_images()
    if args.screenshots:
        errors = screenshots()
        (OUT / 'ui-capture-report.json').write_text(json.dumps({
            'browser': 'Microsoft Edge headless', 'synthetic_database': True,
            'tabs_captured': ['sync', 'export', 'history', 'settings', 'employees'],
            'javascript_errors': errors, 'live_api_called': False,
            'note': 'Browser screenshots do not certify WebView2 or Cloud deployment.'
        }, indent=2), encoding='utf-8')
    print('Public assets generated from synthetic fixtures:', OUT)
