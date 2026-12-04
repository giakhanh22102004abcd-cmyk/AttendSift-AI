"""Render the V2 work report and cost clarification without changing the original PDF.

Optional environment: tools/requirements-docs.txt, installed Microsoft Edge.
Reads authored Markdown and existing verification records, never HR databases.
"""
from pathlib import Path
from html import escape
import hashlib
import json
import sys
import unicodedata
import xml.etree.ElementTree as ET

import markdown
from pypdf import PdfReader
from docx import Document
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.build_proposal import word_document

OUT = ROOT / 'docs/reports'
ART = ROOT / 'artifacts/report-v2'
STEM = 'BAO_CAO_V2_DANH_GIA_VA_CHI_PHI'
TITLE = 'AttendSift AI — Báo cáo kết quả, đánh giá và chi phí V2'
DATE = '22/10/2026'

CSS = '''
@page{size:A4;margin:0}*{box-sizing:border-box}
body{margin:0;background:#edf0f3;color:#26353d;font:13px/1.65 Arial,sans-serif}
.report-page{position:relative;width:210mm;height:297mm;margin:20px auto;background:white;padding:15mm 17mm 20mm;break-after:page;overflow:hidden;border-top:5px solid #ffcc00}
.page-header{display:flex;justify-content:space-between;padding-bottom:10px;border-bottom:1px solid #dce2e6;font-size:8px;letter-spacing:1.2px;color:#5c6d74;margin-bottom:22px}
h1{font:700 27px/1.25 Arial,sans-serif;letter-spacing:normal;margin:0 0 18px;color:#22383f}h2{font:700 15px/1.5 Arial,sans-serif;margin:19px 0 9px;color:#3d5962}
p{margin:0 0 12px}p:last-of-type{margin-bottom:0}table{width:100%;table-layout:fixed;border-collapse:collapse;margin:16px 0;font-size:11px;line-height:1.6}
th{text-align:left;font-weight:700;background:#eef2f3;padding:9px 10px;border-bottom:1px solid #bccad0;color:#304f5b}td{vertical-align:top;padding:9px 10px;border-bottom:1px solid #dfe5e7;overflow-wrap:anywhere}tr:nth-child(even) td{background:#fafbfc}td:first-child,th:first-child{width:26%}
ol,ul{padding-left:21px;margin:12px 0}li{margin:9px 0}code{font:11px Consolas,monospace}a{color:#2e6476;text-decoration:none}strong{font-weight:700}
.page-footer{position:absolute;bottom:10mm;left:17mm;right:17mm;border-top:1px solid #dfe5e7;display:flex;justify-content:space-between;padding-top:9px;font-size:8px;color:#657780;letter-spacing:.4px}
.opening h1{font-size:32px}.opening>p:first-of-type{font-weight:700;letter-spacing:.4px;color:#806000}
.costs>p:first-of-type,.budget>p:first-of-type{border-left:4px solid #d1b054;background:#fff7d9;padding:13px 15px;font-size:12px;color:#695216}
.budget-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:15px 0 18px}.budget-summary article{background:#fffdf6;border:1px solid #e3dcc5;border-radius:8px;padding:13px}.budget-summary small{display:block;font-size:10px;color:#65716d}.budget-summary strong{display:block;font-size:21px;color:#806000;margin-top:5px}.budget-summary span{font-size:10px;color:#65716d}
.priorities table td:first-child,.priorities table th:first-child{width:7%}.priorities table{font-size:10.5px}.references table{font-size:10.5px}.references td:first-child,.references th:first-child{width:9%}
.print-button{position:fixed;bottom:20px;right:20px;padding:13px 20px;background:#ffcc00;border:1px solid #a88d00;border-radius:8px;font-weight:700;cursor:pointer}
@media print{body{background:#fff}.report-page{margin:0}.report-page:last-of-type{break-after:auto}.print-button{display:none}}
@media screen and (max-width:820px){.report-page{margin:12px}body{overflow-x:auto}}
'''


def read_sections():
    content = unicodedata.normalize('NFC', (OUT / 'BAO_CAO_KET_QUA_V2.md').read_text(encoding='utf-8'))
    return [markdown.markdown(s.strip(), extensions=['tables'], output_format='xhtml')
            for s in content.split('<!-- page -->')]


