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
            """
        )
        self.connection.commit()

    def create_run(self, run_id, project_id, goal, mode, risk_level):
        with self.lock:
            now = utc_now()
            self.connection.execute(
                "INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, project_id, goal, mode, risk_level, "created", now, now),
            )
            self.add_event(run_id, "run_created", {"goal": goal, "mode": mode})
            self.connection.commit()

    def get_run(self, run_id):
        with self.lock:
            row = self.connection.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            return dict(row) if row else None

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
