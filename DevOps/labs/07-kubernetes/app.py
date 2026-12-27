"""메모 API. GET /live, GET /health, GET /notes, POST /notes, GET /metrics. SIGTERM을 받으면 처리 중인 요청을 마치고 종료한다"""
import json
import os
import signal
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

# 접속 정보(PGHOST, PGUSER, PGPASSWORD, PGDATABASE)는 환경 변수에서 읽는다
DB = "connect_timeout=2"
MAX_BODY = 10_000
INSTANCE = socket.gethostname()  # 컨테이너 ID. 어느 앱이 응답했는지 구분한다
VERSION = os.environ.get("APP_VERSION", "dev")  # 이미지 빌드가 APP_VERSION으로 버전을 새긴다
PORT = int(os.environ.get("PORT", "8000"))  # 컨테이너에서는 8000을 쓴다

REQUESTS = Counter("notes_requests_total", "처리한 요청 수", ["method", "path", "status"])
LATENCY = Histogram("notes_request_seconds", "요청 처리 시간(초)", ["path"])
PATHS = {"/live", "/health", "/notes"}  # 경로를 그대로 쓰면 이상한 경로마다 시계열이 늘어난다


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data):
        label = self.path if self.path in PATHS else "other"
        REQUESTS.labels(self.command, label, str(status)).inc()
        LATENCY.labels(label).observe(time.monotonic() - self.started)
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Instance", INSTANCE)
        self.send_header("X-Version", VERSION)
        self.end_headers()
        self.wfile.write(body)

    def query(self, sql, params=()):
        # shortcut: 요청마다 새로 연결, 동시 요청이 늘면 connection pool로 교체
        with psycopg.connect(DB) as conn:
            return conn.execute(sql, params).fetchall()

    def do_GET(self):
        self.started = time.monotonic()
        try:
            if self.path == "/metrics":
                # 지표 자체는 요청 수에 넣지 않는다. reply()를 거치지 않는다
                body = generate_latest()
                self.send_response(200)
                self.send_header("Content-Type", CONTENT_TYPE_LATEST)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/live":  # 프로세스가 응답하는가. DB는 확인하지 않는다
                self.reply(200, {"status": "alive", "version": VERSION})
            elif self.path == "/health":  # DB까지 쓸 수 있는가
                self.query("SELECT 1")
                self.reply(200, {"status": "ok", "version": VERSION})
            elif self.path == "/notes":
                rows = self.query("SELECT id, body FROM notes ORDER BY id")
                self.reply(200, [{"id": i, "body": b} for i, b in rows])
            else:
                self.reply(404, {"error": "not found"})
        except psycopg.Error as e:
            self.log_error("DB error: %s", e)
            self.reply(503, {"error": "database unavailable"})

    def do_POST(self):
        self.started = time.monotonic()
        if self.path != "/notes":
            return self.reply(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_BODY:
                raise ValueError
            body = json.loads(self.rfile.read(length))["body"]
            if not isinstance(body, str) or not body.strip() or "\x00" in body:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": 'expected {"body": "text"}'})
        try:
            rows = self.query("INSERT INTO notes (body) VALUES (%s) RETURNING id", (body,))
            self.reply(201, {"id": rows[0][0], "body": body})
        except psycopg.Error as e:
            self.log_error("DB error: %s", e)
            self.reply(503, {"error": "database unavailable"})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = False  # 종료할 때 처리 중인 요청이 끝나기를 기다린다
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=server.shutdown).start())  # shutdown()은 serve_forever와 다른 스레드에서 불러야 한다
    server.serve_forever()
    server.server_close()  # 처리 중인 요청 스레드를 모두 기다린다
