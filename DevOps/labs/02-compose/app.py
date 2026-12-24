"""메모 API. GET /health, GET /notes, POST /notes"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

# 접속 정보(PGHOST, PGUSER, PGPASSWORD, PGDATABASE)는 환경 변수에서 읽는다
DB = "connect_timeout=3"
MAX_BODY = 10_000


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def query(self, sql, params=()):
        # shortcut: 요청마다 새로 연결, 동시 요청이 늘면 connection pool로 교체
        with psycopg.connect(DB) as conn:
            return conn.execute(sql, params).fetchall()

    def do_GET(self):
        try:
            if self.path == "/health":
                self.query("SELECT 1")
                self.reply(200, {"status": "ok"})
            elif self.path == "/notes":
                rows = self.query("SELECT id, body FROM notes ORDER BY id")
                self.reply(200, [{"id": i, "body": b} for i, b in rows])
            else:
                self.reply(404, {"error": "not found"})
        except psycopg.Error as e:
            self.log_error("DB error: %s", e)
            self.reply(503, {"error": "database unavailable"})

    def do_POST(self):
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
    # 컨테이너 밖에서 접속해야 하므로 0.0.0.0. 외부 공개 여부는 compose.yaml의 ports가 정한다
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
