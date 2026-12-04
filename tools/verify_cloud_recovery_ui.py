"""Check recovery and login motion with an isolated synthetic administrator."""
from pathlib import Path
import hashlib
import json
import sys
import threading

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from cloud.app import create_app
from cloud.security import PASSWORD_HASHER
from tests.test_password_recovery import RecoveryRepository,CODE,NEW_PASSWORD


class Repo(RecoveryRepository):
    def sessions(self):return []
    def dashboard_history(self):return {'success_count':0,'failed_count':0,'sync_count':0,'recent_events':[]}


def main():
    app=create_app(repository=Repo(),config={
        'CHAMCONG_SESSION_SECRET':'synthetic-ui-recovery-session-secret-123456789',
        'CHAMCONG_ADMIN_PASSWORD_HASH':PASSWORD_HASHER.hash('synthetic-old-password'),
        'CHAMCONG_ALLOWED_HOSTS':'127.0.0.1','CHAMCONG_INSECURE_LOCAL':'1',
        'CHAMCONG_RECOVERY_CODE_SHA256':hashlib.sha256(CODE.encode()).hexdigest()})
    server=make_server('127.0.0.1',0,app,threaded=True)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    output=ROOT/'artifacts/cloud-login';output.mkdir(parents=True,exist_ok=True)
    errors=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='msedge',headless=True)
            page=browser.new_page(viewport={'width':1440,'height':1080})
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.on('console',lambda message:errors.append(message.text) if message.type=='error' and 'Content Security Policy' in message.text else None)
            url=f'http://127.0.0.1:{server.server_port}/login'
            page.goto(url,wait_until='networkidle')
            page.wait_for_function("() => document.body.dataset.motion==='running'")
            assert page.locator('.flow-art').get_attribute('data-render-mode')=='webgl'
            before=page.locator('#neuralCanvas').evaluate('(c)=>c.toDataURL()')
            before_webgl=page.locator('.login-webgl').evaluate('(c)=>c.toDataURL()')
            page.wait_for_timeout(200)
            assert before!=page.locator('#neuralCanvas').evaluate('(c)=>c.toDataURL()')
            assert before_webgl!=page.locator('.login-webgl').evaluate('(c)=>c.toDataURL()')
            page.mouse.move(1200,150);page.wait_for_timeout(150)
            assert 'rotateY' in page.locator('.auth-card').evaluate('(e)=>e.style.transform')
            page.screenshot(path=str(output/'motion-desktop.png'),full_page=True)
            page.locator('#motionToggle').click();page.wait_for_timeout(50)
            before=page.locator('#neuralCanvas').evaluate('(c)=>c.toDataURL()')
            before_webgl=page.locator('.login-webgl').evaluate('(c)=>c.toDataURL()')
            page.wait_for_timeout(150)
            assert before==page.locator('#neuralCanvas').evaluate('(c)=>c.toDataURL()')
            assert before_webgl==page.locator('.login-webgl').evaluate('(c)=>c.toDataURL()')
            page.locator('#openRecovery').click()
            page.screenshot(path=str(output/'recovery-desktop.png'),full_page=True)
            page.locator('#recoveryCode').fill(CODE)
            page.locator('#newPassword').fill(NEW_PASSWORD)
            page.locator('#confirmPassword').fill(NEW_PASSWORD)
            page.locator('#recoveryButton').click()
            page.wait_for_selector('#status[data-kind="success"]')
            assert not page.locator('#recovery').is_visible()
            page.set_viewport_size({'width':390,'height':844})
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
            page.screenshot(path=str(output/'motion-mobile.png'),full_page=True)
            page.locator('#password').fill(NEW_PASSWORD);page.locator('#loginButton').click()
            page.wait_for_url(url.removesuffix('/login')+'/')
            reduced=browser.new_page(reduced_motion='reduce')
            reduced.goto(url,wait_until='networkidle')
            assert reduced.locator('body').get_attribute('data-motion')=='running'
            reduced.locator('#motionToggle').click()
            assert reduced.locator('body').get_attribute('data-motion')=='paused'
            fallback=browser.new_page()
            fallback.route('**/static/vendor/three.min.js',lambda route:route.fulfill(content_type='application/javascript',body='window.THREE=undefined;'))
            fallback.goto(url,wait_until='networkidle')
            assert fallback.locator('body').get_attribute('data-motion')=='running'
            assert fallback.locator('.login-webgl').count()==0
            assert not errors,errors
            browser.close()
        report={'recovery_completed':True,'new_password_login':True,'canvas_animation':True,
                'pointer_depth':True,'webgl':True,'fallback':True,'pause':True,'autoplay':True,'mobile':True,'errors':errors}
        (output/'recovery-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report))
    finally:server.shutdown();server.server_close()


if __name__=='__main__':main()
