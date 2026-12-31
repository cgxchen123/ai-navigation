import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import check_links


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _send(self, code, body=b"ok", location=None):
        self.send_response(code)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self._route(head=True)

    def do_GET(self):
        self._route(head=False)

    def _route(self, head):
        if self.path == "/ok":
            self._send(200)
        elif self.path == "/redirect":
            self._send(302, location="/ok")
        elif self.path == "/missing":
            self._send(404)
        elif self.path == "/error":
            self._send(500)
        elif self.path == "/head-blocked":
            self._send(405 if head else 200)
        elif self.path == "/slow":
            time.sleep(0.5)
            self._send(200)
        else:
            self._send(404)


class CheckLinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def check(self, path, timeout=2.0):
        return check_links.check_url("Tool", self.base + path, timeout)

    def test_ok(self):
        result = self.check("/ok")
        self.assertEqual((result.status, result.code), ("ok", 200))

    def test_redirect_followed(self):
        result = self.check("/redirect")
        self.assertEqual((result.status, result.code), ("ok", 200))
        self.assertIn("redirected to", result.detail)

    def test_head_blocked_falls_back_to_get(self):
        result = self.check("/head-blocked")
        self.assertEqual((result.status, result.code), ("ok", 200))

    def test_missing_is_client_error(self):
        result = self.check("/missing")
        self.assertEqual((result.status, result.code), ("client-error", 404))

    def test_server_error(self):
        result = self.check("/error")
        self.assertEqual((result.status, result.code), ("server-error", 500))

    def test_timeout_is_network_error(self):
        result = self.check("/slow", timeout=0.1)
        self.assertEqual(result.status, "network-error")
        self.assertIsNone(result.code)

    def test_check_links_preserves_order(self):
        tools = [
            {"name": "A", "url": self.base + "/ok"},
            {"name": "B", "url": self.base + "/missing"},
            {"name": "C", "url": self.base + "/head-blocked"},
        ]
        results = check_links.check_links(tools, timeout=2.0, workers=3)
        self.assertEqual([result.name for result in results], ["A", "B", "C"])
        self.assertEqual([result.status for result in results], ["ok", "client-error", "ok"])


if __name__ == "__main__":
    unittest.main()
