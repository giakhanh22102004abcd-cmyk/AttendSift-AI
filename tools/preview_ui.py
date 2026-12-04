"""Serve the Local and Cloud workspaces with synthetic data for design review.

Usage (from the repository root, with the development requirements installed):

    python tools/preview_ui.py [local-port] [cloud-port]

Local data is written to a temporary folder that is removed on exit; Cloud uses
the in-memory fixture from the test suite (password: synthetic-password).
No Chatwork/AI key, database or employee list of the operator is read.
"""
import logging
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from werkzeug.serving import make_server  # noqa: E402
from tests.test_cloud_dashboard import dashboard_app  # noqa: E402
from src.app.server import create_app  # noqa: E402


def serve(app, port):
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    server = make_server('127.0.0.1', port, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    local_port = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
    cloud_port = int(sys.argv[2]) if len(sys.argv) > 2 else 8771
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with tempfile.TemporaryDirectory() as temp:
        cloud, repo = dashboard_app()
        person = dict(id='synthetic-person', employee_code='NV-DEMO', full_name='Nhân viên Demo',
                      aliases=[], chatwork_account_id='', active=True)
        repo.registry = dict(initialized=True, version=1, revision=1, employees=[person])
        repo.session_registry = repo.registry
        servers = [serve(create_app(app_path=temp), local_port), serve(cloud, cloud_port)]
        print(f'READY local=http://127.0.0.1:{local_port} cloud=http://127.0.0.1:{cloud_port}', flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass
        finally:
            for server in servers:
                server.shutdown()
                server.server_close()


if __name__ == '__main__':
    main()
