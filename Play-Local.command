#!/usr/bin/env python3
import os, secrets, sys, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parent))
import personal
# Runs from this folder, or from a copy with your own names if you keep any outside the repository.
home = personal.workdir()
os.chdir(home)
sys.path.insert(0, str(home))
os.environ.pop('TABLE', None)
os.environ['HOST_KEY'] = secrets.token_hex(24)
from game import handler

class LocalGame(BaseHTTPRequestHandler):
    def serve(self):
        if self.path != '/' or self.headers.get('Host') != self.server.address_string:
            return self.send_error(404)
        size = int(self.headers.get('Content-Length', 0))
        if not 0 <= size <= 50000:
            return self.send_error(413)
        event = {'requestContext': {'http': {'method': self.command}},
                 'headers': {k.lower(): v for k,v in self.headers.items()},
                 'body': self.rfile.read(size).decode()}
        response = handler(event, None)
        body = response['body'].encode()
        self.send_response(response['statusCode'])
        for k,v in response['headers'].items():
            self.send_header(k,v)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = serve
    def log_message(self, *args):
        pass

with HTTPServer(('127.0.0.1', 0), LocalGame) as server:
    server.address_string = '127.0.0.1:' + str(server.server_port)
    url = 'http://' + server.address_string + '/#host.' + os.environ['HOST_KEY']
    print('Keep this window open while playing. Press Control-C to stop.')
    if not webbrowser.open(url):
        print(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
