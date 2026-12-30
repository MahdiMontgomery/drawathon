#!/usr/bin/env python3
"""Try the Fast Words test on this Mac only. Opens the English player's view and prints the link for the Thai player's view."""
import atexit, os, secrets, shutil, sys, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

here = os.environ.get('FASTWORDS_DIR')
if not here:
    # A copy of this folder with your own names applied, if you keep any outside the repository.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
    import personal
    print(personal.describe())
    here = personal.stage({name: 'experiments/fastwords/' + name for name in ('server.py', 'page.html', 'words.txt')})
    atexit.register(shutil.rmtree, here, ignore_errors=True)
here = Path(here)
os.chdir(here)
sys.path.insert(0, str(here))
os.environ.pop('TABLE', None)
os.environ.setdefault('KEY_A', secrets.token_hex(16))
os.environ.setdefault('KEY_B', secrets.token_hex(16))
from server import handler

class Local(BaseHTTPRequestHandler):
    def serve(self):
        host = self.headers.get('Host') or ''
        if self.path != '/' or host.split(':')[0] not in ('127.0.0.1', 'localhost'):
            return self.send_error(404)
        size = int(self.headers.get('Content-Length', 0))
        if not 0 <= size <= 60000:
            return self.send_error(413)
        event = {'requestContext': {'http': {'method': self.command}},
                 'headers': {k.lower(): v for k, v in self.headers.items()},
                 'body': self.rfile.read(size).decode()}
        response = handler(event, None)
        body = response['body'].encode()
        self.send_response(response['statusCode'])
        for k, v in response['headers'].items():
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    do_GET = do_POST = serve
    def log_message(self, *args):
        pass

with HTTPServer(('127.0.0.1', int(os.environ.get('PORT', 0))), Local) as server:
    base = f'http://127.0.0.1:{server.server_port}/#'
    print('Keep this window open while playing. Press Control-C to stop.')
    print('English player:', base + os.environ['KEY_A'])
    print('Thai player:   ', base + os.environ['KEY_B'], flush=True)
    if not os.environ.get('NO_BROWSER'):
        webbrowser.open(base + os.environ['KEY_A'])
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
