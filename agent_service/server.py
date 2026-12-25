import json
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .db import Database


class AgentService:
    def __init__(self, database_path):
        self.db = Database(database_path)

    def start_run(self, project_id, payload):
        run_id = "run_" + uuid.uuid4().hex[:12]
        self.db.create_run(
            run_id,
            project_id,
            payload.get("goal", "未指定目标"),
            payload.get("mode", "discovery"),
            payload.get("risk_level", "safe"),
        )
        return self.db.get_run(run_id)


class Handler(BaseHTTPRequestHandler):
    service = None

    def send_json(self, status, body):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        path = urlparse(self.path).path.strip("/").split("/")
        if path == ["health"]:
            return self.send_json(200, {"status": "ok", "service": "tester-knowledge-platform", "project_id": "tester"})
        if len(path) == 3 and path[:2] == ["api", "runs"]:
            run = self.service.db.get_run(path[2])
            return self.send_json(200 if run else 404, run or {"error": "run not found"})
        if len(path) == 4 and path[:2] == ["api", "runs"] and path[3] == "events":
            return self.send_json(200, self.service.db.list_events(path[2]))
        return self.send_json(404, {"error": "route not found"})

    def do_POST(self):
        path = urlparse(self.path).path.strip("/").split("/")
        if len(path) == 4 and path[:2] == ["api", "projects"] and path[3] == "runs":
            return self.send_json(201, self.service.start_run(path[2], self.read_json()))
        if len(path) == 4 and path[:2] == ["api", "runs"] and path[3] in {"pause", "resume", "stop"}:
            run = self.service.db.get_run(path[2])
            if not run:
                return self.send_json(404, {"error": "run not found"})
            status = {"pause": "paused", "resume": "running", "stop": "stopped"}[path[3]]
            self.service.db.update_status(path[2], status)
            return self.send_json(200, self.service.db.get_run(path[2]))
        return self.send_json(404, {"error": "route not found"})

    def log_message(self, *_args):
        pass


def run_server(host="127.0.0.1", port=8787, database_path="data/agent.db"):
    service = AgentService(database_path)
    Handler.service = service
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Tester knowledge platform listening on http://{host}:{port}")
    server.serve_forever()
