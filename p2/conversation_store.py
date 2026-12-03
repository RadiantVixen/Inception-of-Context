
import sqlite3
from pathlib import Path


class ConversationStore:
    def __init__(self, db_path="/app/data/conversations.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self._initialize()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _initialize(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_session_id
                ON messages(session_id, id)
            """)

    def get_history(self, session_id):
        with self._connect() as connection:
            rows = connection.execute("""
                SELECT role, content
                FROM messages
                WHERE session_id = ?
                ORDER BY id
            """, (session_id,)).fetchall()

        return [
            {"role": role, "content": content}
            for role, content in rows
        ]

    def add_message(self, session_id, role, content):
        with self._connect() as connection:
            connection.execute("""
                INSERT INTO messages (session_id, role, content)
                VALUES (?, ?, ?)
            """, (session_id, role, content))

    def delete_session(self, session_id):
        with self._connect() as connection:
            connection.execute("""
                DELETE FROM messages
                WHERE session_id = ?
            """, (session_id,))
