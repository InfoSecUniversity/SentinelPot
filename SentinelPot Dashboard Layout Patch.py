#!/usr/bin/env python3
"""Idempotently improve the existing SentinelPot HTML dashboard layout.

Run on the Raspberry Pi with sudo. Patches the local login gateway, leaving
honeypot listeners, event storage and authentication logic untouched.
"""
from pathlib import Path
import ast
import shutil
import sys
from datetime import datetime

TARGET = Path('/opt/sentinelpot/dashboard_login.py')
MARKER = '        self.send(200, content, ctype)'
PATCH = '''        # Responsive presentation only. Do not modify event data or authentication.
        if self.path == '/':
            dashboard_css = b\'''<style id="sentinelpot-layout-v1">
            body { max-width: none !important; margin: 0 auto !important;
                   padding: 20px !important; overflow-x: hidden; }
            h1 { margin: 0 0 12px; }
            table { width: 100% !important; min-width: 900px;
                    border-collapse: collapse; table-layout: fixed; }
            th, td { box-sizing: border-box; padding: 10px !important;
                     vertical-align: top; text-align: left; }
            th:nth-child(1), td:nth-child(1) { width: 190px; white-space: nowrap;
                     overflow-wrap: normal !important; word-break: normal !important; }
            th:nth-child(2), td:nth-child(2) { width: 90px; white-space: nowrap;
                     overflow-wrap: normal !important; word-break: normal !important; }
            th:nth-child(3), td:nth-child(3) { width: 165px; white-space: nowrap;
                     overflow-wrap: normal !important; word-break: normal !important; }
            th:nth-child(4), td:nth-child(4) { width: 140px; white-space: nowrap;
                     overflow-wrap: normal !important; word-break: normal !important; }
            th:nth-child(5), td:nth-child(5) { width: 65px; white-space: nowrap;
                     overflow-wrap: normal !important; word-break: normal !important; }
            th:nth-child(6), td:nth-child(6) { width: auto; min-width: 300px;
                     overflow-wrap: anywhere; word-break: break-word;
                     white-space: pre-wrap; font-family: ui-monospace, monospace;
                     font-size: 12px; line-height: 1.5; }
            td:nth-child(6) { max-height: 100px; }
            tr:nth-child(even) { background: rgba(125, 170, 220, .07); }
            tr:hover { background: rgba(125, 170, 220, .14); }
            .sp-table-scroll { width: 100%; overflow-x: auto; border-radius: 8px; }
            @media (max-width: 700px) { body { padding: 12px !important; }
                 h1 { font-size: 24px; } }
            </style>\'''
            content = content.replace(b'</head>', dashboard_css + b'</head>', 1) if b'</head>' in content else content.replace(b'<h1>', dashboard_css + b'<h1>', 1)
            content = content.replace(b'<table>', b'<div class="sp-table-scroll"><table>', 1)
            content = content.replace(b'</table>', b'</table></div>', 1)
'''

def main():
    if not TARGET.is_file():
        sys.exit('Dashboard login file not found: ' + str(TARGET))
    original = TARGET.read_text()
    if 'sentinelpot-layout-v1' in original:
        print('Layout patch is already installed. No changes made.')
        return
    if original.count(MARKER) != 1:
        sys.exit('Expected gateway code not found exactly once. No changes made.')
    updated = original.replace(MARKER, PATCH + MARKER)
    ast.parse(updated, filename=str(TARGET))
    backup = TARGET.with_name('dashboard_login.py.bak-' + datetime.now().strftime('%Y%m%d-%H%M%S'))
    shutil.copy2(TARGET, backup)
    TARGET.write_text(updated)
    print('Updated:', TARGET)
    print('Backup:', backup)
    print('Syntax verified. Restart: sudo systemctl restart sentinelpot-dashboard-login')

if __name__ == '__main__':
    main()
