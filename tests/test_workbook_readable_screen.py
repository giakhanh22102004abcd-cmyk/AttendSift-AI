from io import BytesIO
import openpyxl
from cloud.app import finalize
from src.utils.excel_export import export_to_excel
from src.utils.workbook_style import wrapped_lines
from tests.test_typed_leave_and_workbook_layout import ROSTER, message


def test_long_messages_and_headers_are_readable_without_shrinking_to_65_percent():
    body='Team Demo: ngày 8/10\nLan Demo OT 3h30\nAn Demo (CTV) OT 1h30\n'+'\n'.join(
        'Dòng minh họa công việc '+str(i) for i in range(12))
    sources=[message(body,sent='2026-10-08T20:00:00+07:00'),message('Em xin phép nghỉ 4 ngày 19/10-22/10 (Phép năm)','DEMO-2')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    output=BytesIO()
    export_to_excel(events,dict(month=10,year=2026,snapshot=sources,
                               ai_settings={'employee_registry':ROSTER}),output)
    workbook=openpyxl.load_workbook(BytesIO(output.getvalue()),data_only=True)
    try:
        widths=[]
        for sheet in workbook:
            # Actual WPS screenshot scale, not the previous 96dpi estimate.
            pixels=sum(sheet.column_dimensions[c.column_letter].width*10 for c in sheet[4])
            visible=pixels*sheet.sheet_view.zoomScale/100
            assert 1600<=visible<=1700
            widths.append(visible)
            assert 80<=sheet.sheet_view.zoomScale<=100
            assert sheet['A5'].font.sz==12
            lines=max(wrapped_lines(c.value,sheet.column_dimensions[c.column_letter].width,14) for c in sheet[4])
            assert sheet.row_dimensions[4].height>=lines*20+22
            assert not {'Source ID','Event ID'} & {c.value for c in sheet[4]}
        assert max(widths)-min(widths)<50
        source=workbook['1_TIN_NHAN_GOC']
        assert source['D5'].value==body
        assert source.row_dimensions[5].height>=15*18
        assert source.column_dimensions['E'].width>=24
        assert workbook['5_CTV'].row_dimensions[5].height>=15*18
        assert workbook['3_TONG_KET']['D5'].value==4
        assert workbook['3_TONG_KET']['I5'].value==210
    finally:
        workbook.close()
