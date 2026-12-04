"""Personal leave wording, stale AI warnings and genuine identity conflicts."""
import pytest
from cloud.app import finalize


def staff(name='Lan Demo',start='',account='101'):
    return {'initialized':True,'revision':1,'employees':[
        dict(id='DEMO',full_name=name,aliases=[],active=True,
             chatwork_account_id=account,official_from=start)]}


def source(body,name='Lan Demo',account='101',day=26):
    return dict(message_id='DEMO-M',room_id='DEMO',account_id=account,name=name,
                body=body,send_time=f'2026-10-{day:02d}T21:00:12+07:00')


@pytest.mark.parametrize('body,subtype',[
    ('Em xin phép nghỉ sáng thứ 3 ngày 27/10 (nghỉ bù).','Nghỉ bù'),
    ('Em xin nghỉ sáng thứ 3 ngày 27/10 (làm bù).',None)])
def test_explicit_half_day_makeup_leave_replaces_incorrect_ai_subtype(body,subtype):
    messages=[source(body)]
    raw=[dict(employee_name='Lan Demo',person_id='AI',event_type='Nghỉ',
              event_date='2026-10-27',event_subtype='Unknown AI category',leave_days=1,
              identity_evidence='Lan Demo',source_message_ids=['DEMO-M'],
              needs_review=True,review_reason='event_subtype: old warning')]
    events=finalize(raw,messages,10,2026,'DEMO',employee_registry=staff())
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1
    event=active[0]
    assert event['event_subtype']==subtype and event['leave_days']==.5
    assert event['classification']=='official' and event['review_state']=='valid'
    assert not event['validation_errors'] and not event['validation_warnings']
    assert event['ot_used_minutes']==event['ot_minutes']==0


def test_self_request_without_phep_does_not_bypass_real_account_conflict():
    messages=[source('Em xin nghỉ sáng ngày 27/10 (làm bù).',account='999')]
    events=finalize([],messages,10,2026,'DEMO',employee_registry=staff())
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1 and active[0]['review_state']=='pending'
    assert 'Chatwork ID người gửi' in active[0]['review_reason']


def test_compensatory_and_annual_labels_on_same_day_require_clarification():
    messages=[source('Em xin nghỉ sáng ngày 27/10 (nghỉ bù, phép năm).')]
    events=finalize([],messages,10,2026,'DEMO',employee_registry=staff())
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1 and active[0]['review_state']=='pending'
    assert active[0]['event_subtype'] is None and active[0]['ot_used_minutes']==0


def test_compound_self_request_has_one_pending_early_and_one_valid_unpaid_day():
    name='Lê Minh Demo'
    messages=[source('Em xin phép về sớm 2 tiếng ngày 19/10 và nghỉ ngày 20/10 (không lương)\nLý do: Việc riêng.',name=name,day=19)]
    raw=[dict(employee_name=person,person_id=f'AI-{i}',event_type='Về sớm',
              event_date=day,identity_evidence=person,source_message_ids=['DEMO-M'],
              needs_review=True,review_reason='Old AI identity/type warning')
         for i,(person,day) in enumerate([('Người Demo Khác','2026-10-19'),('anh Demo','2026-10-20')])]
    events=finalize(raw,messages,10,2026,'DEMO',employee_registry=staff(name))
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==2 and all(e['employee_name']==name for e in active)
    early=next(e for e in active if e['event_type']=='Về sớm')
    assert early['event_date']=='2026-10-19' and early['review_state']=='pending'
    assert early['requested_minutes']==120 and early['minutes_not_compensated']==0
    assert 'Old AI' not in early['review_reason']
    leave=next(e for e in active if e['event_type']=='Nghỉ')
    assert leave['event_date']=='2026-10-20' and leave['event_subtype']=='Không lương'
    assert leave['leave_days']==1 and leave['review_state']=='valid'


def test_october_ctv_with_november_official_date_clears_stale_ai_warning():
    name='Phạm Minh Demo'
    messages=[source('Team Demo: ngày 26/10\nMinh Demo (CTV) OT 1h30',name='Người báo hộ Demo',account='888')]
    raw=[dict(employee_name=name,person_id='AI',event_type='Tăng ca',event_date='2026-10-26',
              ot_minutes=90,identity_evidence='Minh Demo',source_message_ids=['DEMO-M'],
              needs_review=True,review_reason='Old official/CTV conflict')]
    events=finalize(raw,messages,10,2026,'DEMO',employee_registry=staff(name,'2026-11-01'))
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==1 and active[0]['classification']=='contractor'
    assert active[0]['review_state']=='valid' and active[0]['ot_minutes']==90
