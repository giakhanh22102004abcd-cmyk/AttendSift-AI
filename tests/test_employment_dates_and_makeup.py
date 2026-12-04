"""Synthetic regressions for dated staff membership and explicit makeup choices."""
from io import BytesIO
import openpyxl
import pytest
from cloud.app import finalize
from src.services.employee_registry import EmployeeRegistry
from src.utils.excel_export import export_to_excel
from src.app.workbook_view import read_workbook_summary


def registry():
    return {'initialized':True,'revision':1,'employees':[
        {'id':'DEMO','full_name':'Lan Demo','aliases':['Lan'],'active':True,
         'official_from':'2026-11-01','chatwork_account_id':'101'}]}


def message(body,month=10,day=23):
    return {'message_id':'DEMO-M','room_id':'DEMO','account_id':'101','name':'Lan Demo',
            'send_time':f'2026-{month:02d}-{day:02d}T08:00:00+07:00','body':body}


def export(events,sources,month,staff):
    stream=BytesIO()
    export_to_excel(events,dict(month=month,year=2026,snapshot=sources,
                               ai_settings={'employee_registry':staff}),stream)
    return stream.getvalue()


@pytest.mark.parametrize('month,body,group',[
    (10,'Team Demo: ngày 23/10\nLan (CTV) OT 1h','contractor'),
    (11,'Team Demo: ngày 23/11\nLan OT 1h','official'),
    (11,'Team Demo: ngày 23/11\nLan (CTV) OT 1h','official')])
def test_employment_start_is_applied_to_work_date_and_month_roster(month,body,group):
    staff=registry();sources=[message(body,month)]
    events=finalize([],sources,month,2026,'DEMO',employee_registry=staff)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1 and active[0]['classification']==group
    assert active[0]['review_state']=='valid' and active[0]['ot_minutes']==60
    content=export(events,sources,month,staff)
    view=read_workbook_summary(content,'demo.xlsx')
    assert len(view['people'])==1 and view['people'][0]['classification']==group
    assert view['people'][0]['ot']==60


def test_registry_validates_and_preserves_official_start_date():
    store={}
    service=EmployeeRegistry(lambda k,d=None:store.get(k,d),lambda k,v:store.__setitem__(k,v))
    person=service.upsert({'full_name':'Lan Demo','official_from':'2026-11-01'})
    snapshot=service.snapshot()
    service.upsert({'official_from':'2026-12-01'},person['id'])
    assert snapshot['employees'][0]['official_from']=='2026-11-01'
    assert service.read()['employees'][0]['official_from']=='2026-12-01'
    with pytest.raises(ValueError):
        service.upsert({'official_from':'2026-02-30'},person['id'])


def test_report_sent_after_promotion_still_uses_october_work_date():
    staff=registry()
    sources=[message('Team Demo: ngày 31/10\nLan (CTV) OT 1h',11,2)]
    events=finalize([],sources,10,2026,'DEMO',employee_registry=staff)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1 and active[0]['classification']=='contractor'
    assert active[0]['event_date']=='2026-10-31' and active[0]['review_state']=='valid'


def test_removing_actual_ot_columns_preserves_payable_ot_and_formula_cache():
    staff=registry();staff['employees'][0]['official_from']=''
    sources=[message('Team Demo: ngày 23/10\nLan Demo OT 2h')]
    events=[dict(event_id='EVT-DEMO',person_id='DEMO',employee_name='Lan Demo',
                 classification='official',event_type='Tăng ca',event_date='2026-10-23',
                 source_message_ids=['DEMO-M'],ot_minutes=120,ot_used_minutes=30)]
    content=export(events,sources,10,staff)
    wb=openpyxl.load_workbook(BytesIO(content),data_only=True)
    try:
        assert wb['3_TONG_KET']['I5'].value==90
        assert wb['3_TONG_KET']['J5'].value==1.5
        assert wb['2_CHAM_CONG']['R5'].value==90
        assert wb['2_CHAM_CONG']['S5'].value==1.5
        assert not any('thực tế' in str(c.value) for c in wb['3_TONG_KET'][4])
    finally:wb.close()
    view=read_workbook_summary(content,'demo.xlsx')
    assert view['people'][0]['ot']==90


@pytest.mark.parametrize('body,kind,minutes',[
    ('Em xin phép đi trễ 30p sẽ làm bù vào chiều nay.','Đi trễ',30),
    ('Em xin phép về sớm 1h30 phút, bù cho thứ 5 ngày 8/10 họp dự án Demo.','Về sớm',90)])
def test_makeup_choice_uses_request_day_and_full_duration_without_ot_debit(body,kind,minutes):
    staff=registry();staff['employees'][0]['official_from']=''
    sources=[message(body)]
    raw=[dict(employee_name='Lan Demo',person_id='AI',identity_evidence='Lan Demo',
              event_date='2026-10-08',event_type=kind,source_message_ids=['DEMO-M'],
              minutes_compensated=0,needs_review=True,review_reason='Old model date warning')]
    events=finalize(raw,sources,10,2026,'DEMO',employee_registry=staff)
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1
    event=active[0]
    assert event['event_date']=='2026-10-23' and event['review_state']=='valid'
    assert event['minutes_compensated']==minutes and event['minutes_not_compensated']==0
    assert event['ot_minutes']==event['ot_used_minutes']==0
    wb=openpyxl.load_workbook(BytesIO(export(events,sources,10,staff)),data_only=True)
    try:
        assert wb['2_CHAM_CONG']['H5'].value=='Có'
        assert wb['3_TONG_KET']['C5'].value==minutes/60
        assert not any(c.value for c in wb['4_CAN_KIEM_TRA'][5])
        assert all(not sheet['A2'].value for sheet in wb)
    finally:wb.close()
