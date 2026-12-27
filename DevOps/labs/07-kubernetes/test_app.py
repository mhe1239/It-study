import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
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


class GracefulShutdownTest(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "SIGTERM은 Linux에서만 확인한다")
    def test_inflight_request_finishes_on_sigterm(self):
        # 연결을 받지 않는 가짜 DB. psycopg는 connect_timeout=2까지 기다린다
        fake_db = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        fake_db.bind(("127.0.0.1", 0))
        fake_db.listen(1)
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        env = os.environ.copy()
        env.update(
            PGHOST="127.0.0.1",
            PGPORT=str(fake_db.getsockname()[1]),
            PORT=str(port),
            PGUSER="notes",
            PGDATABASE="notes",
            PGPASSWORD="x",
        )
        app_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
        proc = subprocess.Popen([sys.executable, "-u", app_path], env=env)
        result = {}
        try:
            deadline = time.monotonic() + 5
            while True:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/live", timeout=1) as res:
                        if res.status == 200:
                            break
                except (OSError, urllib.error.URLError):
                    pass
                if time.monotonic() > deadline:
                    self.fail("앱이 5초 안에 /live에 응답하지 않았다")
                time.sleep(0.05)

            def fetch_notes():
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/notes", timeout=10) as res:
                        result["status"] = res.status
                except urllib.error.HTTPError as e:
                    result["status"] = e.code
                except Exception as e:
                    result["error"] = e

            worker = threading.Thread(target=fetch_notes)
            worker.start()
            time.sleep(0.5)
            proc.send_signal(signal.SIGTERM)
            worker.join(timeout=10)
            self.assertEqual(result.get("status"), 503)
            self.assertEqual(proc.wait(timeout=10), 0)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            fake_db.close()


if __name__ == "__main__":
    unittest.main()
