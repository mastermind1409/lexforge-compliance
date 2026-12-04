"""Append-only audit logging for LexForge actions."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from lexforge.models.db import Database


class AuditLogger:
    """Records security- and compliance-relevant events to SQLite."""

    def __init__(self, db: Database):
        self.db = db

    def log(
        self,
        username: str,
        role: str,
        action: str,
        target_id: str = "",
        details: str = "",
    ) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (timestamp, username, role, action, target_id, details)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.utcnow().isoformat(),
                    username,
                    role,
                    action,
                    target_id,
                    details,
                ),
            )

    def recent(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
