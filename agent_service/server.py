import json
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .db import Database


class AgentService:
    def __init__(self, database_path):
        self.db = Database(database_path)

    def start_run(self, project_id, payload):
        target = payload.get("target") or {}
        if target.get("platform", "android") != "android" or not target.get("package_name"):
            raise ValueError("target.package_name is required for an Android run")
        run_id = "run_" + uuid.uuid4().hex[:12]
        self.db.create_run(
            run_id,
            project_id,
            payload.get("goal", "未指定目标"),
            payload.get("mode", "discovery"),
            payload.get("risk_level", "safe"),
            target,
        )
        return self.db.get_run(run_id)

    def record(self, project_id, run_id, kind, payload):
        run = self.db.get_run(run_id)
        if not run or run['project_id'] != project_id: raise ValueError('run not found')
        rid = kind.rstrip('s') + '_' + uuid.uuid4().hex[:12]
        if kind == 'observations':
            return self.db.add_record(kind, rid, project_id, run_id, payload)
        if kind == 'knowledge':
            return self.db.add_record(kind, rid, project_id, run_id, payload, kind=payload.get('kind','screen'), status=payload.get('status','observed'))
        if kind == 'expectations':
            return self.db.add_record(kind, rid, project_id, run_id, payload, kind=payload.get('kind','assertion'), status=payload.get('status','candidate'))
        if kind == 'assertions':
            actual, expected = payload.get('actual'), payload.get('expected')
            if 'actual' not in payload or 'expected' not in payload:
                raise ValueError('assertions require actual and expected')
            result = 'inconclusive' if payload.get('expected_source') != 'accepted_expected' else ('passed' if actual == expected else 'failed')
            payload = {**payload, 'result': result}
            return self.db.add_record(kind, rid, project_id, run_id, payload)
        raise ValueError('unsupported record type')


class Handler(BaseHTTPRequestHandler):
    service = None

    def send_json(self, status, body):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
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
        if len(path) == 5 and path[:2] == ["api", "projects"] and path[3] in {"observations","knowledge","expectations","assertions"}:
            return self.send_json(200, self.service.db.list_records(path[3], path[2], path[4]))
        return self.send_json(404, {"error": "route not found"})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        path = urlparse(self.path).path.strip("/").split("/")
        if len(path) == 4 and path[:2] == ["api", "projects"] and path[3] == "runs":
            try:
                return self.send_json(201, self.service.start_run(path[2], self.read_json()))
            except ValueError as exc:
                return self.send_json(400, {"error": str(exc)})
        if len(path) == 4 and path[:2] == ["api", "runs"] and path[3] in {"pause", "resume", "stop"}:
            run = self.service.db.get_run(path[2])
            if not run:
                return self.send_json(404, {"error": "run not found"})
            status = {"pause": "paused", "resume": "running", "stop": "stopped"}[path[3]]
            self.service.db.update_status(path[2], status)
            return self.send_json(200, self.service.db.get_run(path[2]))
        if len(path) == 5 and path[:2] == ["api", "projects"] and path[3] in {"observations","knowledge","expectations","assertions"}:
            try: return self.send_json(201, self.service.record(path[2], path[4], path[3], self.read_json()))
            except ValueError as exc: return self.send_json(400, {"error": str(exc)})
        return self.send_json(404, {"error": "route not found"})

    def log_message(self, *_args):
        pass


def run_server(host="127.0.0.1", port=8787, database_path="data/agent.db"):
    service = AgentService(database_path)
    Handler.service = service
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Tester knowledge platform listening on http://{host}:{port}")
    server.serve_forever()
