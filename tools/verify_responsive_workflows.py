"""Check reported layout defects using isolated Cloud and Windows Local data."""
from pathlib import Path
import json
import logging
import os
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from tests.test_cloud_dashboard import dashboard_app
from src.app.server import create_app

OUTPUT = ROOT / 'artifacts/responsive-audit'
WIDTHS = (320, 390, 768, 1024, 1440, 1920)


def bounds(locator):
    return locator.evaluate('e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,b:r.bottom}}')


def check(app, browser, mode):
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        if mode == 'cloud':
            page.goto(base + '/login')
            assert context.request.post(base + '/login', data={'password': 'synthetic-password'}).ok
        page.goto(base, wait_until='networkidle')
        page.locator('#dash-source').select_option('demo')
        page.wait_for_selector('.explanation-card', state='attached')
        for width in WIDTHS:
            page.set_viewport_size({'width': width, 'height': 900})
            page.locator('#dashboard-nav').click()
            evidence = page.locator('#overview-evidence')
            if evidence.get_attribute('open') is None:
                evidence.locator('summary').first.click()
            cards = page.wait_for_function("""()=>{
                const cards=[...document.querySelectorAll('#overview-evidence .explanation-card')].map(e=>{
                    const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,b:r.bottom};
                });return cards.length && cards.every(r=>r.w>=190) ? cards : false;
            }""").json_value()
            assert cards and min(card['w'] for card in cards) >= 190, (mode, width, cards)
            assert max(card['x'] for card in cards) - min(card['x'] for card in cards) < 2
            assert bounds(evidence.locator('.overview-detail-body'))['h'] <= 561
            if width == 1440:
                evidence.evaluate('e=>e.scrollIntoView({block:"center"})')
                evidence.screenshot(path=str(OUTPUT / f'{mode}-evidence.png'))
            statistics = page.locator('#overview-statistics')
            if statistics.get_attribute('open') is None:
                statistics.locator('summary').first.click()
            if width > 1000:
                tools = page.locator('#overview-visual-tools')
                assert tools.get_attribute('open') is not None
                assert abs(bounds(statistics)['h'] - bounds(tools)['h']) < 2
                assert abs(bounds(statistics)['b'] - bounds(tools)['b']) < 2
                more = tools.locator('.visual-record-details')
                if more.get_attribute('open') is None:
                    more.locator('summary').click()
                if width >= 1440:
                    cards = tools.locator('.process-stream article').evaluate_all('es=>es.map(e=>e.getBoundingClientRect().height)')
                    assert max(cards)-min(cards)<2, cards
                    page.locator('.overview-comparison').screenshot(path=str(OUTPUT / f'{mode}-paired-comparison-{width}.png'))
                tools.locator('summary').first.click()
                assert statistics.get_attribute('open') is None
                statistics.locator('summary').first.click()
            page.locator('#statistics-tab-0').click()
            if width == 1440:
                statistics.screenshot(path=str(OUTPUT / f'{mode}-lower-statistics.png'))
            page.locator('#statistics-tab-0').press('ArrowRight')
            assert page.locator('#statistics-tab-1').get_attribute('aria-selected') == 'true'
            assert not page.locator('#statistics-panel-0').is_visible()
            assert bounds(statistics.locator('.overview-detail-body'))['h'] <= 481
            visual = page.locator('#overview-visual')
            assert visual.get_attribute('open') is not None
            assert bounds(visual)['b'] <= bounds(page.locator('.overview-layout'))['y'] + 1
            assert bounds(visual)['h'] <= (400 if width > 1000 else 260), (mode,width,bounds(visual))
            if width > 1000:
                assert bounds(page.locator('.people-summary'))['w'] >= bounds(page.locator('.overview-layout'))['w'] - 2
            if width in (390,1920):
                page.locator('.overview-hero').screenshot(path=str(OUTPUT / f'{mode}-hero-{width}.png'))
            for section, button in (('sync', '#messagesButton'), ('history', '#filterHistory')):
                page.locator(f'.nav [data-section="{section}"]').click()
                if mode == 'local':
                    # Windows uses a form submit button for history filtering.
                    button = '#historyFilter button' if section == 'history' else '#messageFilter button'
                assert page.locator(button).count()==1, (mode, section, button)
                if page.locator(button).count():
                    row = page.locator(button).locator('..')
                    controls = [bounds(control) for control in row.locator('input,select,button').all()]
                    assert all(abs(c['h'] - (48 if width<=1000 else 52)) < 2 for c in controls), (mode, width, section, controls)
                    last = controls[-1]
                    assert all(abs(c['b'] - last['b']) < 2 for c in controls if abs(c['y'] - last['y']) < 40)
                    if width == 1440:
                        row.screenshot(path=str(OUTPUT / f'{mode}-{section}-filter.png'))
            page.locator('.nav [data-section="export"]').click()
            month = bounds(page.locator('#exportMonth' if mode == 'cloud' else '#month'))
            action = bounds(page.locator('#analyzeButton' if mode == 'cloud' else '#createButton'))
            assert abs(month['h'] - (48 if width<=1000 else 52)) < 2
            if abs(month['y'] - action['y']) < 40:
                assert abs(month['b'] - action['b']) < 2, (mode, width, month, action)
            else:
                assert action['y'] >= month['b'], (mode, width, month, action)
            if width in (390, 1440):
                page.locator('#exportMonth' if mode == 'cloud' else '#month').locator('../..').screenshot(path=str(OUTPUT / f'{mode}-export-row-{width}.png'))
            page.locator('.nav [data-section="employees"]').click()
            controls = [bounds(c) for c in page.locator('#employeeForm .filters input,#employeeForm .filters textarea').all()]
            assert all(abs(c['h'] - (48 if width<=1000 else 52)) < 2 for c in controls)
            if width >= 1440:
                # Four single-line fields share one row; the list of names takes the full row below them.
                fields = [bounds(c) for c in page.locator('#employeeForm .filters input').all()]
                names = bounds(page.locator('#employeeAliases'))
                assert len(fields) == 4 and max(c['b'] for c in fields) - min(c['b'] for c in fields) < 2, (mode, width, fields)
                assert names['y'] >= max(c['b'] for c in fields), (mode, width, names)
                assert abs(names['x'] - fields[0]['x']) < 2, (mode, width, names)
                assert abs(names['x'] + names['w'] - fields[-1]['x'] - fields[-1]['w']) < 2, (mode, width, names)
            actions = [bounds(c) for c in page.locator('.employee-form-actions button').all()]
            if abs(actions[0]['y'] - actions[1]['y']) < 2:
                assert actions[1]['x'] - actions[0]['x'] - actions[0]['w'] >= 10
            if width in (390, 1440):
                page.locator('#employeeForm').screenshot(path=str(OUTPUT / f'{mode}-employee-form-{width}.png'))
            page.locator('.nav [data-section="settings"]').click()
            advanced, save = bounds(page.locator('#aiAdvanced')), bounds(page.locator('#saveAI'))
            assert save['y'] - advanced['b'] >= 15
            current = page.locator('.orb-steps .current')
            assert current.evaluate('(e)=>getComputedStyle(e,"::after").content') == 'none'
            if width<=1000:
                assert page.locator('#mobile-operation-panel').get_attribute('open') is None
                native_controls = page.locator('.workspace input[type="date"],.workspace input[type="month"],.workspace input[type="time"]')
                for control in native_controls.all():
                    if control.is_visible():
                        rect, parent = bounds(control), bounds(control.locator('..'))
                        assert abs(rect['h'] - 48) < 2 and rect['w'] <= parent['w'] + 1, (mode, width, rect, parent)
                assert bounds(page.locator('#aiForm'))['y'] < bounds(page.locator('#mobile-operation-panel'))['y']
            if width <= 1000:
                nav = bounds(page.locator('body>.nav'))
                assert nav['h'] <= 90 and abs(nav['b'] - 900) < 2, nav
            assert not page.evaluate('document.documentElement.scrollWidth > innerWidth'), (mode, width)
            if width == 1440:
                page.locator('#aiForm').screenshot(path=str(OUTPUT / f'{mode}-ai-settings.png'))
        assert not errors, errors
        return {'widths': list(WIDTHS), 'alignment': True, 'bounded_panels': True, 'javascript_errors': errors}
    finally:
        context.close()
        server.shutdown()
        server.server_close()


def main():
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='responsive-workflows-') as directory:
        with sync_playwright() as playwright:
            browser = (playwright.webkit.launch(headless=True) if os.environ.get('UI_BROWSER') == 'webkit'
                       else playwright.chromium.launch(channel='msedge', headless=True))
            try:
                cloud, _ = dashboard_app()
                report = {'cloud': check(cloud, browser, 'cloud'), 'local': check(create_app(directory), browser, 'local')}
            finally:
                browser.close()
    (OUTPUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
