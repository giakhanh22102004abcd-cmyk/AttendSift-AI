"""Owner-held, one-use recovery codes; no email or plaintext credentials stored."""
import hashlib
import re
import secrets
from .security import validate_admin_hash

PASSWORD_KEY = 'admin_password_override_v1'


def recovery_enabled(env):
    return bool(re.fullmatch(r'[0-9a-f]{64}', env.get('CHAMCONG_RECOVERY_CODE_SHA256', '')))


def code_digest(code):
    if not isinstance(code, str) or len(code) > 128:
        return None
    code = re.sub(r'[\s-]', '', code).lower()
    if not re.fullmatch(r'[0-9a-f]{48}', code):
        return None
    return hashlib.sha256(code.encode('ascii')).hexdigest()


def valid_recovery_code(code, env):
    digest = code_digest(code)
    return bool(recovery_enabled(env) and digest and secrets.compare_digest(
        digest, env['CHAMCONG_RECOVERY_CODE_SHA256']))


def bootstrap_digest(encoded):
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def current_password_hash(repo, bootstrap):
    saved = repo.get_setting(PASSWORD_KEY)
    if isinstance(saved, dict) and saved.get('bootstrap_digest') == bootstrap_digest(bootstrap):
        encoded = saved.get('password_hash')
        validate_admin_hash(encoded)
        return encoded
    return bootstrap
