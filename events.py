import asyncio
import json
import os
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


class EventManager:
    def __init__(self, db_path=None):
        configured_path = db_path or os.getenv("IOC_EVENTS_DB")
        self.db_path = Path(configured_path) if configured_path else (
            Path(__file__).resolve().parent / "data" / "events.db"
        )
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._clients = {}
        self._clients_lock = threading.Lock()
        self._publish_lock = threading.Lock()
        self._initialize()

    def _connect(self):
        return sqlite3.connect(self.db_path, timeout=30)

    def _initialize(self):
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    source TEXT NOT NULL,
                    event TEXT NOT NULL,
                    data TEXT NOT NULL
                )
            """)
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_events_source_id "
                "ON events(source, id)"
            )
            connection.commit()

    async def subscribe(self):
        queue = asyncio.Queue()
        loop = asyncio.get_running_loop()
        with self._clients_lock:
            self._clients[queue] = loop
        return queue

    def unsubscribe(self, queue):
        with self._clients_lock:
            self._clients.pop(queue, None)

    def record(self, source, event, data):
        if not isinstance(source, str) or not source.strip():
            raise ValueError("Event source must be a non-empty string.")
        if not isinstance(event, str) or not event.strip():
            raise ValueError("Event name must be a non-empty string.")

        encoded_data = json.dumps(data, ensure_ascii=False)
        timestamp = datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z")

        with self._publish_lock:
            with closing(self._connect()) as connection:
                with connection:
                    cursor = connection.execute(
                        """
                        INSERT INTO events (timestamp, source, event, data)
                        VALUES (?, ?, ?, ?)
                        """,
                        (timestamp, source, event, encoded_data)
                    )
                    message = {
                        "id": cursor.lastrowid,
                        "timestamp": timestamp,
                        "source": source,
                        "event": event,
                        "data": data
                    }

            with self._clients_lock:
                clients = list(self._clients.items())

            for queue, loop in clients:
                try:
                    loop.call_soon_threadsafe(queue.put_nowait, message)
                except RuntimeError:
                    self.unsubscribe(queue)

            return message

    async def publish(self, event, data, source="system"):
        return self.record(source, event, data)

    def get_events(self, limit=100, source=None, after_id=None):
        if not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("Event limit must be between 1 and 1000.")
        if after_id is not None and (
            not isinstance(after_id, int) or after_id < 0
        ):
            raise ValueError("Event cursor must be a non-negative integer.")

        clauses = []
        parameters = []
        if source is not None:
            clauses.append("source = ?")
            parameters.append(source)
        if after_id is not None:
            clauses.append("id > ?")
            parameters.append(after_id)

        where_clause = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        ordering = "ASC" if after_id is not None else "DESC"
        parameters.append(limit)

        with closing(self._connect()) as connection:
            rows = connection.execute(
                f"""
                SELECT id, timestamp, source, event, data
                FROM events
                {where_clause}
                ORDER BY id {ordering}
                LIMIT ?
                """,
                parameters
            ).fetchall()

        if after_id is None:
            rows.reverse()

        return [
            {
                "id": row[0],
                "timestamp": row[1],
                "source": row[2],
                "event": row[3],
                "data": json.loads(row[4])
            }
            for row in rows
        ]


event_manager = EventManager()
