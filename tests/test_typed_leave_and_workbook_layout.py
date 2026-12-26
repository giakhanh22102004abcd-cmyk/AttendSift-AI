"""Source-backed typed leave and consistent five-sheet Excel presentation."""
from copy import deepcopy
from io import BytesIO
import openpyxl
from openpyxl.utils import get_column_letter
from cloud.app import finalize
from src.utils.excel_export import export_to_excel


ROSTER={'initialized':True,'revision':1,'employees':[
    dict(id='DEMO-1',full_name='Lan Demo',aliases=[],active=True,chatwork_account_id='101')]}


def message(body, mid='DEMO-M1',sent='2026-10-01T08:00:00+07:00'):
    return dict(message_id=mid,room_id='DEMO',account_id='101',name='Lan Demo',body=body,send_time=sent)


def workbook(events,messages):
    out=BytesIO()
    export_to_excel(events,dict(month=10,year=2026,snapshot=messages,
                               ai_settings={'employee_registry':ROSTER}),out)
    return openpyxl.load_workbook(BytesIO(out.getvalue()),data_only=True)


def test_annual_range_and_half_day_unpaid_populate_separate_summary_columns():
    sources=[message('Em xin phép nghỉ ngày 7-9/10 và ngày 12/10 (phép năm).'),
             message('Em xin phép nghỉ chiều ngày 15/10 (không lương).','DEMO-M2')]
    original=deepcopy(sources)
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==5
    assert sum(e['leave_days'] for e in active if e['event_subtype']=='Phép năm')==4
    assert sum(e['leave_days'] for e in active if e['event_subtype']=='Không lương')==.5
    assert all(e['review_state']=='valid' for e in active)
    wb=workbook(events,sources)
    try:
        assert wb['3_TONG_KET']['D5'].value==4
        assert wb['3_TONG_KET']['E5'].value==.5
        assert wb['3_TONG_KET']['K5'].value==4.5
        assert wb['3_TONG_KET']['I5'].value==0
        assert sources==original
    finally:wb.close()


