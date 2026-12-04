"""Provision on a private interactive terminal; never through CI, chat or logs."""
from getpass import getpass
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit('Use a private interactive terminal. No MFA secret was generated.')
    import pyotp
    from cloud.mfa import matching_step
    secret = pyotp.random_base32()
    print('Add an account in your Authenticator app using this setup key:')
    print(secret)
    print('Account: AttendSift AI / administrator; time-based, 6 digits, 30 seconds (SHA1).')
    print('Keep this key private. Do not upload it to a QR website or commit it.')
    code = getpass('Enter the 6-digit code from your phone to verify pairing: ')
    if matching_step(secret, code) is None:
        raise SystemExit('Pairing was not verified. Nothing was activated or written. Run again.')
    print('\nPairing verified. Set these in Vercel secret environment variables and redeploy:')
    print('CHAMCONG_TOTP_SECRET=' + secret)
    print('CHAMCONG_REQUIRE_MFA=1')
    print('Keep access to Vercel for phone-loss recovery. Password recovery does not disable MFA.')


if __name__ == '__main__':
    main()
