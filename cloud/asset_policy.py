"""Explicit browser delivery surface. Adding a server file never publishes it."""
PUBLIC_LOGIN_ASSETS = frozenset({
    'login-theme.css',
    'favicon.svg', 'login.css', 'login.js', 'login-scene.js', 'login-webgl.js',
    'vendor/three.min.js', 'vendor/THREE-LICENSE.txt',
})

WORKSPACE_ASSETS = frozenset({
    'brand-theme.css',
    'favicon.svg', 'app.css', 'cinematic.css', 'legacy-ui.css', 'cloud-workspace.css',
    'legacy-ui.js', 'employees.js', 'cloud.js', 'vendor/three.min.js',
    'vendor/THREE-LICENSE.txt', 'cinematic.js', 'neural-cloud.js',
    'technology.css', 'technology-poster.png', 'cinematic-fallback.jpg',
    'dashboard.css', 'dashboard.js', 'operation-orb.css', 'operation-orb.js',
    'panel-motion.css', 'panel-motion.js', 'people-summary.css', 'people-summary.js',
    'reference-console.css', 'reference-console.js', 'work-overview.css',
    'mobile-workspace.css', 'desktop-workspace.css',
    'workspace-shell.css', 'workspace-shell.js',
})

PUBLISHED_ASSETS = PUBLIC_LOGIN_ASSETS | WORKSPACE_ASSETS


def validate_delivery(root):
    """Vercel serves public files directly: validate the whole directory, not one route."""
    for directory, expected in (
            (root / 'public', {'static/' + name for name in PUBLIC_LOGIN_ASSETS}),
            (root / 'cloud/assets', PUBLISHED_ASSETS)):
        if not directory.resolve().is_relative_to(root.resolve()):
            raise ValueError('Delivery directory escaped the project')
        actual = set()
        for path in directory.rglob('*'):
            if path.is_symlink():
                raise ValueError('Symlinks are not allowed in browser delivery directories')
            if path.is_file():
                actual.add(path.relative_to(directory).as_posix())
        if actual != expected:
            raise ValueError('Browser delivery manifest mismatch: ' + str(directory.relative_to(root)))


if __name__ == '__main__':
    from pathlib import Path
    validate_delivery(Path(__file__).resolve().parents[1])
    print('PASS: only approved browser files in public and cloud/assets.')
