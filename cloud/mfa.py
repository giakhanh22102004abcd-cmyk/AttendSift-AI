"""Owner-provisioned TOTP; secrets never enter browser responses or sessions."""
import base64
import binascii
import hashlib
import re
import time

import pyotp


def configured_secret(env):
    required = env.get('CHAMCONG_REQUIRE_MFA', '0')
    secret = env.get('CHAMCONG_TOTP_SECRET', '')
    if required not in {'0', '1'}:
        raise RuntimeError('CHAMCONG_REQUIRE_MFA phải là 0 hoặc 1.')
    if not secret:
        if required == '1':
            raise RuntimeError('Đã yêu cầu MFA nhưng thiếu CHAMCONG_TOTP_SECRET.')
        return ''
    try:
        if not isinstance(secret, str) or not re.fullmatch(r'[A-Z2-7]{32,128}', secret):
            raise ValueError()
        if len(base64.b32decode(secret + '=' * (-len(secret) % 8))) < 20:
            raise ValueError()
    except (ValueError, binascii.Error):
        raise RuntimeError('CHAMCONG_TOTP_SECRET không hợp lệ; tạo lại bằng tools/setup_mfa.py.') from None
    # Supplying a secret enables MFA even if the optional required flag is omitted.
    return secret


def matching_step(secret, code, now=None):
    if not isinstance(code, str) or re.fullmatch(r'[0-9]{6}', code) is None:
        return None
    step = int(time.time() if now is None else now) // 30
    totp = pyotp.TOTP(secret)
    matches = [candidate for candidate in range(max(0, step - 1), step + 2)
               if totp.verify(code, for_time=candidate * 30)]
    return max(matches) if matches else None


def policy_digest(password_hash, secret):
    return hashlib.sha256(('auth-policy-v1|' + password_hash + '|' + secret).encode('utf-8')).hexdigest()


def secret_digest(secret):
    return hashlib.sha256(('totp-replay-v1|' + secret).encode('ascii')).hexdigest()
