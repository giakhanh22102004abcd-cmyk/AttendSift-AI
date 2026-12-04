"""Source dates and per-person CTV labels must beat bad AI interpretations."""
from copy import deepcopy
from io import BytesIO

import pytest

from cloud.app import finalize
from src.app.workbook_view import read_workbook_summary
from src.services.employee_registry import EmployeeRegistry
from src.services.event_policy import is_ctv_text_only
from src.services.source_reconciliation import extract_explicit_claims
from src.utils.excel_export import export_to_excel
from tests.test_source_reconciliation import msg, row


@pytest.mark.parametrize('header', ['Team Demo: 20/10', 'TEAM Demo:20/10',
                                     'Nhóm Demo：20/10', 'Team Demo: 20/10/2026:'])
def test_team_date_without_ngay_is_work_date_not_send_date(header):
    source=msg('report','Người báo hộ',header+'\nLan Demo OT 3h\nGia Demo OT 4h30',
               '2026-10-21',77)
    claims=extract_explicit_claims(source,[source],10,2026,roster_policy=True)
    assert {(c['employee_name'],c['event_date'],c['ot_minutes']) for c in claims}=={
        ('Lan Demo','2026-10-20',180),('Gia Demo','2026-10-20',270)}
    assert all(not c.get('missing_work_date') for c in claims)


def test_client_date_inside_team_description_does_not_set_work_date():
    source=msg('report','Người báo hộ','Team Demo: đối ứng tài liệu 20/10\nLan Demo OT 3h',
               '2026-10-21',77)
    claims=extract_explicit_claims(source,[source],10,2026,roster_policy=True)
    assert len(claims)==1 and claims[0]['missing_work_date']


def test_whole_report_identity_quote_does_not_make_coworkers_ctv():
    body='Team Demo: 20/10\nLan Demo OT 3h\nCẩm (CTV) OT 30ph'
    source=msg('report','Người báo hộ',body,'2026-10-21',77)
    assert not is_ctv_text_only(row('report','Lan Demo','2026-10-20','Tăng ca',180,
                                  identity_evidence=body),[source])
    assert is_ctv_text_only(row('report','Cẩm','2026-10-20','Tăng ca',30),[source])


def test_cloud_finalize_and_excel_keep_official_staff_and_remove_phantom_send_day():
    data={}
    registry=EmployeeRegistry(lambda key,default=None:deepcopy(data.get(key,default)),
                              lambda key,value:data.update({key:deepcopy(value)}))
    registry.import_entries(['Nguyễn Lan Demo','Phạm Tường Demo','Lê Gia Demo','Trần Nghĩa Demo'])
    staff=registry.snapshot()
    body=('Team Demo: 20/10\nLan Demo OT 3h: đối ứng Client A\n'
          'Tường Demo OT 1h: đối ứng Client B\nGia Demo OT 4h30: đối ứng Client C\n'
          'Cẩm (CTV) OT 30ph: đối ứng Client D')
    source=msg('report','Người báo hộ',body,'2026-10-21',77)
    original=deepcopy(source)
    # Simulate duplicated full names, a borrowed CTV label, a hallucinated
    # registered employee and the model confusing send date with work date.
    raw=[row('report',name,day,'Tăng ca',60,identity_evidence=body)
         for name in ['Nguyễn Lan Demo','Phạm Tường Demo','Lê Gia Demo','Cẩm (CTV)']
         for day in ['2026-10-20','2026-10-21']]
    raw += [deepcopy(raw[0]),row('report','Trần Nghĩa Demo','2026-10-20','Tăng ca',60,
                               identity_evidence=body)]
    untouched=deepcopy(raw)
    events=finalize(raw,[source],10,2026,'synthetic',employee_registry=staff)
    active=[e for e in events if not e.get('is_excluded') and not e.get('source_only')]
    assert {(e['employee_name'],e['event_date'],e['classification'],e['ot_minutes']) for e in active}=={
        ('Nguyễn Lan Demo','2026-10-20','official',180),
        ('Phạm Tường Demo','2026-10-20','official',60),
        ('Lê Gia Demo','2026-10-20','official',270),
        ('Cẩm (CTV)','2026-10-20','contractor',30)}
    assert all(e['review_state']=='valid' and not e['validation_errors'] for e in active)
    assert raw==untouched and source==original
    output=BytesIO()
    export_to_excel(events,{'month':10,'year':2026,'snapshot':[source],
                           'ai_settings':{'employee_registry':staff}},output)
    summary=read_workbook_summary(output.getvalue(),'synthetic.xlsx')
    assert {p['name'] for p in summary['people'] if p['classification']=='official'}=={
        'Nguyễn Lan Demo','Phạm Tường Demo','Lê Gia Demo','Trần Nghĩa Demo'}
    idle=next(p for p in summary['people'] if p['name']=='Trần Nghĩa Demo')
    assert idle['ot']==0 and idle['count']==0
    assert {p['name'] for p in summary['people'] if p['classification']=='contractor'}=={'Cẩm (CTV)'}
    assert summary['pending']==0
    assert sum(p['ot'] for p in summary['people'] if p['classification']=='official')==510
    assert sum(p['ot'] for p in summary['people'] if p['classification']=='contractor')==30


