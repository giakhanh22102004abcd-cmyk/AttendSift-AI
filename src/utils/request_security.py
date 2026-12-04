"""Fail closed on malformed request tokens and cross-site browser writes."""
import secrets


def token_matches(provided, expected):
    if not isinstance(provided, str) or not isinstance(expected, str):
        return False
    if not provided or not expected or len(provided) > 4096 or len(expected) > 4096:
        return False
    try:
        return secrets.compare_digest(provided.encode('ascii'), expected.encode('ascii'))
    except UnicodeEncodeError:
        return False


def cross_site_write(method, headers):
    return (method not in {'GET', 'HEAD', 'OPTIONS'} and
            headers.get('Sec-Fetch-Site', '').lower() in {'cross-site', 'same-site'})
