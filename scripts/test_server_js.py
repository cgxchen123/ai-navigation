import http.client
import os
import socket
import subprocess
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class ServerJsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        env = dict(os.environ, PORT=str(cls.port), NO_OPEN="1")
        cls.proc = subprocess.Popen(
            ["node", str(ROOT / "server.js")],
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", cls.port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            cls.proc.kill()
            raise RuntimeError("server.js did not start")

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        try:
            cls.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls.proc.kill()

    def request(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            return response.status, response.read().decode("utf-8", errors="replace")
        finally:
            conn.close()

    def test_index_and_monitor_served(self):
        status, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("AI 工具导航", body)
        status, body = self.request("/api-monitor.html")
        self.assertEqual(status, 200)
        self.assertIn("API 状态监控", body)

    def test_path_traversal_blocked(self):
        status, body = self.request("/../README.md")
        self.assertEqual(status, 403)
        self.assertNotIn("AI 工具导航站", body)


if __name__ == "__main__":
    unittest.main()
