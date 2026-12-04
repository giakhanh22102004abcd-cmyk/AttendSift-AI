"""Copy the shared Neural Terminal assets to Flask and Vercel delivery paths."""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
ASSETS = (
    'brand-theme.css', 'workspace-shell.css', 'workspace-shell.js',
    'legacy-ui.js', 'employees.js',
    'cinematic.js', 'technology.css', 'technology-poster.png',
    'dashboard.css', 'dashboard.js', 'operation-orb.css', 'operation-orb.js',
    'panel-motion.css', 'panel-motion.js', 'people-summary.css', 'people-summary.js',
    'reference-console.css', 'reference-console.js', 'work-overview.css', 'mobile-workspace.css', 'desktop-workspace.css',
)


def main():
    for name in ASSETS:
        for target in ('cloud/static',):
            shutil.copyfile(ROOT / 'static' / name, ROOT / target / name)
    from tools.build_public_assets import build
    build()
    print('Shared Neural Terminal assets synchronized for Flask and Vercel.')


if __name__ == '__main__':
    main()
