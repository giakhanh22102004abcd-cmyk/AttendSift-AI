"""One-use owner recovery, session revocation and environment bootstrap behavior."""
import hashlib
import pytest
from cloud.app import create_app
from cloud.security import PASSWORD_HASHER
from cloud.recovery import PASSWORD_KEY, bootstrap_digest, code_digest, current_password_hash
from tests.test_cloud_connections import SettingsRepository

CODE='0123456789abcdef'*3
NEW_PASSWORD='synthetic-new-password-123'


class RecoveryRepository(SettingsRepository):
    def recover_admin_password(self,digest,encoded,bootstrap):
        key='used_recovery:'+digest
        if self.get_setting(key):return False
        self.set_setting(key,True)
        self.set_setting(PASSWORD_KEY,{'password_hash':encoded,'bootstrap_digest':bootstrap})
        self.auth_sessions.clear()
        return True


@pytest.fixture
def recovery_app():
    repo=RecoveryRepository()
    config={'CHAMCONG_SESSION_SECRET':'synthetic-recovery-session-secret-123456789',
            'CHAMCONG_ADMIN_PASSWORD_HASH':PASSWORD_HASHER.hash('synthetic-old-password'),
            'CHAMCONG_ALLOWED_HOSTS':'localhost,127.0.0.1','CHAMCONG_INSECURE_LOCAL':'1',
            'CHAMCONG_RECOVERY_CODE_SHA256':hashlib.sha256(CODE.encode()).hexdigest()}
    return create_app(repository=repo,config=config),repo,config


def reset(client,**overrides):
    return client.post('/api/auth/recover',json={'code':CODE,'password':NEW_PASSWORD,
                       'confirm_password':NEW_PASSWORD,**overrides})


def test_recovery_replaces_password_once_and_revokes_existing_sessions(recovery_app):
    app,repo,_=recovery_app
    old=app.test_client()
    assert old.post('/login',json={'password':'synthetic-old-password'}).status_code==200
    client=app.test_client()
    assert reset(client).status_code==200
    assert old.get('/api/config').status_code==401
    assert reset(client).status_code==400
    assert client.post('/login',json={'password':'synthetic-old-password'}).status_code==401
    assert client.post('/login',json={'password':NEW_PASSWORD}).status_code==200
    assert CODE not in str(repo.settings)
    assert NEW_PASSWORD not in str(repo.settings)


@pytest.mark.parametrize('overrides',[{'code':'invalid'},{'password':'short','confirm_password':'short'},
                                    {'confirm_password':'synthetic-mismatch'}])
def test_invalid_input_does_not_consume_code(recovery_app,overrides):
    app,repo,_=recovery_app
    assert reset(app.test_client(),**overrides).status_code==400
    assert not repo.get_setting('used_recovery:'+hashlib.sha256(CODE.encode()).hexdigest())
    assert reset(app.test_client()).status_code==200


def test_recovery_origin_host_and_rate_limit(recovery_app):
    app,_,_=recovery_app;client=app.test_client()
    data={'code':CODE,'password':NEW_PASSWORD,'confirm_password':NEW_PASSWORD}
    assert client.post('/api/auth/recover',json=data,headers={'Origin':'https://untrusted.example'}).status_code==403
    assert client.post('/api/auth/recover',json=data,headers={'Host':'untrusted.example'}).status_code==403
    for _ in range(5):assert reset(client,code='invalid').status_code==400
    result=reset(client)
    assert result.status_code==429 and result.headers['Retry-After']=='900'


def test_recovery_disabled_without_owner_configuration(recovery_app):
    _,repo,config=recovery_app
    config.pop('CHAMCONG_RECOVERY_CODE_SHA256')
    client=create_app(repository=repo,config=config).test_client()
    assert reset(client).status_code==503
    assert 'data-recovery-enabled="false"' in client.get('/login').get_data(as_text=True)


def test_environment_password_rotation_overrides_saved_reset(recovery_app):
    app,repo,config=recovery_app
    assert reset(app.test_client()).status_code==200
    replacement=PASSWORD_HASHER.hash('synthetic-replacement-password')
    assert current_password_hash(repo,replacement)==replacement
    assert current_password_hash(repo,config['CHAMCONG_ADMIN_PASSWORD_HASH'])!=config['CHAMCONG_ADMIN_PASSWORD_HASH']


def test_formatted_codes_and_login_reset_race(recovery_app):
    app,repo,config=recovery_app
    assert code_digest('-'.join(CODE[i:i+8] for i in range(0,len(CODE),8)))==code_digest(CODE)
    create=repo.create_auth_session
    def racing_create(*args):
        repo.recover_admin_password(code_digest(CODE),PASSWORD_HASHER.hash(NEW_PASSWORD),bootstrap_digest(config['CHAMCONG_ADMIN_PASSWORD_HASH']))
        create(*args)
    repo.create_auth_session=racing_create
    assert app.test_client().post('/login',json={'password':'synthetic-old-password'}).status_code==401
    assert not repo.auth_sessions
