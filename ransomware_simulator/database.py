from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from threading import Lock


@dataclass(frozen=True)
class EventRecord:
    timestamp: str
    event_type: str
    description: str


class EventDatabase:
    """SQLite event store for attack timeline logs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    description TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def log_event(self, event_type: str, description: str) -> None:
        stamp = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO events (timestamp, event_type, description) VALUES (?, ?, ?)",
                    (stamp, event_type, description),
                )
                conn.commit()

    def recent_events(self, limit: int = 200) -> list[EventRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT timestamp, event_type, description
                FROM events
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            EventRecord(
                timestamp=row["timestamp"],
                event_type=row["event_type"],
                description=row["description"],
            )
            for row in rows
        ]

    def clear(self) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute("DELETE FROM events")
                conn.commit()
