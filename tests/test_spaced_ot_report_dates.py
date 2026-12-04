import pytest
from cloud.app import finalize
from tests.test_personal_leave_reconciliation import staff, source


@pytest.mark.parametrize('day',['08 /11','08/ 11','08 / 11','08/11'])
def test_report_date_is_not_a_person_and_each_day_keeps_its_duration(day):
    name='Lan Demo'
    messages=[source(f'Team Demo đã tăng ca:\n07/11 Lan Demo tăng ca 3.5h\n{day} Lan Demo tăng ca 2h')]
    messages[0]['send_time']='2026-11-08T09:30:53+07:00'
    raw=[dict(employee_name=bad,person_id='AI-'+str(i),event_type='Tăng ca',
              event_date='2026-11-08',ot_minutes=120,identity_evidence=bad,
              source_message_ids=['DEMO-M'],needs_review=True)
         for i,bad in enumerate(['08','11 Lan Demo'])]
    events=finalize(raw,messages,11,2026,'DEMO',employee_registry=staff(name))
    active=[e for e in events if not e.get('is_excluded')]
    assert len(active)==2
    assert {(e['employee_name'],e['event_date'],e['ot_minutes']) for e in active}=={
        (name,'2026-11-07',210),(name,'2026-11-08',120)}
    assert all(e['review_state']=='valid' and e['classification']=='official' for e in active)
