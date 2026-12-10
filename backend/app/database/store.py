import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, created TEXT NOT NULL, payload TEXT NOT NULL)"
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)"
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS documents (key TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS conversation (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)"
            )

    def document(self, key, default=None):
        with self.connect() as connection:
            row = connection.execute("SELECT payload FROM documents WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def save_document(self, key, value):
        with self.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO documents(key,payload) VALUES (?,?)", (key, json.dumps(value))
            )

    def conversation(self):
        with self.connect() as connection:
            rows = connection.execute("SELECT payload FROM conversation ORDER BY id").fetchall()
        return [json.loads(row[0]) for row in rows]

    def add_message(self, role, text, source="system"):
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO conversation(payload) VALUES (?)",
                (json.dumps({"role": role, "text": text[:6000], "source": source}),),
            )
            connection.execute(
                "DELETE FROM conversation WHERE id NOT IN (SELECT id FROM conversation ORDER BY id DESC LIMIT 40)"
            )

    def clear_conversation(self):
        with self.connect() as connection:
            connection.execute("DELETE FROM conversation")

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def save_documents(self, values):
        with self.connect() as connection:
            connection.executemany(
                "INSERT OR REPLACE INTO documents(key,payload) VALUES (?,?)",
                [(key, json.dumps(value)) for key, value in values.items()],
            )

    def save(self, kind, payload):
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO history(kind,created,payload) VALUES (?,?,?)",
                (kind, datetime.now(UTC).isoformat(), json.dumps(payload)),
            )
            connection.execute(
                "DELETE FROM history WHERE id NOT IN (SELECT id FROM history ORDER BY id DESC LIMIT 200)"
            )
            return cursor.lastrowid

    def history(self, kind):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id,created,payload FROM history WHERE kind=? ORDER BY id DESC LIMIT 100", (kind,)
            ).fetchall()
        return [{"id": row[0], "created": row[1], "result": json.loads(row[2])} for row in rows]

    def settings(self):
        with self.connect() as connection:
            row = connection.execute("SELECT payload FROM settings WHERE id=1").fetchone()
        return json.loads(row[0]) if row else {}

    def save_settings(self, settings):
        with self.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO settings(id,payload) VALUES (1,?)", (json.dumps(settings),)
            )
