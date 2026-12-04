"""Real Postgres concurrency, isolated schema, enabled only for a test database."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
import uuid

import pytest

from cloud.repository import PostgresRepository

TEST_URL = os.environ.get('CHAMCONG_TEST_DATABASE_URL')
pytestmark = pytest.mark.skipif(not TEST_URL, reason='Requires a dedicated Postgres test database')


def test_totp_counter_claim_is_atomic_on_postgres():
    import psycopg
    from psycopg import sql
    schema = 'test_mfa_' + uuid.uuid4().hex

    class IsolatedRepository(PostgresRepository):
        @contextmanager
        def connection(self):
            with super().connection() as conn:
                conn.execute(sql.SQL('SET search_path TO {}').format(sql.Identifier(schema)))
                yield conn

    with psycopg.connect(TEST_URL) as conn:
        conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    try:
        repo = IsolatedRepository(TEST_URL)
        with repo.connection() as conn:
            conn.execute('CREATE TABLE cc_settings (key TEXT PRIMARY KEY, value JSONB NOT NULL)')
        digest = 'synthetic-secret-fingerprint'
        with ThreadPoolExecutor(max_workers=8) as pool:
            claims = list(pool.map(lambda _: repo.claim_totp_step(digest, 100), range(20)))
        assert claims.count(True) == 1
        assert repo.claim_totp_step(digest, 99) is False
        assert repo.claim_totp_step(digest, 101) is True
        assert repo.claim_totp_step(digest, 100) is False
        assert repo.claim_totp_step('another-test-fingerprint', 100) is True
        assert repo.get_setting('mfa_totp_step_v1:' + digest) == 101
    finally:
        with psycopg.connect(TEST_URL) as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
