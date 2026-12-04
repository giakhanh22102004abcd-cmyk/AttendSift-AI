"""Build the editable proposal, standalone HTML and print PDF from one Markdown source.

Install tools/requirements-docs.txt in an authoring environment. Uses installed
Microsoft Edge; never reads the production database or calls Chatwork/AI.
"""
from pathlib import Path
from html import escape
import json
import re
import textwrap
import xml.etree.ElementTree as ET

import markdown
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/proposal'
ART = ROOT / 'artifacts/proposal'
STEM = 'DE_AN_ATTENDSIFT_AI'


def node(x, y, title, text, accent=False):
    lines = textwrap.wrap(text, width=34)
    return (f'<rect x="{x}" y="{y}" width="290" height="64" rx="10" fill="'
            + ('#fff7d6' if accent else '#ffffff') + '" stroke="#d8d8ca"/>'
            + f'<text x="{x+14}" y="{y+22}" font-weight="700" font-size="17">{escape(title)}</text>'
            + ''.join(f'<text x="{x+14}" y="{y+40+i*16}" font-size="14" fill="#566171">{escape(line)}</text>'
                      for i, line in enumerate(lines[:2])))


def arrow(x1, y1, x2, y2, label=''):
    return (f'<path d="M{x1},{y1} L{x2},{y2}" stroke="#7f8f8b" stroke-width="1.7" fill="none" marker-end="url(#arrow)"/>'
            + (f'<text x="{(x1+x2)/2+7}" y="{(y1+y2)/2-3}" font-size="10" fill="#566171">{escape(label)}</text>' if label else ''))


def diagram(name, left_title, right_title, left, right, bridge=None, note='', right_flow=True, continue_right=False):
    rows = max(len(left), len(right))
    height = rows*80 + 95
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{height}" viewBox="0 0 680 {height}" role="img" aria-label="{escape(name)}">',
             '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8" fill="none" stroke="#7f8f8b"/></marker></defs>',
             '<style>text{font-family:Arial,sans-serif;fill:#24363b}</style>',
             f'<rect width="680" height="{height}" rx="14" fill="#f6f5ef"/>']
    for x, title, items in [(20, left_title, left), (370, right_title, right)]:
        parts.append(f'<text x="{x+4}" y="30" font-size="12" font-weight="700" letter-spacing="1">{escape(title)}</text>')
        for i, (title, body) in enumerate(items):
            y = 50+i*80
            parts.append(node(x, y, title, body, i == 0))
            if i and (x == 20 or right_flow):
                parts.append(arrow(x+145, y-16, x+145, y-4))
    if continue_right:
        start = 82+(len(left)-1)*80
        parts.append(f'<path d="M310,{start} H340 V82 H364" stroke="#7f8f8b" stroke-width="1.7" fill="none" marker-end="url(#arrow)"/>')
    if bridge:
        for row, label, direction in bridge:
            y = 82+row*80
            parts.append(arrow(316 if direction == 'right' else 364, y,
                               364 if direction == 'right' else 316, y))
            if label:
                parts.append(f'<text x="340" y="{y-8}" text-anchor="middle" font-size="9">{escape(label)}</text>')
    parts.append(f'<text x="22" y="{height-28}" font-size="11" fill="#566171">{escape(note)}</text></svg>')
    (OUT / 'diagrams' / f'{name}.svg').write_text(''.join(parts), encoding='utf-8')


