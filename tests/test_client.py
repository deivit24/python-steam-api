"""Session behavior that needs real sockets, checked against a local server."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from steam_web_api import Client


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    seen: list = []

    def do_GET(self):
        Handler.seen.append((self.path, self.client_address[1], self.headers.get("Cookie")))
        self.send_response(302 if self.path == "/redirect" else 200)
        if self.path == "/redirect":
            self.send_header("Set-Cookie", "gate=passed; Path=/")
            self.send_header("Location", "/target")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture
def base_url():
    Handler.seen = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_connection_is_reused_and_cookies_are_not_kept(base_url):
    client = Client("KEY")

    client.get(f"{base_url}/redirect")
    client.get(f"{base_url}/later")
    client.close()

    paths, ports, cookies = zip(*Handler.seen)
    assert paths == ("/redirect", "/target", "/later")
    assert len(set(ports)) == 1
    # A cookie still follows its own redirect chain, but not the next call.
    assert cookies == (None, "gate=passed", None)
