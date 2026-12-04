from datetime import date, datetime
import pytest
from cloud.app import finalize, period, TZ
from src.services.personnel_policy import leave_claims
from tests.test_personal_leave_reconciliation import staff, source


@pytest.mark.parametrize('span,count',[
    ('19/10-22/10',4),('19/10 đến 22/10',4),('19/10 tới 23/10',5),
    ('19-22/10',4),('30/10-02/11',4),('31/12/2026-02/01/2027',3)])
def test_all_days_in_explicit_leave_span(span,count):
    claims=leave_claims('Em xin phép nghỉ '+span+' (Phép năm)',date(2026,10,14))
    assert len(claims)==count
    assert sum(row['leave_days'] for row in claims.values())==count


def test_four_day_annual_leave_reaches_valid_payroll_rows():
    messages=[source('Em xin phép nghỉ 4 ngày 19/10-22/10 (Phép năm)\nLý do: Việc gia đình.',day=14)]
    raw=[dict(employee_name='Lan Demo',person_id='AI',event_type='Nghỉ',
              event_date=f'2026-10-{day}',event_subtype='Phép năm',leave_days=1,
              identity_evidence='Lan Demo',source_message_ids=['DEMO-M']) for day in (19,22)]
    events=finalize(raw,messages,10,2026,'DEMO',employee_registry=staff())
    active=[e for e in events if not e.get('is_excluded')]
    assert {e['event_date'] for e in active}=={f'2026-10-{day}' for day in range(19,23)}
    assert all(e['review_state']=='valid' and e['event_subtype']=='Phép năm' for e in active)
    assert sum(e['leave_days'] for e in active)==4
    from io import BytesIO
    import openpyxl
    from src.utils.excel_export import export_to_excel
    output=BytesIO()
    export_to_excel(events,dict(month=10,year=2026,snapshot=messages,
                               ai_settings={'employee_registry':staff()}),output)
    workbook=openpyxl.load_workbook(BytesIO(output.getvalue()),data_only=True)
    try:
        assert workbook['3_TONG_KET']['D5'].value==4
    finally:
        workbook.close()


@pytest.mark.parametrize('month,year,next_year,next_month',[(10,2026,2026,11),(12,2026,2027,1),(2,2028,2028,3)])
def test_next_five_days_included_but_sixth_excluded(month,year,next_year,next_month):
    start,end=period(month,year)
    assert start < datetime(next_year,next_month,5,23,59,59,tzinfo=TZ) < end
    assert end==datetime(next_year,next_month,6,tzinfo=TZ)


def test_second_of_next_month_report_uses_work_date_not_send_date():
    message=source('Team Demo: ngày 30/10\nLan Demo OT 2h\nngày 01/11\nLan Demo OT 3h')
    message['send_time']='2026-11-02T09:00:00+07:00'
    events=finalize([], [message],10,2026,'DEMO',employee_registry=staff())
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1 and active[0]['event_date']=='2026-10-30'
    assert active[0]['ot_minutes']==120 and active[0]['review_state']=='valid'