def diagrams():
    (OUT / 'diagrams').mkdir(parents=True, exist_ok=True)
    diagram('architecture', 'WINDOWS LOCAL', 'WEBSITE CLOUD',
            [('EXE / localhost', 'Máy Windows của người vận hành'),
             ('Backend Flask', 'Đồng bộ, phân tích và kiểm tra'),
             ('SQLite', 'Tin, registry, phiên và chỉnh sửa'),
             ('Excel 5 sheet', 'File bàn giao và tổng quan chỉ đọc')],
            [('Trình duyệt / đăng nhập', 'Máy tính hoặc điện thoại'),
             ('Backend Flask', 'Xác thực, API và logic nghiệp vụ'),
             ('PostgreSQL', 'Kho dữ liệu Cloud độc lập Local'),
             ('Excel 5 sheet', 'Tải file qua phiên được xác thực')],
            note='Mỗi backend kết nối Chatwork và API AI qua Internet. Hai kho không tự đồng bộ.')
    diagram('user-flow', 'A · CHUẨN BỊ', 'B · HOÀN THÀNH KỲ CÔNG',
            [('01 · Truy cập', 'Mở EXE hoặc đăng nhập Cloud'),
             ('02 · Thiết lập', 'Chọn phòng, cấu hình Chatwork / AI'),
             ('03 · Danh sách chính thức', 'Nhập ID, họ tên và tên thường dùng'),
             ('04 · Đồng bộ / chọn tháng', 'Đọc tin nguồn và kiểm tra phạm vi')],
            [('05 · Tạo phiên phân tích', 'Snapshot và trích xuất sự kiện'),
             ('06 · Có dòng nghi vấn?', 'Có: xem nguồn, sửa / xác nhận / loại'),
             ('07 · Kiểm tra kết quả', 'Chính thức và CTV được tách riêng'),
             ('08 · Tải Excel / lưu bản duyệt', 'Nhân sự phê duyệt trước khi sử dụng')],
            note='Sau bước 04 → 05. Thiếu danh sách: quay về 03. Chưa đủ lịch sử: kiểm tra hoặc bản tạm.', continue_right=True)
    diagram('system-flow', 'A · ĐỒNG BỘ — KHÔNG GỌI AI', 'B · PHÂN TÍCH THEO YÊU CẦU',
            [('Lịch / người dùng kích hoạt', 'Task Scheduler / Cron / thao tác'),
             ('Kiểm tra quyền và khóa tác vụ', 'Tránh chạy chồng; lỗi được ghi lại'),
             ('Gọi Chatwork', 'Lấy tin trong cửa sổ API hỗ trợ'),
             ('Lưu theo ID và hash', 'Tin mới / không đổi / sửa phiên bản'),
             ('Lưu trạng thái đồng bộ', 'Thành công hoặc lỗi có dấu vết')],
            [('Kiểm tra tháng và registry', 'Tạo snapshot cho phiên báo cáo'),
             ('Gọi adapter AI theo lô', 'Lưu checkpoint cho phần đã xử lý'),
             ('Đối chiếu và validation', 'Nguồn, người, ngày, phút, trùng'),
             ('Đủ căn cứ / cần review', 'Sửa và kiểm tra lại nếu cần'),
             ('Lưu kết quả / xuất Excel', 'Giữ raw events và trạng thái phiên')],
            note='Lỗi API / quota: giữ dữ liệu và trạng thái để xử lý tiếp; không tự coi là báo cáo đã duyệt.')
    diagram('data-flow', 'DỮ LIỆU CHÍNH', 'NGỮ CẢNH / ĐÍCH LIÊN QUAN',
            [('D1 · Chatwork → kho tin', 'ID, phòng, người gửi, giờ, body, hash'),
             ('D2 · Snapshot theo phiên', 'Tin trong phạm vi và tháng báo cáo'),
             ('D3 / D4 · API AI ↔ backend', 'Payload theo lô → sự kiện trung gian'),
             ('D5 · Kết quả kiểm tra', 'Chưa rõ → chỉnh sửa / xác nhận / loại'),
             ('D6 · Excel 5 sheet', 'Báo cáo tải và lưu bởi người có quyền')],
            [('Phiên bản tin', 'Giữ dấu vết khi nội dung nguồn đổi'),
             ('Registry và revision', 'Bổ sung danh sách chính thức vào phiên'),
             ('Nhà cung cấp bên ngoài', 'Payload AI rời môi trường lưu trữ'),
             ('Chỉnh sửa và nhật ký', 'Tác động kết quả, không viết lại tin gốc'),
             ('Tổng quan đọc workbook', 'Hiển thị số liệu, không tự tính lại công')],
            bridge=[(0, '', 'right'), (1, '', 'left'), (2, '', 'right'), (3, '', 'left'), (4, '', 'right')],
            note='Local / Cloud lưu riêng. Dòng cần review không cộng tổng; mọi kết quả giữ liên kết tin nguồn.', right_flow=False)


