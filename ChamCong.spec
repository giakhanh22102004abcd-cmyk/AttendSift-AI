# -*- mode: python ; coding: utf-8 -*-
import os

# Optional branding for a clean portable handoff; the normal build stays compatible.
app_name = os.environ.get('CHAMCONG_BUILD_NAME', 'ChamCong')
icon_file = os.environ.get('CHAMCONG_BUILD_ICON')
splash_file = os.environ.get('CHAMCONG_BUILD_SPLASH')
branding_data = [(icon_file, 'desktop')] if icon_file else []
if splash_file:
    branding_data.append((splash_file, 'desktop'))
a = Analysis(['main.py'], pathex=[], binaries=[],
    datas=[('templates/index.html','templates'),('templates/template.xlsx','templates'),('static','static')] + branding_data,
    hiddenimports=['flask','werkzeug','jinja2','requests','urllib3','certifi','pytz','openpyxl','sqlite3','msvcrt','webview'],
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=['IPython','matplotlib','pandas','numpy','scipy','torch','tensorflow','PyQt5','PyQt6','PySide2','PySide6'],
    noarchive=False, optimize=0)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name=app_name,debug=False,
    icon=icon_file,
    bootloader_ignore_signals=False,strip=False,upx=False,runtime_tmpdir=None,
    console=False,disable_windowed_traceback=True)
