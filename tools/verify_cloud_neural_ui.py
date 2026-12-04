"""Browser acceptance of the Cloud UI with synthetic data and no external API calls."""
from pathlib import Path
import json
import hashlib
from io import BytesIO
import openpyxl
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from tests.test_cloud_dashboard import dashboard_app


def main():
    app, repo = dashboard_app()
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    output = ROOT / 'artifacts/cloud-neural'
    output.mkdir(parents=True, exist_ok=True)
    errors, failed, writes = [], [], []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='msedge', headless=True,
                                         args=['--enable-unsafe-swiftshader'])
            page = browser.new_page(viewport={'width': 1600, 'height': 1100})
            base = f'http://127.0.0.1:{server.server_port}'
            page.goto(base + '/login')
            login = page.request.post(base + '/login', data={'password': 'synthetic-password'})
            assert login.ok, login.text()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('console', lambda message: errors.append(message.text) if message.type == 'error' else None)
            page.on('response', lambda response: failed.append([response.status, response.url]) if response.status >= 400 else None)
            page.on('request', lambda request: writes.append(request.url) if request.method == 'POST' else None)
            page.goto(base, wait_until='networkidle')
            page.wait_for_function("() => document.querySelector('#people-ot')?.textContent === '120'")
            page.locator('.nav [data-section="export"]').click()
            page.locator('#analyzeButton').click()
            assert 'Tôi đồng ý tạo bản tạm' in page.locator('#notice').inner_text()
            assert page.locator('#notice').get_attribute('data-kind') == 'error'
            assert not writes, writes
            page.locator('#dashboard-nav').click()
            assert page.locator('#control-dashboard.reference-console').is_visible()
            page.wait_for_function("() => document.querySelector('[data-metric=messages]').textContent === '7'")
            assert page.locator('#overview-visual').get_attribute('open') is not None
            assert page.locator('.overview-actions [data-dashboard-go="export"]').is_visible()
            page.locator('#dash-brain-slot').scroll_into_view_if_needed()
            page.wait_for_function('() => CinematicScene.getState().frames > 3')
            page.screenshot(path=str(output / 'desktop.png'), full_page=True)
            for width in (320,768,1024):
                page.set_viewport_size({'width':width,'height':900})
                assert not page.evaluate('document.documentElement.scrollWidth > innerWidth'),width
            page.set_viewport_size({'width':1600,'height':1100})
            page.locator('#overview-statistics > summary').click()
            page.locator('#statistics-tab-2').click()
            assert page.locator('#dash-class-chart').is_visible()
            page.locator('#statistics-tab-0').click()
            assert not page.locator('#dash-class-chart').is_visible()
            page.locator('#overview-statistics > summary').click()
            page.locator('#dash-source').select_option('demo')
            page.wait_for_function("() => Dashboard5D.getState().mode === 'demo' && document.querySelector('#control-dashboard').dataset.error === 'false'")
            page.wait_for_function("() => document.querySelector('.class-donut') !== null")
            page.locator('#dash-source').select_option('live')
            page.wait_for_function("() => document.querySelector('#people-ot')?.textContent === '120'")
            for section in ('sync', 'export', 'history', 'settings', 'employees'):
                page.locator(f'.nav [data-section="{section}"]').click()
                assert page.locator('#' + section).is_visible()
                assert not page.locator('#control-dashboard').is_visible()
            page.locator('#dashboard-nav').click()
            page.locator('#overview-evidence > summary').click()
            page.locator('#overview-evidence .evidence-actions>summary').click()
            page.locator('#dash-open-evidence').click()
            assert page.locator('#export').is_visible()
            page.locator('#dashboard-nav').click()
            page.locator('#overview-evidence > summary').click()
            page.set_viewport_size({'width': 390, 'height': 844})
            page.wait_for_timeout(300)
            assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
            nav_box=page.locator('body > .nav').bounding_box()
            assert nav_box['height']<=90,nav_box
            assert abs(nav_box['y']+nav_box['height']-844)<2,nav_box
            page.screenshot(path=str(output / 'mobile.png'), full_page=True)
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(output/'reference-mobile-home.png'))
            original=repo.content
            person=dict(id='synthetic-person',full_name='Nhân viên Demo',employee_code='NV-DEMO',aliases=[],chatwork_account_id='',active=True)
            repo.registry=dict(initialized=True,version=1,revision=1,employees=[person])
            repo.session_registry=dict(initialized=True,version=1,revision=0,employees=[])
            book=openpyxl.load_workbook(BytesIO(original));book['3_TONG_KET'].delete_rows(5)
            stream=BytesIO();book.save(stream);book.close()
            repo.content=stream.getvalue();repo.digest=hashlib.sha256(repo.content).hexdigest()
            page.reload(wait_until='networkidle')
            page.wait_for_function("() => document.querySelector('#people-roster-warning')?.textContent.includes('khi danh sách chính thức còn trống')")
            assert page.locator('#people-count').inner_text()=='0'
            page.locator('[data-roster-go="employees"]').click()
            assert page.locator('#employees').is_visible()
            repo.session_registry=repo.registry
            repo.content=original;repo.digest=hashlib.sha256(original).hexdigest()
            page.reload(wait_until='networkidle')
            page.wait_for_function("() => document.querySelector('#people-ot')?.textContent==='120'")
            assert not page.locator('#people-roster-warning').is_visible()
            sample_people=[dict(id=f'NV{i:02}',name=f'Employee {i:02}',classification='official',ot=i*10,leave=0,count=i) for i in range(1,16)]
            page.route('**/workbook-summary',lambda route:route.fulfill(json={'success':True,'data':{'available':True,'filename':'sample.xlsx','people':sample_people,'pending':0}}))
            page.reload(wait_until='networkidle')
            page.wait_for_function("() => document.querySelector('#people-count').textContent==='15'")
            assert page.locator('#people-rows tr').count()==6
            assert page.locator('#people-summary thead th:visible').count()==4
            page.locator('#people-rows .person-details summary').first.click()
            assert 'NV01' in page.locator('#people-rows .person-details').first.inner_text()
            page.locator('#people-rows .person-details summary').first.click()
            assert not page.locator('#people-scope').is_visible()
            page.locator('.people-file-options > summary').click()
            assert page.locator('#people-scope').is_visible()
            page.locator('.people-file-options > summary').click()
            page.locator('[data-people-filter="all"]').click()
            assert page.locator('#people-summary thead th:visible').count()==5
            page.locator('[data-people-filter="official"]').click()
            assert page.locator('#people-ot').inner_text()=='1.200'
            page.locator('#people-page-next').click()
            assert page.locator('#people-rows tr').first.inner_text().find('Employee 07')>=0
            page.locator('#people-page-next').click()
            assert page.locator('#people-rows tr').count()==3
            assert page.locator('#people-page-next').is_disabled()
            page.locator('#people-search').fill('15')
            assert page.locator('#people-rows tr').count()==1
            page.locator('#people-search').fill('')
            assert page.locator('#people-rows tr').first.inner_text().find('Employee 01')>=0
            page.set_viewport_size({'width':1440,'height':900})
            page.locator('#people-summary').screenshot(path=str(output/'essential-table-desktop.png'))
            page.set_viewport_size({'width':390,'height':844})
            page.locator('#people-summary').screenshot(path=str(output/'essential-table-mobile.png'))
            page.locator('#people-rows').scroll_into_view_if_needed()
            page.screenshot(path=str(output/'reference-mobile-roster.png'))
            page.unroute('**/workbook-summary')
            repo.sessions = lambda: []
            page.reload(wait_until='networkidle')
            page.wait_for_function("() => document.querySelector('#control-dashboard')?.dataset.error === 'false'")
            assert page.locator('#people-count').inner_text() == '—'
            assert not errors, errors
            assert not failed, failed
            assert not writes, writes
            browser.close()
        report = dict(desktop=True, mobile=True, cloud_excel=True, original_tabs=True,
                      neural_animation=True, javascript_errors=errors, failed_requests=failed,
                      unintended_posts=writes)
        (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
