"""Exercise safe review fields against real Flask logic with synthetic storage."""
from pathlib import Path
import json
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from tests.test_personnel_cloud_flow import FakeRepo, make_app


class BrowserRepository(FakeRepo):
    def dashboard_messages(self, room):
        return len(self.source), self.source

    def dashboard_history(self):
        return dict(success_count=1, failed_count=0, sync_count=1, recent_events=[])

    def sessions(self):
        return [{key: value[key] for key in ('session_id','month','year','status')}
                for value in self.records.values()]

    def history(self):
        return []


def main():
    repo = BrowserRepository()
    app = make_app(repo)
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    errors = []
    base = f'http://127.0.0.1:{server.server_port}'
    output = ROOT / 'artifacts/cloud-review'
    output.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='msedge', headless=True)
            page = browser.new_page(viewport={'width': 1440, 'height': 1000})
            page.on('pageerror', lambda error: errors.append(str(error)))
            login = page.request.post(base + '/login', data={'password':'synthetic-password'})
            assert login.status == 200
            headers = {'X-CSRF-Token': login.json()['data']['csrf_token']}
            response = page.request.post(base + '/api/employees/import', headers=headers,
                data={'employees':['Lan Demo','Binh Demo']})
            assert response.status == 200
            created = page.request.post(base + '/api/sessions', headers=headers,
                data={'month':10,'year':2026,'accept_risk':True})
            assert created.status == 200, created.text()
            sid = created.json()['data']['session_id']
            assert page.request.post(base + f'/api/sessions/{sid}/analyze', headers=headers, data={}).status == 200
            page.goto(base, wait_until='networkidle')
            page.locator('.nav [data-section="export"]').click()
            page.evaluate('(sid) => window.openSession(sid)', sid)
            page.locator('#reviewFilter').select_option('all')
            page.locator('#results button').first.click()
            page.wait_for_selector('#reviewDialog[open]')
            assert page.locator('#reviewJson').count() == 0
            assert page.locator('#review-person_id').count() == 0
            page.locator('#review-reason').fill('Synthetic reviewed reason')
            for width in (390, 1440):
                page.set_viewport_size({'width':width,'height':1000})
                assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
            with page.expect_response(lambda r: r.url.endswith('/review') and r.request.method == 'POST') as reviewed:
                page.locator('#confirmReview').click()
            assert reviewed.value.status == 200, reviewed.value.text()
            page.wait_for_function('() => !document.querySelector("#reviewDialog").open')
            assert any(event.get('reason') == 'Synthetic reviewed reason' for event in repo.records[sid]['results'])
            exported = page.request.post(base + f'/api/sessions/{sid}/export', headers=headers, data={})
            assert exported.status == 200, exported.text()
            assert page.request.get(base + exported.json()['data']['download_url']).status == 200
            assert not errors, errors
            browser.close()
        report = dict(review_without_json_editor=True, server_review_saved=True,
                      excel_export_and_download=True, mobile_layout=True, javascript_errors=errors)
        (output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
