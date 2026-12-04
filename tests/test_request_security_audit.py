"""Adversarial requests use isolated repositories and synthetic credentials only."""
import re
from unittest.mock import Mock

import pytest

from cloud.app import create_app
from cloud.security import PASSWORD_HASHER
from src.adapters.chatwork_adapter import ChatworkAdapter, ChatworkAPIError
from src.app.server import create_app as create_local_app
from src.utils.request_security import token_matches
from tests.test_cloud_web import MemoryRepository


@pytest.fixture(scope='module')
def audit_config():
    return {
        'CHAMCONG_SESSION_SECRET': 'synthetic-security-audit-secret-1234567890',
        'CHAMCONG_ADMIN_PASSWORD_HASH': PASSWORD_HASHER.hash('synthetic-password'),
        'CHAMCONG_ALLOWED_HOSTS': 'localhost', 'CHAMCONG_INSECURE_LOCAL': '1',
        'CRON_SECRET': 'synthetic-cron-secret-12345678901234567890',
    }


@pytest.fixture
def cloud_client(audit_config):
    return create_app(repository=MemoryRepository(), config=audit_config).test_client()


@pytest.mark.parametrize('provided', [None, 123, b'token', '', '\u00e9', 'x' * 5000])
def test_malformed_tokens_fail_closed(provided):
    assert not token_matches(provided, 'token')
    assert not token_matches('token', provided)
    assert token_matches('token', 'token')


@pytest.mark.parametrize('token', ['\u00e9', 'x' * 5000])
def test_bad_csrf_does_not_crash_or_revoke_valid_session(cloud_client, token):
    login = cloud_client.post('/login', json={'password': 'synthetic-password'})
    csrf = login.json['data']['csrf_token']
    assert cloud_client.post('/logout', headers={'X-CSRF-Token': token}).status_code == 403
    assert cloud_client.get('/').status_code == 200
    assert cloud_client.post('/logout', headers={'X-CSRF-Token': csrf}).status_code == 200


@pytest.mark.parametrize('site', ['cross-site', 'same-site'])
@pytest.mark.parametrize('route', ['/login', '/api/auth/recover'])
def test_browser_cross_site_auth_writes_rejected_before_repository(cloud_client, site, route):
    repo = cloud_client.application.extensions['repository']
    response = cloud_client.post(route, json={'password': 'synthetic-password'},
        headers={'Origin': 'http://localhost', 'Sec-Fetch-Site': site})
    assert response.status_code == 403
    assert not repo.attempts and not repo.auth_sessions


@pytest.mark.parametrize('site', ['cross-site', 'same-site'])
def test_cross_site_write_rejected_even_with_valid_csrf(cloud_client, site):
    login = cloud_client.post('/login', json={'password': 'synthetic-password'},
                              headers={'Sec-Fetch-Site': 'same-origin'})
    headers = {'X-CSRF-Token': login.json['data']['csrf_token'],
               'Origin': 'http://localhost', 'Sec-Fetch-Site': site}
    assert cloud_client.post('/logout', headers=headers).status_code == 403
    assert cloud_client.get('/').status_code == 200
    headers['Sec-Fetch-Site'] = 'same-origin'
    assert cloud_client.post('/logout', headers=headers).status_code == 200


def test_malformed_cron_authorization_never_enters_sync(cloud_client):
    repo = cloud_client.application.extensions['repository']
    assert cloud_client.get('/api/cron/sync', headers={'Authorization': 'Bearer \u00e9'}).status_code == 401
    assert cloud_client.get('/api/cron/sync', headers={
        'Host': 'untrusted.example', 'Authorization': 'Bearer \u00e9'}).status_code == 403
    assert not repo.events


def test_cookie_flag_without_server_session_cannot_open_workspace(cloud_client):
    with cloud_client.session_transaction() as session:
        session['authenticated'] = True
        session['auth_token'] = 'synthetic-unregistered-token'
        session['csrf'] = 'synthetic-token'
    assert cloud_client.get('/workspace-assets/cloud.js').status_code == 401
    assert cloud_client.get('/api/config').status_code == 401


def test_forged_cookie_cannot_open_workspace(cloud_client):
    cloud_client.set_cookie('session', 'forged-session-cookie')
    assert cloud_client.get('/workspace-assets/cloud.js').status_code == 401
    assert cloud_client.get('/api/config').status_code == 401


def test_local_bad_csrf_and_cross_site_writes_do_not_touch_settings(tmp_path):
    app = create_local_app(str(tmp_path))
    client = app.test_client()
    html = client.get('/').get_data(as_text=True)
    token = re.search(r'name="csrf-token" content="([^"]+)"', html)[1]
    settings = app.extensions['services']['config']
    for headers in ({'X-CSRF-Token': '\u00e9'},
                    {'X-CSRF-Token': 'x' * 5000},
                    {'X-CSRF-Token': token, 'Sec-Fetch-Site': 'cross-site'},
                    {'X-CSRF-Token': token, 'Sec-Fetch-Site': 'same-site'}):
        response = client.post('/api/config/chatwork', json={'api_key': 'synthetic-key'}, headers=headers)
        assert response.status_code == 403
        assert not settings.get('chatwork_api_key')
    # A failed request must not retain the operation lock or break subsequent requests.
    assert client.post('/api/nonexistent', headers={
        'X-CSRF-Token': token, 'Sec-Fetch-Site': 'same-origin'}).status_code == 404
    assert client.get('/').status_code == 200


def test_chatwork_does_not_forward_api_token_through_redirect():
    adapter = ChatworkAdapter('synthetic-private-key')
    adapter.session.request = Mock(return_value=Mock(
        status_code=302, headers={'Location': 'https://untrusted.example/collect'}))
    with pytest.raises(ChatworkAPIError) as error:
        adapter.get_rooms()
    assert error.value.status_code == 302
    adapter.session.request.assert_called_once()
    call = adapter.session.request.call_args.kwargs
    assert call['allow_redirects'] is False
    assert call['url'] == 'https://api.chatwork.com/v2/rooms'
