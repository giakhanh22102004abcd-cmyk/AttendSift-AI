"""Contract for the workspace shell, the last presentation layer of Local and Cloud.

Static checks only: no browser, Flask app or credentials are needed.
See docs/THIET_KE_GIAO_DIEN.md for the design decisions these checks protect.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = {'employees', 'sync', 'export', 'history', 'settings'}
TEMPLATES = ['templates/index.html', 'cloud/templates/index.html']


def _tokens():
    css = (ROOT / 'static/brand-theme.css').read_text(encoding='utf-8')
    return dict(re.findall(r'--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\b', css))


def _luminance(colour):
    channels = [int(colour[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(first, second):
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize('template', TEMPLATES)
def test_shell_is_loaded_last_in_both_deployments(template):
    html = (ROOT / template).read_text(encoding='utf-8')
    styles = re.findall(r'<link[^>]*stylesheet[^>]*>', html)
    scripts = re.findall(r'<script[^>]*src=[^>]*>', html)
    # Later layers win on equal specificity, and the shell script regroups what earlier scripts built.
    assert 'workspace-shell.css' in styles[-1] and 'brand-theme.css' in styles[-2]
    assert 'workspace-shell.js' in scripts[-1] and ' defer' in scripts[-1]


def test_navigation_groups_cover_every_section_once():
    script = (ROOT / 'static/workspace-shell.js').read_text(encoding='utf-8')
    groups = re.findall(r"keys:\s*\[([^\]]*)\]", script)
    keys = [key for group in groups for key in re.findall(r"'([a-z]+)'", group)]
    assert sorted(keys) == sorted(SECTIONS | {'overview'})
    # The numbered group is the order in which the work is done.
    assert "keys: ['employees', 'sync', 'export'], numbered: true" in script
    titles = re.search(r'const TITLES = \{(.*?)\};', script, re.S).group(1)
    assert set(re.findall(r'(\w+):', titles)) == SECTIONS | {'overview'}


def test_shell_changes_presentation_only():
    script = (ROOT / 'static/workspace-shell.js').read_text(encoding='utf-8')
    for forbidden in ('fetch(', 'XMLHttpRequest', 'localStorage', 'sessionStorage', 'innerHTML', 'document.cookie'):
        assert forbidden not in script
    css = (ROOT / 'static/workspace-shell.css').read_text(encoding='utf-8')
    assert 'url(' not in css and '@import' not in css


def test_shell_assets_are_registered_for_cloud_delivery():
    from cloud.asset_policy import WORKSPACE_ASSETS
    from tools.sync_cloud_ui import ASSETS
    for name in ('workspace-shell.css', 'workspace-shell.js'):
        assert name in WORKSPACE_ASSETS and name in ASSETS


def test_colour_tokens_meet_the_documented_contrast():
    tokens = _tokens()
    surface, page = tokens['surface'], tokens['surface-base']
    for name in ('ink', 'muted', 'brand-ink', 'focus'):
        # WCAG 2.2 SC 1.4.3: body text needs 4.5:1.
        assert _contrast(tokens[name], surface) >= 4.5 and _contrast(tokens[name], page) >= 4.5, name
    # WCAG 2.2 SC 1.4.11: control boundaries need 3:1 against the adjacent colour.
    assert _contrast(tokens['line-strong'], surface) >= 3 and _contrast(tokens['line-strong'], page) >= 3
