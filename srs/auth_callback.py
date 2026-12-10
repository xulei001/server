#!/usr/bin/env python3
"""SRS HTTP Callback auth server - validates publish key = today's date squared"""
import json, datetime
from http.server import HTTPServer, BaseHTTPRequestHandler

class AuthHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode() if length else '{}'
        try:
            data = json.loads(body)
        except Exception:
            data = {}

        action = data.get('action', '')
        param = data.get('param', '') or ''

        # Only check on_publish
        if action == 'on_publish':
            today = datetime.date.today().strftime('%Y%m%d')
            expected_key = str(int(today) * int(today))
            # Extract key from param like "?key=xxx" or "key=xxx"
            key = ''
            for part in param.replace('?', '&').split('&'):
                if '=' in part:
                    k, v = part.split('=', 1)
                    if k.strip() == 'key':
                        key = v.strip()
                        break

            if key == expected_key:
                code = 0
            else:
                code = 1
        else:
            code = 0

        resp = json.dumps({"code": code})
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(resp.encode())

    def log_message(self, fmt, *args):
        pass  # suppress logs

if __name__ == '__main__':
    server = HTTPServer(('127.0.0.1', 8085), AuthHandler)
    print('SRS auth callback listening on 127.0.0.1:8085')
    server.serve_forever()
