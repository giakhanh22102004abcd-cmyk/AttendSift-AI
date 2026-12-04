"""Prevent internal state and accidental server files from reaching browsers."""
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import Mock

import pytest

from cloud.asset_policy import PUBLIC_LOGIN_ASSETS, WORKSPACE_ASSETS, PUBLISHED_ASSETS, validate_delivery
from src.app.presentation import event_view
from tests.test_cloud_dashboard import dashboard_app
from tools import build_public_assets

MARKER = 'synthetic-internal-algorithm-not-for-browser'


def logged_in():
    app, repo = dashboard_app()
    client = app.test_client()
    assert client.post('/login', json={'password': 'synthetic-password'}).status_code == 200
    return app, repo, client


def test_new_unknown_internal_event_fields_are_private_by_default():
    event = dict(employee_name='Demo', classification='official', review_state='valid',
        arbitrary_new_policy=MARKER, confidence=.99, identity_match_basis=MARKER,
        identity_evidence={'private': MARKER}, reason='Visible reason',
        validation_errors=[{'raw_provider_data': MARKER}, 'Check date'],
        source_message_ids=['message-1', {'private': MARKER}])
    original = deepcopy(event)
    view = event_view(event)
    assert MARKER not in str(view)
    assert 'confidence' not in view and 'arbitrary_new_policy' not in view
    assert view['reason'] == 'Visible reason'
    assert view['validation_errors'] == ['Check date']
    assert view['source_message_ids'] == ['message-1']
    assert event == original


def test_session_response_exposes_only_review_inputs_not_provider_or_policy_state():
    _, repo, client = logged_in()
    stored = dict(session_id='demo', month=10, year=2026, status='review',
        raw_events=[MARKER], completed=['message-1'], internal_trace=MARKER,
        snapshot=[dict(message_id='message-1', name='Demo', body='Visible source',
                       send_time='2026-10-01T10:00:00+07:00', ai_prompt=MARKER,
                       account_id=123, content_hash=MARKER, versions=[MARKER])],
        results=[dict(employee_name='Demo', classification='official', review_state='valid',
                      internal_rule_trace=MARKER, confidence=.99)],
        ai_settings=dict(provider='synthetic-provider', prompt=MARKER,
            employee_registry=dict(revision=1, algorithm=MARKER, employees=[
                dict(id='E-1', full_name='Demo', employee_code='D', active=True,
                     chatwork_account_id='123', aliases=[MARKER], internal_evidence=MARKER)])))
    original = deepcopy(stored)
    repo.session = lambda sid: stored
    response = client.get('/api/sessions/demo')
    assert response.status_code == 200
    data = response.json['data']
    assert MARKER not in response.get_data(as_text=True)
    assert 'completed' not in data and data['progress'] == {'completed': 1, 'total': 1}
    assert 'ai_settings' not in data and 'raw_events' not in data
    assert set(data['snapshot'][0]) == {'message_id','name','body','send_time'}
    person = data['employee_registry']['employees'][0]
    assert person['id'] == 'E-1' and person['chatwork_account_id'] == '123'
    assert 'aliases' not in person
    assert stored == original


def test_metadata_endpoints_do_not_serialize_new_repository_fields():
    _, repo, client = logged_in()
    old_get = repo.get_setting
    repo.get_setting = lambda key, default=None: ({'room_id': 'demo-room', 'room_name': 'Demo',
        'internal': MARKER} if key == 'room' else old_get(key, default))
    message = dict(message_id='m1', send_time='2026-10-01T10:00:00+07:00', name='Demo',
                   body='Visible source', raw_adapter_response=MARKER, account_id=123)
    repo.messages = lambda *args: [message]
    repo.sessions = lambda: [dict(session_id='demo', month=10, year=2026, status='ready',
                                 error_message=MARKER, raw_events=MARKER)]
    repo.history = lambda: [dict(kind='analyze', status='success', summary='Completed',
                                internal_payload=MARKER)]
    repo.dashboard_messages = lambda *args: (1, [message])
    repo.dashboard_history = lambda: dict(success_count=1, failed_count=0, sync_count=1,
        engine_trace=MARKER, recent_events=[dict(action_time=message['send_time'],
            action_type='analyze', status='success', internal_payload=MARKER)])
    for path in ('/api/config', '/api/messages?month=10&year=2026', '/api/sessions',
                 '/api/history', '/api/dashboard/state'):
        response = client.get(path)
        assert response.status_code == 200, path
        assert MARKER not in response.get_data(as_text=True), path
    assert client.get('/api/dashboard/state').json['data']['messages'] == [{'send_time': message['send_time']}]
    assert client.get('/api/messages?month=10&year=2026').json['data']['messages'][0]['body'] == 'Visible source'


@pytest.mark.parametrize('name', ['server.py', 'cloud.js.map', 'cloud.js.bak', '.env',
                                  'vendor/private.js', '../cloud/app.py', 'source/settings.json'])
def test_even_logged_in_users_cannot_request_unlisted_workspace_files(monkeypatch, name):
    app, _, client = logged_in()
    send = Mock(return_value=MARKER)
    monkeypatch.setattr('cloud.app.send_from_directory', send)
    assert client.get('/workspace-assets/' + name).status_code == 404
    send.assert_not_called()


def test_unlisted_public_file_is_denied_before_static_handler():
    app, _ = dashboard_app()
    send = Mock(return_value=MARKER)
    app.view_functions['static'] = send
    assert app.test_client().get('/static/server.py').status_code == 404
    send.assert_not_called()


def test_template_only_links_to_allowed_browser_assets_and_has_no_raw_json_editor():
    _, _, client = logged_in()
    html = client.get('/').get_data(as_text=True)
    assets = []
    class Parser(HTMLParser):
        def handle_starttag(self, tag, attrs):
            values = dict(attrs)
            url = values.get('src') if tag == 'script' else values.get('href') if tag == 'link' else None
            if url:
                assets.append(url)
    Parser().feed(html)
    assert assets and 'reviewJson' not in html and 'id="config"' not in html
    for url in assets:
        assert url.startswith('/workspace-assets/')
        assert url.split('?',1)[0].removeprefix('/workspace-assets/') in WORKSPACE_ASSETS
        assert client.get(url).status_code == 200


def test_build_never_copies_server_files_and_removes_stale_generated_files(tmp_path, monkeypatch):
    monkeypatch.setattr(build_public_assets, 'ROOT', tmp_path)
    source = tmp_path / 'cloud/static'
    for name in PUBLISHED_ASSETS:
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('/* fixture */', encoding='utf-8')
    (source / 'backend.py').write_text(MARKER, encoding='utf-8')
    target = tmp_path / 'cloud/assets'
    target.mkdir(parents=True)
    (target / 'old-backend.py').write_text(MARKER, encoding='utf-8')
    (target / 'stale.js').write_text(MARKER, encoding='utf-8')
    build_public_assets.build()
    assert {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()} == PUBLISHED_ASSETS
    public = tmp_path / 'public/static'
    assert {p.relative_to(public).as_posix() for p in public.rglob('*') if p.is_file()} == PUBLIC_LOGIN_ASSETS
    assert all(MARKER not in p.read_text(encoding='utf-8') for p in target.rglob('*') if p.is_file())
    (tmp_path / 'public/accidental-backend.py').write_text(MARKER, encoding='utf-8')
    with pytest.raises(ValueError, match='manifest mismatch'):
        validate_delivery(tmp_path)


def test_entire_vercel_public_directory_has_only_approved_login_files():
    validate_delivery(Path(__file__).resolve().parents[1])
