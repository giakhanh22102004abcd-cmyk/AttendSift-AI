"""Synthetic TOTP, replay prevention, policy changes and recovery boundaries."""
import base64
from types import SimpleNamespace

import pyotp
import pytest

from cloud.app import create_app
from cloud.mfa import configured_secret, matching_step, secret_digest
from cloud.recovery import PASSWORD_KEY, bootstrap_digest
from cloud.security import PASSWORD_HASHER
from tests.test_password_recovery import RecoveryRepository, CODE, NEW_PASSWORD, reset

SECRET = base64.b32encode(b'12345678901234567890').decode('ascii')  # RFC test key only
NOW = 1234567890


@pytest.fixture(scope='module')
def config():
    import hashlib
    return {
        'CHAMCONG_SESSION_SECRET': 'synthetic-mfa-session-secret-123456789012345',
        'CHAMCONG_ADMIN_PASSWORD_HASH': PASSWORD_HASHER.hash('synthetic-password'),
        'CHAMCONG_ALLOWED_HOSTS': 'localhost,127.0.0.1', 'CHAMCONG_INSECURE_LOCAL': '1',
        'CHAMCONG_TOTP_SECRET': SECRET, 'CHAMCONG_REQUIRE_MFA': '1',
        'CHAMCONG_RECOVERY_CODE_SHA256': hashlib.sha256(CODE.encode()).hexdigest(),
    }


@pytest.fixture
def setup(config, monkeypatch):
    monkeypatch.setattr('cloud.mfa.time', SimpleNamespace(time=lambda: NOW))
    repo = RecoveryRepository()
    app = create_app(repository=repo, config=config)
    return app, repo, app.test_client()


def login(client, **overrides):
    return client.post('/login', json={'password': 'synthetic-password',
        'otp_code': pyotp.TOTP(SECRET).at(NOW), **overrides})


def test_rfc6238_sha1_vector_and_expiry():
    assert matching_step(SECRET, '287082', now=59) == 1
    assert matching_step(SECRET, '287082', now=151) is None


@pytest.mark.parametrize('code', [None, 123456, [], {}, '', '12345', '1234567',
                                '\uff11\uff12\uff13\uff14\uff15\uff16', '\u00e9' * 6,
                                ' 123456', '1' * 5000])
def test_bad_code_is_unauthorized_without_session_or_replay_claim(setup, code):
    _, repo, client = setup
    assert login(client, otp_code=code).status_code == 401
    assert not repo.auth_sessions and not repo.totp_steps


@pytest.mark.parametrize('secret', ['short', SECRET.lower(), ' ' * 32, 'A' * 33, 'A' * 129])
def test_bad_secret_configuration_fails_closed(config, secret):
    with pytest.raises(RuntimeError, match='TOTP_SECRET'):
        create_app(repository=RecoveryRepository(), config={**config, 'CHAMCONG_TOTP_SECRET': secret})


def test_required_mfa_cannot_silently_disable_when_secret_missing(config):
    with pytest.raises(RuntimeError, match='TOTP_SECRET'):
        create_app(repository=RecoveryRepository(), config={**config, 'CHAMCONG_TOTP_SECRET': ''})
    with pytest.raises(RuntimeError, match='REQUIRE_MFA'):
        configured_secret({'CHAMCONG_REQUIRE_MFA': 'yes'})
    assert configured_secret({'CHAMCONG_TOTP_SECRET': SECRET}) == SECRET


def test_password_alone_cannot_create_session(setup):
    _, repo, client = setup
    assert client.post('/login', json={'password': 'synthetic-password'}).status_code == 401
    assert not repo.auth_sessions
    assert client.get('/workspace-assets/cloud.js').status_code == 401


def test_wrong_password_does_not_consume_phone_code_and_errors_are_generic(setup):
    _, repo, client = setup
    wrong = login(client, password='synthetic-wrong-password')
    expired = login(client, otp_code=pyotp.TOTP(SECRET).at(NOW - 120))
    assert wrong.status_code == expired.status_code == 401
    assert wrong.json['error'] == expired.json['error']
    assert not repo.totp_steps
    assert login(client).status_code == 200


