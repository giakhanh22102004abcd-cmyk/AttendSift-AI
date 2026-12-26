"""Business totals, source traceability and the shared company Excel format."""
from io import BytesIO
from copy import deepcopy
import openpyxl
from cloud.app import finalize
from src.utils.excel_export import export_to_excel
from tests.test_typed_leave_and_workbook_layout import ROSTER, message


def test_company_format_and_moved_ids_preserve_formulas_and_cached_totals():
    sources=[message('Team Demo: ngày 8/10\nLan Demo OT 3h30\nAn Demo (CTV) OT 1h30',sent='2026-10-08T20:00:00+07:00')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    original_events=deepcopy(events)
    original_sources=deepcopy(sources)
    stream=BytesIO()
    export_to_excel(events,dict(month=10,year=2026,snapshot=sources,is_draft=True,
                               ai_settings={'employee_registry':ROSTER}),stream)
    raw=stream.getvalue()
    wb=openpyxl.load_workbook(BytesIO(raw),data_only=False)
    cached=openpyxl.load_workbook(BytesIO(raw),data_only=True)
    try:
        for sheet in wb:
            assert sheet['A1'].font.name=='Arial' and sheet['A1'].font.sz==20
            assert 'BẢN TẠM' not in sheet['A1'].value
            assert sheet['A4'].font.sz==14 and sheet['A4'].font.bold
            assert sheet['A5'].font.sz==12
            assert sheet['A4'].fill.fgColor.rgb.endswith('D8E6EF')
            assert sheet.freeze_panes=='A5'
            assert sheet['A4'].border.top.style=='medium'
            assert sheet['A4'].border.left.color.rgb.endswith('000000')
            assert sheet['B4'].border.left.style=='thin'
            assert all('?' not in str(cell.value) for cell in sheet[4])
            assert all(d.width<=108 for d in sheet.column_dimensions.values())
            assert 80<=sheet.sheet_view.zoomScale<=100
            assert sheet.sheet_view.topLeftCell=='A1'
            assert sheet.page_setup.fitToWidth==1
        source=wb['1_TIN_NHAN_GOC']
        assert source.max_column==5
        assert source['D5'].value==sources[0]['body']
        detail=wb['2_CHAM_CONG']
        assert detail.max_column==21
        assert detail['D5'].value=='Lan Demo'
        assert detail['H4'].value=='Làm bù'
        assert detail['S5'].value=='=R5/60'
        assert cached['2_CHAM_CONG']['S5'].value==3.5
        assert "'2_CHAM_CONG'!$R$5:" in wb['3_TONG_KET']['I5'].value
        assert "'2_CHAM_CONG'!$D$5:" in wb['3_TONG_KET']['I5'].value
        assert cached['3_TONG_KET']['I5'].value==210
        assert cached['3_TONG_KET']['J5'].value==3.5
        ctv=wb['5_CTV']
        assert ctv.max_column==7
        footer=next(r for r in range(5,ctv.max_row+1) if ctv.cell(r,3).value=='Số giờ OT')
        assert ctv.cell(footer+1,2).value==90
        assert ctv.cell(footer+1,3).value==1.5
        assert ctv.cell(footer,4).value is None
        assert ctv.tables['CTVSummaryTable'].ref.endswith(f'C{footer+1}')
        assert cached['5_CTV']['E5'].value==1.5
        assert ctv['B5'].number_format=='dd/mm/yyyy'
        assert source['A5'].number_format=='dd/mm/yyyy'
        assert detail['C5'].number_format=='dd/mm/yyyy'
        assert 'Hình thức bù' not in [c.value for c in detail[4]]
        assert 'Ghi chú' not in [c.value for c in detail[4]]
        assert 'Cần kiểm tra' not in [c.value for c in detail[4]]
        assert detail['T4'].value=='Số ngày nghỉ'
        assert detail['U4'].value=='Nội dung gốc'
        assert wb['3_TONG_KET']['K4'].value=='Tổng số ngày nghỉ'
        assert wb['3_TONG_KET'].max_column==12
        assert not any('thực tế' in str(c.value) for c in detail[4])
        assert not any('thực tế' in str(c.value) for c in wb['3_TONG_KET'][4])
        assert 'Số ngày nghỉ' not in [c.value for c in ctv[4]]
        assert all(not s['A2'].value for s in wb)
        assert wb['4_CAN_KIEM_TRA'].max_column==6
        assert all(not {'Source ID','Event ID'} & {c.value for c in sheet[4]} for sheet in wb)
        assert all(e.get('source_message_ids') for e in events if not e.get('is_excluded'))
        assert events==original_events and sources==original_sources
        assert all(e.get('event_id') for e in events)
        from src.app.workbook_view import read_workbook_summary
        summary=read_workbook_summary(raw,'demo.xlsx')
        assert all(p['count']==1 for p in summary['people'])
    finally:
        wb.close()
        cached.close()


def test_compact_display_keeps_full_source_and_paid_break_out_of_ctv():
    sources=[message('Em xin phép về sớm 30 phút không làm bù.'),
             message('Team Demo: ngày 9/10\nLan Demo OT 1h30\nAn Demo (CTV) OT 2h','DEMO-M2','2026-10-09T20:00:00+07:00')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    long_reason='Lý do giả lập để kiểm tra cách hiển thị ' * 12
    for event in events:
        event['reason']=long_reason
    stream=BytesIO()
    export_to_excel(events,dict(month=10,year=2026,snapshot=sources,
                               ai_settings={'employee_registry':ROSTER}),stream)
    wb=openpyxl.load_workbook(BytesIO(stream.getvalue()),data_only=True)
    try:
        detail=wb['2_CHAM_CONG']
        headers={c.value:c.column for c in detail[4]}
        assert 'Nghỉ sinh lý (phút)' not in headers
        assert sum(e.get('paid_break_minutes',0) for e in events)==30
        assert wb['3_TONG_KET']['B5'].value==0
        for row in range(5,detail.max_row+1):
            assert len(detail.cell(row,headers['Lý do']).value or '')<=100
            assert detail.row_dimensions[row].height<=409
        source=wb['1_TIN_NHAN_GOC']
        assert source['D5'].value==sources[0]['body']
        assert source['D6'].value==sources[1]['body']
        ctv=wb['5_CTV']
        assert not any('sinh lý' in str(c.value) or '30 phút' in str(c.value) for c in ctv[4])
        assert ctv['D5'].value==120 and ctv['E5'].value==2
        assert not any(c.value=='Mã nhân sự' for row in ctv for c in row)
        assert 'Tổng phút nghỉ có lương' not in [c.value for c in wb['3_TONG_KET'][4]]
        assert 'ghi chú' not in wb['4_CAN_KIEM_TRA']['A1'].value.casefold()
        assert all('quy tắc' not in str(s['A2'].value).casefold() for s in wb)
        assert wb['3_TONG_KET']['J5'].value==1.5
    finally:wb.close()


def test_review_send_timestamp_keeps_vietnam_date_and_seconds_on_two_lines():
    sources=[message('Nội dung giả lập cần đối chiếu.',sent='2026-10-19T18:07:35+00:00')]
    events=[dict(event_id='EVT-DEMO',person_id='DEMO-1',employee_name='Lan Demo',
                 classification='official',event_type='Tăng ca',event_date='2026-10-19',
                 source_message_ids=['DEMO-M1'],ot_minutes=60,needs_review=True,
                 review_state='pending',review_reason='Cần đối chiếu thời lượng.')]
    stream=BytesIO()
    export_to_excel(events,dict(month=10,year=2026,snapshot=sources,
                               ai_settings={'employee_registry':ROSTER}),stream)
    wb=openpyxl.load_workbook(BytesIO(stream.getvalue()),data_only=True)
    try:
        review=wb['4_CAN_KIEM_TRA']
        timestamp=review['A5']
        assert timestamp.value=='20/10/2026\n01:07:35'
        assert timestamp.data_type=='s'
        assert timestamp.number_format=='@'
        assert timestamp.alignment.wrap_text
        assert review.column_dimensions['A'].width>=18
        assert review.row_dimensions[5].height>=42
        assert wb['1_TIN_NHAN_GOC']['A5'].value.day==20
        assert wb['1_TIN_NHAN_GOC']['B5'].value=='01:07'
    finally:wb.close()
