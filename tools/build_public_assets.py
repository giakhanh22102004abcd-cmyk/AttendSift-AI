"""Publish compact browser assets; source files remain available for maintenance."""
from pathlib import Path
import shutil
import sys

from rjsmin import jsmin
from rcssmin import cssmin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cloud.asset_policy import PUBLIC_LOGIN_ASSETS, PUBLISHED_ASSETS, validate_delivery


def compact(name, text):
    if 'sourceMappingURL=' in text or 'sourceURL=' in text:
        raise ValueError('Remove source map directives before publishing: ' + name)
    if name.endswith('.js'):
        return jsmin(text, keep_bang_comments=True)
    if name.endswith('.css'):
        return cssmin(text.replace("'/static/", "'/workspace-assets/").replace('"/static/', '"/workspace-assets/'), keep_bang_comments=True)
    return text


def build():
    source, target = ROOT / 'cloud/static', ROOT / 'cloud/assets'
    public = ROOT / 'public/static'
    before = after = 0
    if list(source.rglob('*.map')):
        raise ValueError('Source maps must stay outside published assets')
    for name in sorted(PUBLISHED_ASSETS):
        path = source / name
        if not path.is_file() or not path.resolve().is_relative_to(source.resolve()):
            raise ValueError('Missing or unsafe browser asset: ' + name)
        output = target / path.relative_to(source)
        output.parent.mkdir(parents=True, exist_ok=True)
        before += path.stat().st_size
        if path.suffix in {'.js', '.css'}:
            output.write_text(compact(path.name, path.read_text(encoding='utf-8')), encoding='utf-8')
        else:
            shutil.copyfile(path, output)
        relative = path.relative_to(source).as_posix()
        if relative in PUBLIC_LOGIN_ASSETS:
            login_output = public / relative
            login_output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(output, login_output)
        after += output.stat().st_size
    # Remove only generated files under the explicit public asset directory.
    # Leaving an old dashboard script here would bypass Flask authentication.
    public_root = public.resolve()
    for path in public.rglob('*'):
        if path.is_file() and path.relative_to(public).as_posix() not in PUBLIC_LOGIN_ASSETS:
            if not path.resolve().is_relative_to(public_root):
                raise ValueError('Asset path escaped public/static')
            path.unlink()
    target_root = target.resolve()
    for path in target.rglob('*'):
        if path.is_file() and path.relative_to(target).as_posix() not in PUBLISHED_ASSETS:
            if not path.resolve().is_relative_to(target_root):
                raise ValueError('Asset path escaped cloud/assets')
            path.unlink()
    validate_delivery(ROOT)
    print(f'Compact assets: {before} -> {after} bytes; only login assets are public.')


if __name__ == '__main__':
    build()
