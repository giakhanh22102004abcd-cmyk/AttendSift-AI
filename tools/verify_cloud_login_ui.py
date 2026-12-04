"""Exercise Cloud login on desktop/mobile using synthetic credentials only."""
from pathlib import Path
import json
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from tests.test_cloud_dashboard import dashboard_app


def main():
    app,_=dashboard_app()
    server=make_server('127.0.0.1',0,app,threaded=True)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    output=ROOT/'artifacts/cloud-login';output.mkdir(parents=True,exist_ok=True)
    errors=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='msedge',headless=True)
            page=browser.new_page(viewport={'width':1440,'height':1000})
            page.on('pageerror',lambda error:errors.append(str(error)))
            url=f'http://127.0.0.1:{server.server_port}/login'
            page.goto(url,wait_until='networkidle')
            page.screenshot(path=str(output/'desktop.png'),full_page=True)
            page.locator('#password').fill('synthetic-password')
            page.locator('#togglePassword').click()
            assert page.locator('#password').get_attribute('type')=='text'
            page.locator('#togglePassword').click()
            assert page.locator('#password').get_attribute('type')=='password'
            page.locator('#password').fill('synthetic-wrong-password')
            page.locator('#loginButton').click()
            page.wait_for_selector('#status[data-kind="error"]')
            assert page.locator('#loginButton').is_enabled()
            page.set_viewport_size({'width':390,'height':844})
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
            page.locator('#password').fill('')
            page.screenshot(path=str(output/'mobile.png'),full_page=True)
            page.locator('#password').fill('synthetic-password')
            page.locator('#loginButton').click()
            page.wait_for_url(url.removesuffix('/login')+'/')
            page.wait_for_selector('#control-dashboard.reference-console')
            assert not errors,errors
            browser.close()
        report={'desktop':True,'mobile':True,'password_toggle':True,'invalid_password_feedback':True,'authenticated_redirect':True,'javascript_errors':errors}
        (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report))
    finally:
        server.shutdown();server.server_close()


if __name__=='__main__':main()