def test_off_half_day_is_reportable_and_wrong_ai_kind_is_audit_only():
    sources=[message('Em xin phép off sáng T6 ngày 16/10 (0.5 phép năm).')]
    raw=[dict(employee_name='Lan Demo',person_id='AI',event_type='Tăng ca',event_date='2026-10-16',
              source_message_ids=['DEMO-M1'],identity_evidence='Lan Demo',ot_minutes=120)]
    events=finalize(raw,sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1 and active[0]['event_type']=='Nghỉ'
    assert active[0]['leave_days']==.5 and active[0]['review_state']=='valid'
    assert events[0]['source_only']


def test_makeup_promise_keeps_review_but_not_a_false_work_date_warning():
    sources=[message('Em xin phép đi trễ 30p sẽ làm bù vào ngày mai.\nLý do: việc giả lập.',
                     sent='2026-10-21T23:00:00+00:00')]
    raw=[dict(employee_name='Lan Demo',person_id='AI',event_type='Đi trễ',event_date='2026-10-23',
              source_message_ids=['DEMO-M1'],identity_evidence='Lan Demo',minutes_compensated=30)]
    events=finalize(raw,sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1
    event=active[0]
    assert event['event_date']=='2026-10-22'
    assert event['minutes_compensated']==30 and event['minutes_not_compensated']==0
    assert event['makeup_requested'] and not event['needs_review']
    assert 'AI gán ngày' not in str(event['review_reason'])
    wb=workbook(events,sources)
    try:
        assert str(wb['1_TIN_NHAN_GOC']['A5'].value).startswith('2026-10-22')
        assert wb['1_TIN_NHAN_GOC']['B5'].value=='06:00'
    finally:wb.close()


def test_all_five_sheets_have_full_tables_borders_and_centered_titles():
    sources=[message('Em xin phép nghỉ ngày 7/10 (phép năm).'),
             {**message('Team Demo: ngày 8/10\nAn Demo (CTV) OT 1h','DEMO-M2'),
              'account_id':'999','name':'Người báo hộ Demo'}]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    wb=workbook(events,sources)
    try:
        assert len(wb.sheetnames)==5
        for sheet in wb:
            assert sheet.tables
            assert sheet['A1'].alignment.horizontal=='center'
            assert sheet.freeze_panes=='A5'
            assert f'A1:{get_column_letter(sheet.max_column)}1' in {str(r) for r in sheet.merged_cells.ranges}
            assert sheet['A5'].border.left.style=='medium'
            assert sheet['A5'].border.right.style=='thin'
        assert wb['3_TONG_KET'].tables['TongKetTable'].ref=='A4:L5'
        assert wb['2_CHAM_CONG'].tables['ChamCongTable'].ref=='A4:U5'
        assert wb['3_TONG_KET']['K4'].fill.fgColor.rgb==wb['3_TONG_KET']['L4'].fill.fgColor.rgb
        assert wb['3_TONG_KET']['K5'].fill.fgColor.rgb==wb['3_TONG_KET']['L5'].fill.fgColor.rgb
        assert len(wb['5_CTV'].tables)==2
        assert wb['5_CTV'].tables['CTVDetailsTable'].ref=='A4:G5'
    finally:wb.close()


def test_compound_early_and_unpaid_leave_keep_independent_dates():
    sources=[message('Em xin phép về sớm 2 tiếng ngày 19/10 và nghỉ ngày 20/10 (không lương).')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    leave=[e for e in active if e['event_type']=='Nghỉ']
    assert len(leave)==1
    assert leave[0]['event_date']=='2026-10-20'
    assert leave[0]['leave_days']==1
    wb=workbook(events,sources)
    try:
        assert wb['3_TONG_KET']['E5'].value==1
        assert wb['3_TONG_KET']['D5'].value==0
    finally:wb.close()


def test_same_overtime_kind_on_different_days_is_not_a_duplicate():
    sources=[message('Team Demo: ngày 8/10\nLan Demo OT 1h\nngày 9/10\nLan Demo OT 2h')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    assert {(e['event_date'],e['ot_minutes']) for e in active}=={
        ('2026-10-08',60),('2026-10-09',120)}


def test_mixed_makeup_and_unpaid_leave_do_not_create_or_consume_overtime():
    sources=[message('Em xin phép nghỉ chiều thứ 6 ngày 23/10 (làm bù), nghỉ cả ngày thứ 2 ngày 26/10 (không lương).')]
    raw=[dict(employee_name='Lan Demo',person_id='AI',event_type='Tăng ca',event_date='2026-10-23',
              source_message_ids=['DEMO-M1'],identity_evidence='Lan Demo',ot_minutes=240,
              ot_used_minutes=240)]
    events=finalize(raw,sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==2
    by_day={e['event_date']:e for e in active}
    pending=by_day['2026-10-23']
    assert pending['event_type']=='Nghỉ' and pending['event_subtype'] is None
    assert pending['leave_days']==.5 and pending['review_state']=='valid'
    assert pending['leave_makeup_requested'] and pending['hours_compensation']=='Có làm bù'
    unpaid=by_day['2026-10-26']
    assert unpaid['event_subtype']=='Không lương' and unpaid['leave_days']==1
    assert unpaid['review_state']=='valid'
    assert all(e['ot_minutes']==e['ot_used_minutes']==e['minutes_compensated']==0 for e in active)
    wb=workbook(events,sources)
    try:
        assert wb['3_TONG_KET']['E5'].value==1
        assert wb['3_TONG_KET']['I5'].value==0
        assert wb['3_TONG_KET']['H5'].value==0
        assert wb['3_TONG_KET']['I5'].value==0
        assert wb['2_CHAM_CONG']['H5'].value=='Có'
        assert 'Hình thức bù' not in [c.value for c in wb['2_CHAM_CONG'][4]]
    finally:wb.close()


def test_annual_and_unpaid_categories_stay_with_their_own_dates():
    sources=[message('Em xin phép nghỉ sáng ngày 23/10 (phép năm), nghỉ cả ngày 26/10 (không lương).')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    assert {(e['event_date'],e['event_subtype'],e['leave_days']) for e in active}=={
        ('2026-10-23','Phép năm',.5),('2026-10-26','Không lương',1)}


def test_makeup_leave_does_not_erase_existing_verified_overtime():
    sources=[message('Team Demo: ngày 22/10\nLan Demo OT 2h',sent='2026-10-22T20:00:00+07:00'),
             message('Em xin phép nghỉ chiều ngày 23/10 (làm bù), nghỉ cả ngày 26/10 (không lương).','DEMO-M2')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    wb=workbook(events,sources)
    try:
        assert wb['3_TONG_KET']['I5'].value==120
        assert wb['3_TONG_KET']['H5'].value==0
        assert wb['3_TONG_KET']['I5'].value==120
        assert wb['3_TONG_KET']['E5'].value==1
    finally:wb.close()


def test_no_makeup_leave_is_not_marked_as_makeup_or_automatically_unpaid():
    sources=[message('Em xin phép nghỉ chiều ngày 23/10 (không làm bù).')]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=ROSTER)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1
    assert active[0]['leave_makeup_requested'] is False
    assert active[0]['event_subtype'] is None
    assert active[0]['review_state']=='valid'
    wb=workbook(events,sources)
    try:
        assert wb['2_CHAM_CONG']['H5'].value=='Không'
        assert 'Hình thức bù' not in [c.value for c in wb['2_CHAM_CONG'][4]]
        assert wb['3_TONG_KET']['E5'].value==0
        assert wb['3_TONG_KET']['I5'].value==0
    finally:wb.close()
