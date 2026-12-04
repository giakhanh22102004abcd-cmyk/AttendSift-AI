from copy import deepcopy
from pathlib import Path

from src.app.presentation import event_view, demo_dashboard
from src.utils.excel_export import needs_excel_review
from tests.test_cloud_dashboard import dashboard_app


def test_review_decisions_come_from_server_without_exposing_private_payload():
    for changes in ({}, {'review_state': 'confirmed', 'needs_review': True},
                    {'review_state': 'confirmed', 'validation_errors': ['invalid']},
                    {'display': {'pending': False}, 'validation_errors': ['invalid']},
                    {'classification': 'unresolved'}, {'is_excluded': True}):
        row = dict(classification='official', review_state='valid',
                   employee_name='Demo', ai_raw_output={'secret': 'private-model-output'},
                   payload='private-saved-payload', _literal_claim_name='private-alias',
                   source_person_id='private-id', identity_match_basis='private-resolution')
        row.update(changes)
        original = deepcopy(row)
        view = event_view(row)
        assert view['display']['pending'] == needs_excel_review(row)
        assert all(field not in view for field in ('ai_raw_output', 'payload', '_literal_claim_name',
                                                   'source_person_id', 'identity_match_basis'))
        assert row == original


def test_cloud_session_serializes_safe_results_and_demo_is_authenticated():
    app, repo = dashboard_app()
    client = app.test_client()
    assert client.get('/api/dashboard/demo').status_code == 401
    client.post('/login', json={'password': 'synthetic-password'})
    demo = client.get('/api/dashboard/demo?tick=1').json['data']
    assert len(demo['rows']) == 87 and demo['sync']['message_count'] == 1249
    assert all('display' in row for row in demo['rows'])
    original = repo.session
    repo.session = lambda sid: {**original(sid), 'results': [dict(employee_name='Demo', classification='official',
        review_state='pending', ai_raw_output='private', payload='private', _literal_claim_name='private')]}
    row = client.get('/api/sessions/demo').json['data']['results'][0]
    assert row['display']['pending']
    assert 'ai_raw_output' not in row and 'payload' not in row and '_literal_claim_name' not in row


def test_attendance_review_and_demo_projection_are_absent_from_browser_scripts():
    root = Path(__file__).resolve().parents[1]
    for folder in ('static', 'cloud/static', 'cloud/assets'):
        people = (root / folder / 'people-summary.js').read_text(encoding='utf-8')
        dashboard = (root / folder / 'dashboard.js').read_text(encoding='utf-8')
        assert 'heldForReview' not in people and 'function project(' not in people
        assert 'function demoData(' not in dashboard
        assert "r.review_state === 'pending' ||" not in dashboard


def test_demo_totals_never_include_pending_rows():
    value = demo_dashboard(0)
    assert len(value['people_summary']['people']) + value['people_summary']['pending'] == len(value['rows'])
    assert sum(p['ot'] for p in value['people_summary']['people']) == sum(
        row['ot_minutes'] for row in value['rows'] if not row['display']['pending'])
