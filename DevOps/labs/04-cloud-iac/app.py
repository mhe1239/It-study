"""메모 API. GET /live, GET /health, GET /notes, POST /notes"""
import json
import os
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

# 접속 정보(PGHOST, PGUSER, PGDATABASE)는 환경 변수에서 읽는다
DB = "connect_timeout=2"
MAX_BODY = 10_000
INSTANCE = socket.gethostname()  # 어느 서버가 응답했는지 구분한다


def load_password():
    """DB_SECRET_ARN이 있으면 Secrets Manager에서 비밀번호를 읽는다. 권한은 EC2의 IAM 역할이 준다."""
    arn = os.environ.get("DB_SECRET_ARN")
    if arn:
        import boto3

        # shortcut: 시작할 때 한 번만 읽는다. 비밀번호가 교체(기본 7일)되면 앱을 다시 시작해야 한다
        secret = boto3.client("secretsmanager").get_secret_value(SecretId=arn)
        os.environ["PGPASSWORD"] = json.loads(secret["SecretString"])["password"]


def create_table():
    with psycopg.connect(DB) as conn:
        # 여러 서버가 동시에 시작해도 한 대씩 실행한다
        conn.execute("SELECT pg_advisory_xact_lock(4)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS notes ("
            "id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, body text NOT NULL)"
        )


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Instance", INSTANCE)
        self.end_headers()
        self.wfile.write(body)

    def query(self, sql, params=()):
        # shortcut: 요청마다 새로 연결, 동시 요청이 늘면 connection pool로 교체
        with psycopg.connect(DB) as conn:
            return conn.execute(sql, params).fetchall()

    def do_GET(self):
        try:
            if self.path == "/live":  # 프로세스가 응답하는가. DB는 확인하지 않는다
                self.reply(200, {"status": "alive"})
            elif self.path == "/health":  # DB까지 쓸 수 있는가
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
    load_password()
    create_table()
    # 누가 접속할 수 있는지는 보안 그룹이 정한다
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
