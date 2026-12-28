"""Persist only instance trust and task locators, never task progress."""

import contextlib
import os
from pathlib import Path
import sqlite3

from config import ConnectionError


class Registry:
    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("BCLA_CLIENT_STATE") or "~/.local/state/bcla/client.sqlite3").expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS instances (server_id TEXT PRIMARY KEY, instance_id TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS routes (server_id TEXT NOT NULL, instance_id TEXT NOT NULL,
                    task_id TEXT NOT NULL, PRIMARY KEY(server_id, instance_id, task_id));
                CREATE TABLE IF NOT EXISTS creates (request_key TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
                    server_id TEXT NOT NULL, instance_id TEXT NOT NULL);
            """)
        self.path.chmod(0o600)

    @contextlib.contextmanager
    def connect(self):
        with sqlite3.connect(self.path, timeout=30) as db:
            yield db

    def trust(self, name, instance, accept=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT instance_id FROM instances WHERE server_id=?", (name,)).fetchone()
            if row and row[0] != instance and accept != instance:
                raise ConnectionError("INSTANCE_CHANGED", "Service identity changed; explicitly confirm the new instance UUID")
            db.execute("INSERT OR REPLACE INTO instances VALUES (?, ?)", (name, instance))

    def bind(self, name, instance, task):
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO routes VALUES (?, ?, ?)", (name, instance, task))

    def creation(self, key, fingerprint, name=None, instance=None, reserve=False):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT fingerprint, server_id, instance_id FROM creates WHERE request_key=?", (key,)).fetchone()
            if row:
                if row[0] != fingerprint or (name and name != row[1]) or (instance and instance != row[2]):
                    raise ConnectionError("CREATE_BINDING_CONFLICT", "Creation request_key is already bound to different inputs/server")
                return row[1], row[2]
            if reserve:
                db.execute("INSERT INTO creates VALUES (?, ?, ?, ?)", (key, fingerprint, name, instance))
        return name, instance

    def resolve(self, task, name=None, expected=None):
        with self.connect() as db:
            rows = db.execute("SELECT server_id, instance_id FROM routes WHERE task_id=?", (task,)).fetchall()
        if not rows:
            return name, expected
        if name:
            selected = [(s, i) for s, i in rows if s == name and (expected is None or expected == i)]
            if len(selected) != 1:
                raise ConnectionError("TASK_BINDING_CONFLICT", "The supplied server/instance does not uniquely match this task's binding")
            return selected[0]
        instances = set(rows)
        if len(instances) != 1:
            raise ConnectionError("TASK_SERVER_REQUIRED", "Task exists in multiple bindings; specify its server and instance")
        result = next(iter(instances))
        if expected and expected != result[1]:
            raise ConnectionError("TASK_BINDING_CONFLICT", "Task instance does not match")
        return result
