#!/usr/bin/env python3
"""Local-only authenticated browser gateway for SentinelPot. Python stdlib only."""
import hashlib
import hmac
import html
import http.server
import os
import secrets
import time
import urllib.error
import urllib.request
from http.cookies import SimpleCookie
from urllib.parse import parse_qs

HOST = '127.0.0.1'
PORT = 9091
UPSTREAM = 'http://127.0.0.1:9090'
CONFIG = '/etc/sentinelpot/sentinelpot.env'

def get_token():
    with open(CONFIG, encoding='utf-8') as f:
        for line in f:
            if line.startswith('SENTINEL_TOKEN='):
                token = line.partition('=')[2].strip().strip('"').strip("'")
                if len(token) < 24:
                    raise ValueError('SENTINEL_TOKEN must be at least 24 characters')
                return token
    raise ValueError('SENTINEL_TOKEN missing')

TOKEN = get_token()
KEY = hashlib.sha256(('sentinelpot-dashboard-cookie-v1:' + TOKEN).encode()).digest()
SESSIONS = {}
MAX_SESSIONS = 16
TTL = 3600

LOGIN_HTML = '''<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SentinelPot Login</title><style>body{background:#101827;color:#e8efff;font:16px system-ui;max-width:440px;margin:10vh auto;padding:20px}main{background:#1e293b;border-radius:12px;padding:24px}input,button{box-sizing:border-box;width:100%;padding:12px;margin-top:10px;border-radius:6px}button{background:#67e8f9;color:#082f49;border:0;font-weight:bold}input{background:#fff;color:#111}small{color:#b9c6d8}</style><main><h1>SentinelPot</h1><p>Local dashboard sign in</p><form method="post" action="/login"><label for="password">Dashboard token</label><input id="password" type="password" name="password" required autocomplete="off" autofocus><button type="submit">Sign in</button></form><p><small>Only available on the Raspberry Pi. Sessions expire after one hour.</small></p></main></html>'''

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print('%s %s' % (self.address_string(), fmt % args), flush=True)

    def send(self, status, body=b'', content_type='text/html; charset=utf-8', extra=None):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
        for key, value in (extra or []):
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get('Cookie', ''))
            sid = cookie['sp_session'].value if 'sp_session' in cookie else ''
        except Exception:
            return ''
        expiry = SESSIONS.get(sid, 0)
        if expiry <= time.monotonic():
            SESSIONS.pop(sid, None)
            return ''
        return sid

    def origin_ok(self):
        origin = self.headers.get('Origin')
        host = self.headers.get('Host', '')
        fetch_site = self.headers.get('Sec-Fetch-Site', '')

        allowed_hosts = (
            '127.0.0.1:9091',
            'localhost:9091'
        )

        allowed_origins = (
            'http://127.0.0.1:9091',
            'http://localhost:9091'
        )

        if host not in allowed_hosts:
            return False

        if origin in allowed_origins:
            return True

        if origin == 'null' and fetch_site == 'same-origin':
            return True

        if not origin and fetch_site == 'same-origin':
            return True

        return False

    def do_POST(self):
        if not self.origin_ok():
            return self.send(403, 'Invalid origin', 'text/plain')
        if self.path == '/logout':
            SESSIONS.pop(self.session(), None)
            return self.send(303, b'', extra=[('Location', '/login'), ('Set-Cookie', 'sp_session=; Max-Age=0; HttpOnly; SameSite=Strict; Path=/')])
        if self.path != '/login':
            return self.send(405, 'Method not allowed', 'text/plain')
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.send(400, 'Bad length', 'text/plain')
        if not 0 < length <= 8192:
            return self.send(400, 'Invalid request size', 'text/plain')
        form = parse_qs(self.rfile.read(length).decode('utf-8', 'replace'))
        submitted = form.get('password', [''])[0]
        if not hmac.compare_digest(submitted, TOKEN):
            time.sleep(0.5)
            return self.send(401, LOGIN_HTML.replace('<p>Local dashboard sign in</p>', '<p>Invalid token. Try again.</p>'))
        for sid, exp in list(SESSIONS.items()):
            if exp < time.monotonic():
                SESSIONS.pop(sid, None)
        if len(SESSIONS) >= MAX_SESSIONS:
            return self.send(429, 'Too many sessions', 'text/plain')
        sid = secrets.token_urlsafe(32)
        SESSIONS[sid] = time.monotonic() + TTL
        self.send(303, b'', extra=[('Location', '/'), ('Set-Cookie', f'sp_session={sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age={TTL}')])

    def do_GET(self):
        if self.path == '/login':
            return self.send(200, LOGIN_HTML)
        if not self.session():
            return self.send(303, b'', extra=[('Location', '/login')])
        if self.path not in ('/', '/api/events', '/export.csv'):
            return self.send(404, 'Not found', 'text/plain')
        req = urllib.request.Request(UPSTREAM + self.path, headers={'Authorization': 'Bearer ' + TOKEN})
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                content = response.read(2_000_000)
                ctype = response.headers.get('Content-Type', 'text/html; charset=utf-8')
        except (urllib.error.URLError, TimeoutError):
            return self.send(502, 'SentinelPot dashboard unavailable', 'text/plain')
        # The upstream HTML is static; add a logout control without modifying the core app.
        if self.path == '/':
            content = content.replace(b'</h1>', b'</h1><form action="/logout" method="post"><button type="submit">Log out</button></form>', 1)
        self.send(200, content, ctype)

if __name__ == '__main__':
    server = http.server.ThreadingHTTPServer((HOST, PORT), Handler)
    print(f'SentinelPot local login available at http://{HOST}:{PORT}', flush=True)
    server.serve_forever()
