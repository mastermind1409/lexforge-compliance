"""Tests for authentication, RBAC roles, and append-only audit log."""

from pathlib import Path

from lexforge.auth.audit import AuditLogger
from lexforge.auth.auth import AuthService
from lexforge.models.db import Database
from lexforge.models.domain import Role


def test_auth_roles_and_audit_log(tmp_path: Path) -> None:
    db = Database(tmp_path / "auth.db")
    audit = AuditLogger(db)
    auth = AuthService(db, audit)
    auth.ensure_demo_users()

    lawyer = auth.authenticate("lawyer", "lawyer123!")
    assert lawyer is not None
    assert lawyer.role == Role.LEGAL_REVIEWER
    assert auth.can_review_interpretations(lawyer) is True
    assert auth.can_upload_documents(lawyer) is True

    dev = auth.authenticate("developer", "dev123!")
    assert dev is not None
    assert auth.can_review_interpretations(dev) is False
    assert auth.can_run_analysis(dev) is True

    bad = auth.authenticate("lawyer", "wrong-password")
    assert bad is None

    logs = audit.recent(10)
    actions = [entry["action"] for entry in logs]
    assert "LOGIN_SUCCESS" in actions
    assert "LOGIN_FAILED" in actions
