"""Resolve complete reordered profile names, preserving collisions and evidence checks."""
import pytest
from io import BytesIO
import openpyxl

from cloud.app import finalize
from src.services.personnel_policy import candidates, classify
from src.utils.excel_export import export_to_excel


def person(identity='DEMO-1',name='Lê Thị Mai Bình',account=''):
    return dict(id=identity,full_name=name,aliases=[],active=True,chatwork_account_id=account)


def event(name):
    return dict(employee_name=name,person_id='SRC-DEMO',identity_evidence=name,
                source_message_ids=['DEMO-M1'],event_type='Đi trễ',event_date='2026-10-05',
                needs_review=False)


def source(sender,account='101'):
    return [dict(message_id='DEMO-M1',name=sender,account_id=account,
                 body='Em xin phép đi trễ 30 phút không làm bù.',
                 send_time='2026-10-05T08:00:00+07:00')]


def test_complete_unaccented_rotated_name_is_official_not_contractor():
    staff=person()
    row=event('Binh Le Thi Mai')
    assert classify(row,{'employees':[staff]},source('Binh Le Thi Mai'))=='official'
    assert row['employee_name']=='Lê Thị Mai Bình'
    assert row['person_id']==staff['id']
    assert row['employee_match_verified'] is True
    assert row['needs_review'] is False


@pytest.mark.parametrize('query',['Binh Thi Le Mai','Binh Le Mai','Binh Mai','Bình Lê Thị Mãi'])
def test_reordered_full_names_do_not_enable_fuzzy_or_wrong_tone_matching(query):
    assert candidates(query,[person()])==[]


def test_rotated_unaccented_name_keeps_tone_collisions_unresolved():
    staff=[person(),person('DEMO-2','Lê Thị Mai Bính')]
    assert len(candidates('Binh Le Thi Mai',staff))==2
    row=event('Binh Le Thi Mai')
    assert classify(row,{'employees':staff},source('Binh Le Thi Mai'))=='unresolved'


def test_rotated_name_cannot_override_registered_account_conflict():
    staff=person(account='222')
    row=event('Binh Le Thi Mai')
    assert classify(row,{'employees':[staff]},source('Binh Le Thi Mai','101'))=='official'
    assert row['needs_review'] is True
    assert row['employee_match_verified'] is False


def test_two_word_profile_reversal_is_not_a_full_name_match():
    assert candidates('Demo Lan',[person(name='Lan Demo')])==[]


def test_complete_cloud_pipeline_exports_rotated_name_as_official_and_keeps_idle_staff():
    roster={'initialized':True,'revision':1,'employees':[
        person(),person('DEMO-2','Người Demo không phát sinh')]}
    messages=source('Binh Le Thi Mai')
    messages[0]['body']='Team Demo: ngày 5/10\nBinh Le Thi Mai OT 1h'
    events=finalize([],messages,10,2026,'DEMO-SESSION',employee_registry=roster)
    active=[e for e in events if not e.get('is_excluded') and not e.get('source_only')]
    assert len(active)==1
    assert active[0]['classification']=='official'
    assert active[0]['employee_name']=='Lê Thị Mai Bình'
    assert not active[0]['validation_errors']
    assert not active[0].get('needs_review')
    output=BytesIO()
    export_to_excel(events,dict(month=10,year=2026,snapshot=messages,
                               ai_settings={'employee_registry':roster}),output)
    wb=openpyxl.load_workbook(BytesIO(output.getvalue()),data_only=True)
    try:
        summary=wb['3_TONG_KET']
        totals={summary.cell(r,1).value:summary.cell(r,9).value for r in range(5,summary.max_row+1)}
        assert totals=={'Lê Thị Mai Bình':60,'Người Demo không phát sinh':0}
        assert wb['2_CHAM_CONG']['D5'].value=='Lê Thị Mai Bình'
        assert wb['5_CTV']['H5'].value is None
    finally:
        wb.close()
