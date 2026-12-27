import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

# DB에 닿지 못하는 주소와 고정 버전을 먼저 정하고 앱을 불러온다
os.environ["PGHOST"] = "127.0.0.1"
os.environ["PGPORT"] = "1"
os.environ["APP_VERSION"] = "test"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method, path, data=None):
        req = urllib.request.Request(self.base + path, data=data, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as res:
                return res.status, res.headers, res.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_live(self):
        status, headers, body = self.request("GET", "/live")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["version"], "test")
        self.assertEqual(headers["X-Version"], "test")

    def test_not_found(self):
        status, _, _ = self.request("GET", "/nope")
        self.assertEqual(status, 404)

    def test_post_bad_json(self):
        status, _, _ = self.request("POST", "/notes", b"not json")
        self.assertEqual(status, 400)

    def test_post_blank_body(self):
        status, _, _ = self.request("POST", "/notes", json.dumps({"body": "  "}).encode())
        self.assertEqual(status, 400)

    def test_health_db_down(self):
        status, _, _ = self.request("GET", "/health")
        self.assertEqual(status, 503)

    def test_metrics(self):
        self.request("GET", "/live")
        status, _, body = self.request("GET", "/metrics")
        self.assertEqual(status, 200)
        self.assertIn(b"notes_requests_total", body)


if __name__ == "__main__":
    unittest.main()
