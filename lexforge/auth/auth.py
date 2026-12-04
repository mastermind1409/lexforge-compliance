"""Password hashing, user management, and role-based access control."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from uuid import uuid4

from lexforge.auth.audit import AuditLogger
from lexforge.models.db import Database
from lexforge.models.domain import Role


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    username: str
    role: Role


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        120_000,
    )
    return f"{salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    candidate = hash_password(password, salt=salt_hex)
    return hmac.compare_digest(candidate, stored_hash)


class AuthService:
    """Handles user creation, login, and role checks."""

    def __init__(self, db: Database, audit: Optional[AuditLogger] = None):
        self.db = db
        self.audit = audit or AuditLogger(db)

    def create_user(self, username: str, password: str, role: Role) -> AuthenticatedUser:
        user_id = str(uuid4())
        pw_hash = hash_password(password)
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, username, role, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, username, role.value, pw_hash, datetime.utcnow().isoformat()),
            )
        self.audit.log(username, role.value, "USER_CREATED", target_id=user_id)
        return AuthenticatedUser(id=user_id, username=username, role=role)

    def ensure_demo_users(self) -> None:
        """Seed standard demo accounts if no users exist yet."""
        with self.db.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count > 0:
            return
        self.create_user("admin", "admin123!", Role.ADMIN)
        self.create_user("lawyer", "lawyer123!", Role.LEGAL_REVIEWER)
        self.create_user("developer", "dev123!", Role.DEVELOPER)
        self.create_user("viewer", "viewer123!", Role.VIEWER)

    def authenticate(self, username: str, password: str) -> Optional[AuthenticatedUser]:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT id, username, role, password_hash FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            self.audit.log(username, "unknown", "LOGIN_FAILED")
            return None
        user = AuthenticatedUser(
            id=row["id"], username=row["username"], role=Role(row["role"])
        )
        self.audit.log(user.username, user.role.value, "LOGIN_SUCCESS")
        return user

    @staticmethod
    def can_upload_documents(user: AuthenticatedUser) -> bool:
        return user.role in {Role.ADMIN, Role.LEGAL_REVIEWER}

    @staticmethod
    def can_review_interpretations(user: AuthenticatedUser) -> bool:
        return user.role in {Role.ADMIN, Role.LEGAL_REVIEWER}

    @staticmethod
    def can_run_analysis(user: AuthenticatedUser) -> bool:
        return user.role in {Role.ADMIN, Role.LEGAL_REVIEWER, Role.DEVELOPER}