CSS = '''
@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#eaece8;color:#24363b;font:10.5pt/1.65 Arial,sans-serif}
.report-page{width:210mm;height:297mm;margin:18px auto;padding:17mm 17mm 20mm;background:#fff;position:relative;break-after:page;overflow:hidden}
.report-page>p:last-of-type{margin-bottom:0}.diagram-page{font-size:9.5pt;line-height:1.55}.diagram-page .diagram{max-height:98mm}.diagram-page h2{margin-top:14px}.diagram-page table{font-size:10px;line-height:1.5}.diagram-page td,.diagram-page th{padding:7px 9px}
.page-top{display:flex;justify-content:space-between;border-bottom:1px solid #dbdfd7;padding-bottom:9px;margin-bottom:16px;font-size:8px;letter-spacing:1.7px;color:#60716b}
h1{font:700 29px/1.2 Arial,sans-serif;color:#243b40;margin:8px 0 21px;letter-spacing:normal}h2{font-size:15px;margin:20px 0 8px;color:#3c585b}h3{font-size:13px}p{margin:0 0 12px}strong{font-weight:700}
table{width:100%;border-collapse:collapse;margin:16px 0;font-size:10.5px;line-height:1.65;table-layout:fixed}th{text-align:left;background:#eff2ec;color:#3d575b;font-weight:700;padding:10px;border-bottom:1px solid #bfcabc}td{padding:9px 10px;vertical-align:top;border-bottom:1px solid #e5e6df;overflow-wrap:anywhere}tr:nth-child(even) td{background:#fafaf6}th:first-child,td:first-child{width:28%}a{color:#41676b;text-decoration:none}code{font:10px Consolas,monospace;overflow-wrap:anywhere}ul,ol{padding-left:21px;margin:12px 0}li{margin:7px 0}.diagram{width:100%;height:auto;max-height:151mm;display:block;margin:16px 0}
.footer{position:absolute;bottom:10mm;left:17mm;right:17mm;display:flex;justify-content:space-between;border-top:1px solid #dfe1d9;padding-top:8px;font-size:8px;letter-spacing:.5px;color:#697974}
.cover{border-top:7mm solid #ffcc00;padding-top:24mm;background:linear-gradient(150deg,#fff 50%,#f4f3e9)}.cover h1{font-size:48px;max-width:530px;line-height:1.12;margin:24px 0 18px}.cover h2{font:600 24px/1.4 Arial,sans-serif;max-width:530px}.cover table{margin:25px 0 24px;font-size:12px}.cover p{max-width:560px}.toc table{font-size:11px}.toc td:first-child,.toc th:first-child{width:10%}.toc td:nth-child(2){font-weight:700}.budget>p:first-of-type{background:#fff5d0;border-left:4px solid #d1b054;padding:16px;font-size:16px}.budget table{font-size:11px}.budget td:nth-child(2){font-weight:700;color:#806000}.source table{font-size:10px}.source p{font-size:11px}
.print-button{position:fixed;right:22px;bottom:22px;padding:13px 22px;background:#ffcc00;border:1px solid #a88d00;border-radius:8px;color:#24363b;font-weight:bold;cursor:pointer;z-index:10}
@media print{body{background:white}.report-page{margin:0;box-shadow:none}.report-page:last-of-type{break-after:auto}.print-button{display:none}}
@media screen and (max-width:820px){body{overflow-x:auto}.report-page{margin:12px}.print-button{bottom:12px;right:12px}}
'''


