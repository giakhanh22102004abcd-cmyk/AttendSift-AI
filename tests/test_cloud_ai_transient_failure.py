import pytest
from src.adapters.ai_adapters import AIHTTPError, AIResponseError
from tests.test_personnel_cloud_flow import FakeRepo, EmptyAI, make_app, login


@pytest.mark.parametrize('error,retryable',[
    (AIHTTPError(503),True),(AIHTTPError(502),True),(AIHTTPError(504),True),
    (AIResponseError('timeout'),True),(AIResponseError('connection'),True),
    (AIHTTPError(429),False),(AIHTTPError(401),False),
    (AIResponseError('json'),False)])
def test_only_transient_ai_errors_are_retryable_and_progress_is_preserved(monkeypatch,error,retryable):
    repo=FakeRepo()
    client=make_app(repo).test_client()
    headers=login(client)
    client.post('/api/employees/import',json={'employees':['Lan Demo']},headers=headers)
    response=client.post('/api/sessions',json={'month':10,'year':2026,'accept_risk':True},headers=headers)
    sid=response.json['data']['session_id']
    previous={**repo.records[sid]['snapshot'][0],'message_id':'completed-before-error'}
    repo.records[sid]['snapshot'].insert(0,previous)
    repo.records[sid]['completed']=['completed-before-error']
    def fail(*args,**kwargs):
        raise error
    monkeypatch.setattr(EmptyAI,'analyze_attendance',fail)
    failed=client.post(f'/api/sessions/{sid}/analyze',json={},headers=headers)
    assert failed.status_code==502
    assert failed.json['retryable'] is retryable
    assert repo.records[sid]['completed']==['completed-before-error']
    assert repo.records[sid]['raw_events']==[]
    monkeypatch.setattr(EmptyAI,'analyze_attendance',lambda *args,**kwargs:[])
    resumed=client.post(f'/api/sessions/{sid}/analyze',json={},headers=headers)
    assert resumed.status_code==200 and resumed.json['data']['remaining']==0
    assert repo.records[sid]['completed']==['completed-before-error','demo-1']