def html_document(sections):
    pages = []
    for index, body in enumerate(sections):
        cls = {0:'opening',3:'costs',4:'budget',5:'priorities',7:'references'}.get(index,'')
        if index == 4:
            cards = '<div class="budget-summary">'+''.join(
                f'<article><small>{escape(label)}</small><strong>{escape(amount)}</strong><span>{escape(note)}</span></article>'
                for label,amount,note in [('API dự phòng','500.000','VNĐ · pilot 03 tháng'),
                                          ('VPS nếu cần online','1.800.000','VNĐ · gói 12 tháng'),
                                          ('Chưa phân bổ','700.000','VNĐ · chưa giải ngân')])+'</div>'
            body = body.replace('<h2>', cards+'<h2>', 1)
        pages.append(f'<section id="page-{index+1}" class="report-page {cls}"><header class="page-header"><span>ATTENDSIFT AI / BÁO CÁO KẾT QUẢ &amp; HOÀN THIỆN V2</span><span>{DATE}</span></header>{body}<footer class="page-footer"><span>ĐẶNG GIA KHÁNH · BỘ PHẬN AI / TÀI LIỆU NỘI BỘ</span><span>{index+1:02d} / {len(sections):02d}</span></footer></section>')
    return '<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(TITLE)+'</title><style>'+CSS+'</style></head><body>'+''.join(pages)+'<button class="print-button" onclick="window.print()">In / Xuất PDF</button></body></html>'


def main():
    ART.mkdir(parents=True, exist_ok=True)
    sections = read_sections()
    # Reject a malformed editable source before rendering or creating Word.
    for html in sections:
        ET.fromstring('<root>'+html+'</root>')
    path = OUT / f'{STEM}.html'
    path.write_bytes(html_document(sections).encode('utf-8'))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width':1000,'height':1200}, device_scale_factor=1.5)
        page.goto(path.as_uri(),wait_until='load')
        page.evaluate('document.fonts.ready')
        page.emulate_media(media='print')
        measures = page.locator('.report-page').evaluate_all('''es=>es.map((e,i)=>{
            const r=e.getBoundingClientRect(),footer=e.querySelector('.page-footer').getBoundingClientRect();
            const children=[...e.children].filter(c=>!c.classList.contains('page-footer'));
            return {page:i+1,overflow:e.scrollHeight-e.clientHeight,
                    content_bottom:Math.max(...children.map(c=>c.getBoundingClientRect().bottom))-r.top,
                    safe_bottom:footer.top-r.top-14};})''')
        errors = [m for m in measures if m['overflow']>1 or m['content_bottom']>m['safe_bottom']]
        if errors:
            raise RuntimeError(f'Content exceeds page safe area: {errors}')
        for number in range(1,len(sections)+1):
            page.locator(f'#page-{number}').screenshot(path=str(ART/f'page-{number:02d}.png'))
        page.pdf(path=str(OUT/f'{STEM}.pdf'),print_background=True,prefer_css_page_size=True)
        browser.close()
    word_document(sections,output_dir=OUT,stem=STEM,title=TITLE,
                  subject='Kết quả thực hiện, bằng chứng V2, nguồn lực, chi tiêu và nghiệm thu',
                  header_text=f'ATTENDSIFT AI / BÁO CÁO KẾT QUẢ V2                              {DATE}',
                  toc_note_index=None)
    reader = PdfReader(OUT/f'{STEM}.pdf')
    assert len(reader.pages)==len(sections)==8
    text='\n'.join(p.extract_text() or '' for p in reader.pages)
    for expected in ('500.000','1.800.000','700.000','3.000.000','542','DORA','Atlassian'):
        assert expected in text, expected
    fonts = sorted({str(f.get_object().get('/BaseFont','')) for p in reader.pages
                    for f in p['/Resources'].get('/Font',{}).values()})
    assert all('Arial' in font or 'Consolas' in font for font in fonts), fonts
    document = Document(OUT/f'{STEM}.docx')
    assert len(document.tables)==9
    info={'date':'2026-10-22','pages':len(reader.pages),'layout_passed':True,
          'pdf_text_passed':True,'embedded_fonts':fonts,'word_structure_passed':True,
          'word_visual_pagination_verified':False,'source_test_results_are_historical':True,
          'budget_from_user_image':{'pilot_months':3,'api_reserve_vnd':500000,
                                    'hosting_cap_vnd':1800000,'hosting_term_months':12,
                                    'unallocated_vnd':700000,'cash_cap_vnd':3000000,
                                    'verified_paid_total_vnd':None},
          'page_measurements':measures,
          'sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in [OUT/'BAO_CAO_KET_QUA_V2.md',path,OUT/f'{STEM}.pdf',OUT/f'{STEM}.docx']}}
    (ROOT/'docs/verification/v2-report-2026-10-22.json').write_bytes(
        (json.dumps(info,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'pages':info['pages'],'layout_passed':True,'pdf_text_passed':True,
                      'word_structure_passed':True,'output_stem':STEM}))


if __name__=='__main__':
    main()