def test_one_unparseable_coworker_does_not_block_verified_staff_or_inflate_duplicate_ot():
    staff={'employees':[{'id':'DEMO','full_name':'Nguyễn Lan Demo','active':True,'aliases':[]}]}
    body='Team Demo: 20/10\nLan Demo OT 3h\nNgười Mẫu OT chưa rõ thời lượng'
    source=msg('partial','Người báo hộ',body,'2026-10-21',77)
    raw=[row('partial','Nguyễn Lan Demo','2026-10-20','Tăng ca',60,
             needs_review=True,review_reason='AI chưa xác định được',identity_evidence=body)]
    raw.append(deepcopy(raw[0]))
    raw.append(row('partial','Người Mẫu','2026-10-20','Tăng ca',60,
                   needs_review=True,review_reason='Nguồn chưa ghi thời lượng'))
    events=finalize(raw,[source],10,2026,'synthetic',employee_registry=staff)
    active=[e for e in events if not e.get('is_excluded')]
    official=[e for e in active if e['classification']=='official']
    assert len(official)==1 and official[0]['ot_minutes']==180
    assert official[0]['review_state']=='valid'
    unknown=next(e for e in active if e['employee_name']=='Người Mẫu')
    assert unknown['review_state']=='pending' and unknown['needs_review']


def test_malformed_duration_keeps_literal_worker_pending_but_not_an_invented_official():
    staff={'employees':[{'id':'LAN','full_name':'Nguyễn Lan Demo','active':True,'aliases':[]},
                        {'id':'NGHIA','full_name':'Trần Nghĩa Demo','active':True,'aliases':[]}]}
    body='Team Demo:\n19/10\nLan Demo OT 1h\nAn Demo (CTV) OT 1hxx'
    source=msg('typo','Người báo hộ',body,'2026-10-20',77)
    raw=[row('typo','Nguyễn Lan Demo','2026-10-19','Tăng ca',60),
         row('typo','Trần Nghĩa Demo','2026-10-19','Tăng ca',60,identity_evidence=body),
         row('typo','An Demo (CTV)','2026-10-19','Tăng ca',60,
             needs_review=True,review_reason='Thời lượng chưa rõ')]
    events=finalize(raw,[source],10,2026,'synthetic',employee_registry=staff)
    active=[e for e in events if not e.get('is_excluded')]
    assert {e['employee_name'] for e in active}=={'Nguyễn Lan Demo','An Demo (CTV)'}
    assert next(e for e in active if e['classification']=='official')['review_state']=='valid'
    assert next(e for e in active if e['classification']=='contractor')['review_state']=='pending'


def test_owner_confirmed_one_hh_is_one_hour_for_that_ctv_worker_only():
    staff={'employees':[{'id':'LAN','full_name':'Nguyễn Lan Demo','active':True,'aliases':[]}]}
    source=msg('confirmed','Người báo hộ','Team Demo:\n19/10\nLan Demo OT 1h\nAn Demo (CTV) OT 1hh',
               '2026-10-20',77)
    original=deepcopy(source)
    events=finalize([], [source],10,2026,'synthetic',employee_registry=staff)
    active=[e for e in events if not e.get('is_excluded')]
    assert {(e['employee_name'],e['classification'],e['ot_minutes']) for e in active}=={
        ('Nguyễn Lan Demo','official',60),('An Demo (CTV)','contractor',60)}
    assert all(e['review_state']=='valid' for e in active)
    assert source==original