def convert_sections():
    source = (OUT / 'DE_AN.md').read_text(encoding='utf-8')
    sections = source.split('<!-- page -->')
    result = []
    for section in sections:
        html = markdown.markdown(section.strip(), extensions=['tables'], output_format='xhtml')
        result.append(html)
    return result


def standalone(sections):
    pages = []
    for i, body in enumerate(sections):
        def embed(match):
            svg = (OUT / match.group(1)).read_text(encoding='utf-8')
            return svg.replace('<svg ', '<svg class="diagram" ', 1)
        body = re.sub(r'<img[^>]*src="([^"]+\.svg)"[^>]*/>', embed, body)
        cls = {0: 'cover', 1: 'toc', 3: 'budget', 12: 'source'}.get(i, '')
        if '<svg' in body:
            cls += ' diagram-page'
        pages.append(f'<section class="report-page {cls}" id="page-{i+1}"><div class="page-top"><span>ATTENDSIFT AI / HỒ SƠ PILOT</span><span>V2.0 · 21.10.2026</span></div>{body}<footer class="footer"><span>ĐẶNG GIA KHÁNH / BỘ PHẬN AI · PHỤC VỤ XEM XÉT NỘI BỘ</span><span>{i+1:02d} / {len(sections):02d}</span></footer></section>')
    return '<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Đề án AttendSift AI</title><style>'+CSS+'</style></head><body>'+''.join(pages)+'<button class="print-button" onclick="window.print()">In / Xuất PDF</button></body></html>'


def inline(paragraph, element):
    if element.text:
        paragraph.add_run(element.text)
    for child in element:
        value = ''.join(child.itertext())
        if child.tag == 'img':
            image = OUT / child.attrib['src'].replace('.svg', '.png')
            from PIL import Image
            with Image.open(image) as bitmap:
                width, height = bitmap.size
            scale = min(6.5/width, 3.65/height)
            paragraph.add_run().add_picture(str(image), width=Inches(width*scale))
        elif child.tag == 'br':
            paragraph.add_run().add_break()
        else:
            run = paragraph.add_run(value)
            run.bold = child.tag == 'strong'
            run.italic = child.tag == 'em'
            if child.tag == 'code':
                run.font.name = 'Consolas'
                run.font.size = Pt(9)
            if child.tag == 'a':
                paragraph.add_run(' ('+child.attrib.get('href', '')+')').font.size = Pt(8)
        if child.tail:
            paragraph.add_run(child.tail)


