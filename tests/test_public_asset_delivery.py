from pathlib import Path
import pytest

from tools.build_public_assets import compact, PUBLIC_LOGIN_ASSETS
from tests.test_cloud_dashboard import dashboard_app

ROOT = Path(__file__).resolve().parents[1]


def test_browser_receives_compact_assets_and_no_backend_or_source_map():
    app, _ = dashboard_app()
    client = app.test_client()
    assert client.get('/workspace-assets/cloud.js').status_code == 401
    assert client.post('/login', json={'password': 'synthetic-password'}).status_code == 200
    response = client.get('/workspace-assets/cloud.js')
    source = (ROOT / 'cloud/static/cloud.js').read_text(encoding='utf-8')
    assert response.status_code == 200
    assert response.data == (ROOT / 'cloud/assets/cloud.js').read_bytes()
    assert response.get_data(as_text=True).replace('\r\n', '\n') == compact('cloud.js', source)
    assert len(response.data) < len(source.encode('utf-8'))
    for path in ('cloud.js.map', 'src/services/personnel_policy.py', '../cloud/app.py', '.env'):
        assert client.get('/static/' + path).status_code == 404
        assert client.get('/workspace-assets/' + path).status_code == 404


def test_only_login_assets_are_public_and_static_host_cannot_bypass_login():
    files = {p.relative_to(ROOT / 'public/static').as_posix()
             for p in (ROOT / 'public/static').rglob('*') if p.is_file()}
    assert files == PUBLIC_LOGIN_ASSETS
    app, _ = dashboard_app()
    client = app.test_client()
    for name in PUBLIC_LOGIN_ASSETS:
        assert client.get('/static/' + name).status_code == 200
    for name in ('cloud.js', 'dashboard.js', 'employees.js', 'desktop-workspace.css'):
        assert client.get('/static/' + name).status_code == 404
        assert client.get('/workspace-assets/' + name).status_code == 401
    login = client.post('/login', json={'password': 'synthetic-password'}).json['data']
    response = client.get('/workspace-assets/cloud.js')
    assert response.status_code == 200
    assert 'no-store' in response.headers['Cache-Control'] and 'private' in response.headers['Cache-Control']
    assert 'Cookie' in response.headers['Vary']
    assert client.post('/logout', headers={'X-CSRF-Token': login['csrf_token']}).status_code == 200
    assert client.get('/workspace-assets/cloud.js').status_code == 401


def test_protected_assets_expire_with_server_session():
    app, repo = dashboard_app()
    client = app.test_client()
    client.post('/login', json={'password': 'synthetic-password'})
    repo.now += 901
    assert client.get('/workspace-assets/cloud.js').status_code == 401
    assert client.get('/static/login.js').status_code == 200


def test_every_business_api_requires_a_real_session():
    app, _ = dashboard_app()
    client = app.test_client()
    public = {'/api/auth/recover', '/api/cron/sync'}
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith('/api/') or rule.rule in public:
            continue
        import re
        url = re.sub(r'<[^>]+>', 'synthetic-id', rule.rule)
        method = next(m for m in ('GET', 'POST', 'DELETE', 'PUT', 'PATCH') if m in rule.methods)
        assert client.open(url, method=method).status_code == 401, (method, url)


def test_no_source_maps_or_debug_annotations_published():
    assert not list((ROOT / 'public').rglob('*.map'))
    for path in (ROOT / 'public/static').rglob('*'):
        if path.suffix in {'.js', '.css'}:
            text = path.read_text(encoding='utf-8')
            assert 'sourceMappingURL=' not in text
            assert 'sourceURL=' not in text


def test_build_rejects_accidental_source_maps():
    with pytest.raises(ValueError):
        compact('example.js', 'const x=1;\n//# sourceMappingURL=example.js.map')
