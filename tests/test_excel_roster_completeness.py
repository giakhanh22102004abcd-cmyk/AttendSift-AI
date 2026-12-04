"""All active session-roster members remain visible without inventing attendance."""
from copy import deepcopy
from io import BytesIO

import openpyxl

from src.app.workbook_view import read_workbook_summary
from src.utils.excel_export import export_to_excel


def person(identity, name, active=True):
    return dict(id=identity,full_name=name,active=active,aliases=[],employee_code=identity)


def export(people, events=()):
    info=dict(month=10,year=2026,snapshot=[],
              ai_settings={'employee_registry':{'initialized':True,'revision':1,'employees':people}})
    original=deepcopy(info)
    output=BytesIO()
    export_to_excel(list(events),info,output)
    assert info==original
    return output.getvalue()


def test_idle_official_staff_have_zero_totals_and_no_invented_detail_events():
    content=export([person('DEMO-1','Lan Demo'),person('DEMO-2','Bình Demo'),
                    person('DEMO-OLD','Người Demo ngừng hoạt động',False)])
    wb=openpyxl.load_workbook(BytesIO(content),data_only=True)
    try:
        summary=wb['3_TONG_KET']
        assert {summary.cell(r,1).value for r in range(5,summary.max_row+1)}=={'Lan Demo','Bình Demo'}
        for row in (5,6):
            assert summary.cell(row,9).value==0
            assert summary.cell(row,11).value==0
            assert 'Chưa có sự kiện hợp lệ' in summary.cell(row,12).value
        assert wb['2_CHAM_CONG'].cell(5, wb['2_CHAM_CONG'].max_column-1).value is None
        assert wb['3_TONG_KET'].tables['TongKetTable'].ref=='A4:L6'
        assert wb['5_CTV']['H8'].value is None
    finally:
        wb.close()
    people=read_workbook_summary(content,'demo.xlsx')['people']
    assert len(people)==2
    assert all(p['classification']=='official' and p['count']==0 and p['ot']==0 and p['leave']==0 for p in people)


def test_pending_official_event_does_not_remove_person_or_count_unverified_ot():
    staff=person('DEMO-1','Lan Demo')
    event=dict(event_id='EVT-DEMO',person_id=staff['id'],employee_id=staff['id'],
               employee_name=staff['full_name'],classification='official',event_type='Tăng ca',
               event_date='2026-10-05',ot_minutes=90,source_message_ids=[],
               needs_review=True,review_state='pending',review_reason='Thiếu căn cứ giả lập')
    wb=openpyxl.load_workbook(BytesIO(export([staff],[event])),data_only=True)
    try:
        assert wb['3_TONG_KET']['A5'].value=='Lan Demo'
        assert wb['3_TONG_KET']['I5'].value==0
        assert wb['2_CHAM_CONG'].cell(5, wb['2_CHAM_CONG'].max_column-1).value is None
        assert wb['4_CAN_KIEM_TRA']['C5'].value=='Lan Demo'
        assert wb['5_CTV']['H8'].value is None
    finally:
        wb.close()


def test_namesakes_keep_separate_summary_totals_when_one_has_no_events():
    people=[person('DEMO-1','Lan Demo'),person('DEMO-2','Lan Demo')]
    event=dict(event_id='EVT-DEMO',person_id='DEMO-1',employee_name='Lan Demo',
               classification='official',event_type='Tăng ca',event_date='2026-10-05',
               ot_minutes=60,source_message_ids=[])
    wb=openpyxl.load_workbook(BytesIO(export(people,[event])),data_only=True)
    try:
        summary=wb['3_TONG_KET']
        rows={summary.cell(r,1).value:summary.cell(r,9).value for r in range(5,summary.max_row+1)}
        assert rows=={'Lan Demo [DEMO-1]':60,'Lan Demo [DEMO-2]':0}
        assert wb['2_CHAM_CONG']['D5'].value=='Lan Demo [DEMO-1]'
    finally:
        wb.close()
