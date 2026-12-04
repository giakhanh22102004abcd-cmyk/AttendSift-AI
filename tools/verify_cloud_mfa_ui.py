"""Real browser login with synthetic MFA credentials; no production requests."""
from pathlib import Path
import json
import sys
import threading
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pyotp
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from cloud import mfa
from cloud.app import create_app
from cloud.security import PASSWORD_HASHER
from tests.test_cloud_dashboard import DashboardRepository
from tests.test_cloud_mfa import SECRET, NOW


def main():
    original_clock = mfa.time
    mfa.time = SimpleNamespace(time=lambda: NOW)
    app = create_app(repository=DashboardRepository(), config={
        'CHAMCONG_SESSION_SECRET': 'synthetic-mfa-browser-session-secret-123456789',
        'CHAMCONG_ADMIN_PASSWORD_HASH': PASSWORD_HASHER.hash('synthetic-password'),
        'CHAMCONG_ALLOWED_HOSTS': '127.0.0.1', 'CHAMCONG_INSECURE_LOCAL': '1',
        'CHAMCONG_TOTP_SECRET': SECRET, 'CHAMCONG_REQUIRE_MFA': '1',
    })
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    output = ROOT / 'artifacts/cloud-mfa'
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='msedge', headless=True)
            context = browser.new_context()
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(base + '/login', wait_until='networkidle')
            assert SECRET not in page.content()
            for width in (320, 390, 768, 1440):
                page.set_viewport_size({'width': width, 'height': 1000})
                assert page.locator('#otpCode').is_visible()
                assert not page.evaluate('document.documentElement.scrollWidth > innerWidth'), width
            page.locator('#password').fill('synthetic-password')
            page.locator('#loginButton').click()
            assert page.locator('#otpCode').evaluate('(input) => !input.checkValidity()')
            assert page.url.endswith('/login')
            page.locator('#otpCode').fill(pyotp.TOTP(SECRET).at(NOW - 120))
            page.locator('#loginButton').click()
            page.wait_for_selector('#status[data-kind="error"]')
            assert page.locator('#otpCode').input_value() == ''
            assert page.locator('#loginButton').is_enabled()
            page.set_viewport_size({'width': 390, 'height': 844})
            page.screenshot(path=str(output / 'mobile.png'), full_page=True)
            page.locator('#otpCode').fill(pyotp.TOTP(SECRET).at(NOW))
            page.locator('#loginButton').click()
            page.wait_for_url(base + '/')
            page.wait_for_selector('#control-dashboard.reference-console')
            assert page.request.get(base + '/api/config').status == 200
            # A separate browser cannot reuse the phone code from the first login.
            other_context = browser.new_context()
            other = other_context.new_page()
            other.on('pageerror', lambda error: errors.append(str(error)))
            other.goto(base + '/login', wait_until='networkidle')
            other.locator('#password').fill('synthetic-password')
            other.locator('#otpCode').fill(pyotp.TOTP(SECRET).at(NOW))
            other.locator('#loginButton').click()
            other.wait_for_selector('#status[data-kind="error"]')
            assert other.request.get(base + '/api/config').status == 401
            other.locator('#openRecovery').click()
            assert other.locator('#recovery').is_visible()
            other.locator('#backToLogin').click()
            assert other.locator('#otpCode').is_visible()
            assert not errors, errors
            browser.close()
        report = {'mfa_login': True, 'missing_code_blocked': True, 'expired_code_blocked': True,
                  'replay_in_separate_browser_blocked': True, 'recovery_navigation': True,
                  'widths': [320, 390, 768, 1440], 'javascript_errors': errors}
        (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report))
    finally:
        server.shutdown()
        server.server_close()
        mfa.time = original_clock


if __name__ == '__main__':
    main()