def word_document(sections, *, output_dir=OUT, stem=STEM,
                  title='Đề án hệ thống chấm công Chatwork — AttendSift AI',
                  subject='User Flow, System Flow, Data Flow và pilot 03 tháng',
                  header_text='ATTENDSIFT AI  /  HỒ SƠ PILOT                                  V2.0 · 21.10.2026',
                  toc_note_index=1):
    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = 'Đặng Gia Khánh / Bộ phận AI'
    doc.core_properties.subject = subject
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.2677), Inches(11.6929)
    sec.top_margin, sec.bottom_margin = Inches(.62), Inches(.65)
    sec.left_margin = sec.right_margin = Inches(.85)
    normal = doc.styles['Normal']
    normal.font.name, normal.font.size = 'Arial', Pt(10)
    normal.paragraph_format.space_after = Pt(7)
    normal.paragraph_format.line_spacing = 1.15
    for name in ('Title', 'Heading 1', 'Heading 2', 'Heading 3'):
        doc.styles[name].font.color.rgb = RGBColor.from_string('243B40')
        doc.styles[name].font.name = 'Arial'
    doc.styles['Heading 1'].font.size = Pt(23)
    doc.styles['Heading 2'].font.size = Pt(13)
    header = sec.header.paragraphs[0]
    header.text = header_text
    header.style = 'Caption'
    footer = sec.footer.paragraphs[0]
    footer.add_run('ĐẶNG GIA KHÁNH / BỘ PHẬN AI   ·   NỘI BỘ                                      ')
    field = OxmlElement('w:fldSimple');field.set(qn('w:instr'), 'PAGE');footer._p.append(field)
    for index, html in enumerate(sections):
        if index:
            doc.add_page_break()
        if index == toc_note_index:
            doc.add_paragraph('Số trang trong mục lục tham chiếu bản PDF. Bản Word có thể thay đổi phân trang khi chỉnh sửa.', style='Caption')
        tree = ET.fromstring('<root>'+html+'</root>')
        for el in tree:
            if el.tag in ('h1', 'h2', 'h3'):
                doc.add_heading(''.join(el.itertext()), level=int(el.tag[1]))
            elif el.tag == 'p':
                inline(doc.add_paragraph(), el)
            elif el.tag in ('ol', 'ul'):
                for li in el:
                    inline(doc.add_paragraph(style='List Number' if el.tag == 'ol' else 'List Bullet'), li)
            elif el.tag == 'table':
                rows = el.findall('.//tr')
                table = doc.add_table(rows=0, cols=len(rows[0]));table.style = 'Light Shading Accent 1'
                for row in rows:
                    cells = table.add_row().cells
                    for cell, value in zip(cells, row):
                        inline(cell.paragraphs[0], value)
                        for run in cell.paragraphs[0].runs:
                            run.font.size = Pt(8.5)
                    tr_pr = row is rows[0]
                    if tr_pr:
                        prop = table.rows[-1]._tr.get_or_add_trPr()
                        repeat = OxmlElement('w:tblHeader');prop.append(repeat)
                doc.add_paragraph().paragraph_format.space_after = Pt(0)
    doc.save(output_dir / f'{stem}.docx')


def main():
    ART.mkdir(parents=True, exist_ok=True)
    diagrams()
    sections = convert_sections()
    html_path = OUT / f'{STEM}.html'
    html_path.write_text(standalone(sections), encoding='utf-8')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width':1000, 'height':1200}, device_scale_factor=1.5)
        for svg in (OUT / 'diagrams').glob('*.svg'):
            page.goto(svg.as_uri())
            page.locator('svg').screenshot(path=str(svg.with_suffix('.png')))
        page.goto(html_path.as_uri(), wait_until='load')
        page.evaluate('document.fonts.ready')
        page.emulate_media(media='print')
        overflow = page.locator('.report-page').evaluate_all('es=>es.map((e,i)=>({page:i+1,overflow:e.scrollHeight-e.clientHeight,contentBottom:Math.max(...[...e.children].filter(c=>!c.classList.contains("footer")).map(c=>c.getBoundingClientRect().bottom))-e.getBoundingClientRect().top,limit:e.clientHeight-65}))')
        bad = [p for p in overflow if p['overflow'] > 1 or p['contentBottom'] > p['limit']]
        if bad:
            raise RuntimeError(f'Proposal content exceeds page safe area: {bad}')
        for number in (1,2,4,6,7,9):
            page.locator(f'#page-{number}').screenshot(path=str(ART / f'page-{number:02d}.png'))
        page.pdf(path=str(OUT / f'{STEM}.pdf'), print_background=True, prefer_css_page_size=True)
        browser.close()
    word_document(sections)
    reader = PdfReader(OUT / f'{STEM}.pdf')
    text = '\n'.join(p.extract_text() or '' for p in reader.pages)
    assert len(reader.pages) == len(sections), (len(reader.pages), len(sections))
    for required in ('User Flow', 'System Flow', 'Data Flow', '700.000', '3.000.000'):
        assert required in text, required
    report = {'pages': len(reader.pages), 'layout_passed': True, 'pdf_text_passed': True,
              'diagrams': 4, 'formats': ['md','html','pdf','docx'],
              'page_measurements': overflow}
    (ART / 'build-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='page_measurements'}))


if __name__ == '__main__':
    main()
