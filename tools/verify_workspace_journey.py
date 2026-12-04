"""Verify the three navigation actions and capture synthetic workspace previews."""
from pathlib import Path
import json
import logging
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from tests.test_cloud_dashboard import dashboard_app
from src.app.server import create_app


def check(app, browser, mode):
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context(viewport={'width':1600, 'height':1120}, device_scale_factor=1)
    page = context.new_page()
    errors, writes = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        if mode == 'cloud':
            assert context.request.post(base+'/login', data={'password':'synthetic-password'}).ok
        page.goto(base, wait_until='networkidle')
        page.on('request', lambda request: writes.append(request.url) if request.method=='POST' else None)
        for section in ('employees','sync','export'):
            page.locator(f'.overview-journey [data-dashboard-go="{section}"]').click()
            target = section if mode=='cloud' else section+'-section'
            assert page.locator('#'+target).is_visible(), (mode, section)
            page.locator('#dashboard-nav').click()
        for width in (320,390,768,1440,1600):
            page.set_viewport_size({'width':width, 'height':1120})
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'), (mode,width)
            boxes = page.locator('.overview-journey button').evaluate_all('es=>es.map(e=>({h:e.getBoundingClientRect().height,w:e.getBoundingClientRect().width}))')
            assert len(boxes)==3 and all(b['h']>=48 and b['w']>=200 for b in boxes), boxes
        page.set_viewport_size({'width':1600,'height':1120})
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=str(ROOT/f'artifacts/proposal/{mode}-workspace.png'))
        if mode == 'cloud':
            page.screenshot(path=str(ROOT/'docs/images/workspace-overview.png'))
            page.set_viewport_size({'width':390,'height':844})
            page.locator('.overview-journey').screenshot(path=str(ROOT/'docs/images/workspace-mobile-journey.png'))
        assert not errors, errors
        assert not writes, writes
        return {'navigation': ['employees','sync','export'], 'widths':[320,390,768,1440,1600],
                'javascript_errors':errors,'mutating_requests':writes}
    finally:
        context.close();server.shutdown();server.server_close()


def main():
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    (ROOT/'artifacts/proposal').mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True, args=['--enable-unsafe-swiftshader'])
        cloud, repo = dashboard_app()
        person = dict(id='synthetic-person', employee_code='NV-DEMO', full_name='Nhân viên Demo',
                      aliases=[], chatwork_account_id='', active=True)
        repo.registry = dict(initialized=True, version=1, revision=1, employees=[person])
        repo.session_registry = repo.registry
        result = {'cloud':check(cloud,browser,'cloud'),
                  'local':check(create_app(app_path=temp),browser,'local')}
        browser.close()
    (ROOT/'artifacts/proposal/workspace-report.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':
    main()