def test_login_issues_session_only_after_both_factors_and_keeps_secrets_private(setup):
    _, repo, client = setup
    response = login(client)
    assert response.status_code == 200
    assert client.get('/').status_code == 200
    assert client.get('/workspace-assets/cloud.js').status_code == 200
    assert repo.totp_steps == {secret_digest(SECRET): NOW // 30}
    with client.session_transaction() as session:
        assert session.get('auth_policy')
        serialized = str(dict(session))
    for value in (serialized, response.get_data(as_text=True), str(repo.settings), str(repo.events)):
        assert SECRET not in value
        assert pyotp.TOTP(SECRET).at(NOW) not in value
    page = client.get('/login').get_data(as_text=True)
    assert 'id="otpCode"' in page and SECRET not in page


def test_code_cannot_be_reused_across_app_workers(setup, config):
    app, repo, first = setup
    assert login(first).status_code == 200
    second = create_app(repository=repo, config=config).test_client()
    assert login(second).status_code == 401
    assert second.get('/api/config').status_code == 401
    assert first.get('/').status_code == 200
    # A denied relogin does not destroy the already authenticated session.
    assert login(first).status_code == 401
    assert first.get('/').status_code == 200


def test_clock_window_is_bounded_and_used_older_steps_are_rejected(setup):
    app, _, _ = setup
    for offset, expected in ((-2, 401), (-1, 200), (0, 200), (-1, 401), (1, 200), (0, 401), (2, 401)):
        code = pyotp.TOTP(SECRET).at(NOW + offset * 30)
        assert login(app.test_client(), otp_code=code).status_code == expected


def test_rate_limit_also_bounds_mfa_guesses(setup):
    _, repo, client = setup
    for _ in range(10):
        assert login(client, otp_code='not-a-code').status_code == 401
    response = login(client)
    assert response.status_code == 429 and response.headers['Retry-After'] == '900'
    assert not repo.auth_sessions and not repo.totp_steps


def test_replay_storage_failure_never_creates_session_or_leaks_secret(setup, caplog):
    _, repo, client = setup
    def unavailable(*args):
        raise RuntimeError('private-replay-store-detail-' + SECRET)
    repo.claim_totp_step = unavailable
    response = login(client)
    assert response.status_code == 500
    assert not repo.auth_sessions
    assert SECRET not in response.get_data(as_text=True) + caplog.text + str(repo.events)


@pytest.mark.parametrize('change', ['enable', 'rotate', 'disable'])
def test_changed_mfa_policy_revokes_old_copied_cookie(config, monkeypatch, change):
    monkeypatch.setattr('cloud.mfa.time', SimpleNamespace(time=lambda: NOW))
    repo = RecoveryRepository()
    before = {**config}
    after = {**config}
    if change == 'enable':
        before.update(CHAMCONG_TOTP_SECRET='', CHAMCONG_REQUIRE_MFA='0')
    elif change == 'rotate':
        after['CHAMCONG_TOTP_SECRET'] = base64.b32encode(b'09876543210987654321').decode()
    else:
        after.update(CHAMCONG_TOTP_SECRET='', CHAMCONG_REQUIRE_MFA='0')
    first = create_app(repository=repo, config=before).test_client()
    assert login(first).status_code == 200
    cookie = first.get_cookie('session').value
    second = create_app(repository=repo, config=after).test_client()
    second.set_cookie('session', cookie)
    assert second.get('/api/config').status_code == 401
    assert not repo.auth_sessions
    assert second.get('/workspace-assets/cloud.js').status_code == 401


@pytest.mark.parametrize('change', ['environment', 'saved_override'])
def test_password_policy_change_invalidates_existing_cookie(setup, config, change):
    _, repo, client = setup
    assert login(client).status_code == 200
    cookie = client.get_cookie('session').value
    changed_hash = PASSWORD_HASHER.hash(NEW_PASSWORD)
    after = {**config}
    if change == 'environment':
        after['CHAMCONG_ADMIN_PASSWORD_HASH'] = changed_hash
    else:
        repo.set_setting(PASSWORD_KEY, {'password_hash': changed_hash,
            'bootstrap_digest': bootstrap_digest(config['CHAMCONG_ADMIN_PASSWORD_HASH'])})
    other = create_app(repository=repo, config=after).test_client()
    other.set_cookie('session', cookie)
    assert other.get('/api/config').status_code == 401
    assert not repo.auth_sessions


def test_password_recovery_does_not_bypass_or_disable_mfa(setup):
    _, _, client = setup
    assert reset(client).status_code == 200
    assert client.post('/login', json={'password': NEW_PASSWORD}).status_code == 401
    assert client.get('/api/config').status_code == 401
    assert login(client, password=NEW_PASSWORD).status_code == 200


def test_non_mfa_configuration_preserves_password_login(config):
    app = create_app(repository=RecoveryRepository(), config={
        **config, 'CHAMCONG_TOTP_SECRET': '', 'CHAMCONG_REQUIRE_MFA': '0'})
    client = app.test_client()
    assert 'id="otpCode"' not in client.get('/login').get_data(as_text=True)
    assert client.post('/login', json={'password': 'synthetic-password'}).status_code == 200


def test_setup_tool_refuses_noninteractive_secret_generation(monkeypatch):
    from tools import setup_mfa
    monkeypatch.setattr(setup_mfa.sys.stdin, 'isatty', lambda: False)
    def forbid_generation(*args, **kwargs):
        pytest.fail('A noninteractive invocation must never generate an MFA secret')
    monkeypatch.setattr(pyotp, 'random_base32', forbid_generation)
    with pytest.raises(SystemExit, match='No MFA secret was generated'):
        setup_mfa.main()


def test_setup_tool_verifies_phone_before_printing_activation(monkeypatch, capsys):
    from tools import setup_mfa
    monkeypatch.setattr(setup_mfa.sys.stdin, 'isatty', lambda: True)
    monkeypatch.setattr(setup_mfa.sys.stdout, 'isatty', lambda: True)
    monkeypatch.setattr(pyotp, 'random_base32', lambda: SECRET)
    monkeypatch.setattr('cloud.mfa.time', SimpleNamespace(time=lambda: NOW))
    monkeypatch.setattr(setup_mfa, 'getpass', lambda prompt: 'bad-code')
    with pytest.raises(SystemExit, match='Pairing was not verified'):
        setup_mfa.main()
    assert 'CHAMCONG_TOTP_SECRET=' not in capsys.readouterr().out
    monkeypatch.setattr(setup_mfa, 'getpass', lambda prompt: pyotp.TOTP(SECRET).at(NOW))
    setup_mfa.main()
    assert 'CHAMCONG_REQUIRE_MFA=1' in capsys.readouterr().out
