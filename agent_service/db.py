import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # The HTTP server handles requests in worker threads. A lock keeps the
        # first shell safe while still allowing the service to serve requests.
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.lock = threading.RLock()
        self.connection.row_factory = sqlite3.Row
        self.initialize()

    def initialize(self):
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                goal TEXT NOT NULL,
                mode TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                target_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS observations (observation_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS knowledge (knowledge_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS expectations (expectation_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS assertions (assertion_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, run_id TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            """
        )
        # Backward-compatible migration for databases created by the shell.
        columns = {row[1] for row in self.connection.execute("PRAGMA table_info(runs)").fetchall()}
        if "target_json" not in columns:
            self.connection.execute("ALTER TABLE runs ADD COLUMN target_json TEXT NOT NULL DEFAULT '{}'")
        self.connection.commit()

    def create_run(self, run_id, project_id, goal, mode, risk_level, target=None):
        with self.lock:
            now = utc_now()
            self.connection.execute(
                "INSERT INTO runs(run_id, project_id, goal, mode, risk_level, target_json, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, project_id, goal, mode, risk_level, json.dumps(target or {}, ensure_ascii=False), "created", now, now),
            )
            self.add_event(run_id, "run_created", {"goal": goal, "mode": mode})
            self.connection.commit()

    def get_run(self, run_id):
        with self.lock:
            row = self.connection.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            if not row:
                return None
            result = dict(row)
            result["target"] = json.loads(result.pop("target_json", "{}"))
            return result

    def list_events(self, run_id):
        with self.lock:
            rows = self.connection.execute(
                "SELECT event_id, run_id, event_type, payload, created_at FROM events WHERE run_id = ? ORDER BY event_id",
                (run_id,),
            ).fetchall()
            return [dict(row) | {"payload": json.loads(row["payload"])} for row in rows]

    def update_status(self, run_id, status):
        with self.lock:
            self.connection.execute(
                "UPDATE runs SET status = ?, updated_at = ? WHERE run_id = ?",
                (status, utc_now(), run_id),
            )
            self.add_event(run_id, "status_changed", {"status": status})
            self.connection.commit()

    def add_event(self, run_id, event_type, payload):
        self.connection.execute(
            "INSERT INTO events(run_id, event_type, payload, created_at) VALUES (?, ?, ?, ?)",
            (run_id, event_type, json.dumps(payload, ensure_ascii=False), utc_now()),
        )

    def add_record(self, table, record_id, project_id, run_id, payload, **fields):
        with self.lock:
            now = utc_now(); cols = [table[:-1] + '_id', 'project_id', 'run_id']
            vals = [record_id, project_id, run_id]
            if table in {'knowledge','expectations'}:
                cols += ['kind','status']; vals += [fields['kind'], fields['status']]
            cols += ['payload','created_at']; vals += [json.dumps(payload, ensure_ascii=False), now]
            self.connection.execute(f"INSERT INTO {table}({','.join(cols)}) VALUES ({','.join('?' for _ in vals)})", vals)
            self.connection.commit()
            return {'id': record_id, 'project_id': project_id, 'run_id': run_id, **fields, 'payload': payload, 'created_at': now}

    def list_records(self, table, project_id, run_id):
        with self.lock:
            rows = self.connection.execute(f"SELECT * FROM {table} WHERE project_id=? AND run_id=? ORDER BY created_at", (project_id, run_id)).fetchall()
            return [{**dict(r), 'payload': json.loads(r['payload'])} for r in rows]
