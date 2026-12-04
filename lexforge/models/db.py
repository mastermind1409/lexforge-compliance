"""SQLite persistence layer for LexForge."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Iterator, Optional

from lexforge.models.domain import (
    DocumentSection,
    HumanReviewStatus,
    LegalDocument,
    ProofCard,
    TemporalStatus,
)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    username TEXT NOT NULL,
    role TEXT NOT NULL,
    action TEXT NOT NULL,
    target_id TEXT DEFAULT '',
    details TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS legal_documents (
    id TEXT PRIMARY KEY,
    jurisdiction TEXT NOT NULL,
    title TEXT NOT NULL,
    version TEXT NOT NULL,
    official_url TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    ingested_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS document_sections (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    section_ref TEXT NOT NULL,
    title TEXT DEFAULT '',
    text TEXT NOT NULL,
    effective_date TEXT,
    status TEXT NOT NULL,
    commencement_source_url TEXT DEFAULT '',
    commencement_note TEXT DEFAULT '',
    FOREIGN KEY (document_id) REFERENCES legal_documents(id)
);

CREATE TABLE IF NOT EXISTS proof_cards (
    id TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    quote_verified INTEGER NOT NULL,
    interpretation_review_status TEXT NOT NULL,
    reviewed_by TEXT,
    reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS analysis_runs (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    username TEXT NOT NULL,
    product_name TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    demo_mode INTEGER NOT NULL,
    payload_json TEXT NOT NULL
);
"""


class Database:
    """Thin SQLite wrapper with explicit schema initialization."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def save_document(self, doc: LegalDocument) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO legal_documents
                (id, jurisdiction, title, version, official_url, sha256, raw_text, ingested_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc.id,
                    doc.jurisdiction,
                    doc.title,
                    doc.version,
                    doc.official_url,
                    doc.sha256,
                    doc.raw_text,
                    doc.ingested_at.isoformat(),
                ),
            )

    def get_document(self, document_id: str) -> Optional[LegalDocument]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM legal_documents WHERE id = ?", (document_id,)
            ).fetchone()
        if not row:
            return None
        return LegalDocument(
            id=row["id"],
            jurisdiction=row["jurisdiction"],
            title=row["title"],
            version=row["version"],
            official_url=row["official_url"],
            sha256=row["sha256"],
            raw_text=row["raw_text"],
            ingested_at=datetime.fromisoformat(row["ingested_at"]),
        )

    def list_documents(self, jurisdiction: Optional[str] = None) -> list[LegalDocument]:
        with self.connect() as conn:
            if jurisdiction:
                rows = conn.execute(
                    "SELECT * FROM legal_documents WHERE jurisdiction = ? ORDER BY title",
                    (jurisdiction,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM legal_documents ORDER BY jurisdiction, title"
                ).fetchall()
        return [
            LegalDocument(
                id=r["id"],
                jurisdiction=r["jurisdiction"],
                title=r["title"],
                version=r["version"],
                official_url=r["official_url"],
                sha256=r["sha256"],
                raw_text=r["raw_text"],
                ingested_at=datetime.fromisoformat(r["ingested_at"]),
            )
            for r in rows
        ]

    def save_section(self, sec: DocumentSection) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO document_sections
                (id, document_id, jurisdiction, section_ref, title, text,
                 effective_date, status, commencement_source_url, commencement_note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sec.id,
                    sec.document_id,
                    sec.jurisdiction,
                    sec.section_ref,
                    sec.title,
                    sec.text,
                    sec.effective_date.isoformat() if sec.effective_date else None,
                    sec.status.value,
                    sec.commencement_source_url,
                    sec.commencement_note,
                ),
            )

    def list_sections(self, jurisdiction: Optional[str] = None) -> list[DocumentSection]:
        with self.connect() as conn:
            if jurisdiction:
                rows = conn.execute(
                    "SELECT * FROM document_sections WHERE jurisdiction = ?",
                    (jurisdiction,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM document_sections").fetchall()
        return [
            DocumentSection(
                id=r["id"],
                document_id=r["document_id"],
                jurisdiction=r["jurisdiction"],
                section_ref=r["section_ref"],
                title=r["title"],
                text=r["text"],
                effective_date=date.fromisoformat(r["effective_date"])
                if r["effective_date"]
                else None,
                status=TemporalStatus(r["status"]),
                commencement_source_url=r["commencement_source_url"],
                commencement_note=r["commencement_note"],
            )
            for r in rows
        ]

    def save_proof_card(self, card: ProofCard) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO proof_cards
                (id, payload_json, quote_verified, interpretation_review_status, reviewed_by, reviewed_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    card.id,
                    card.model_dump_json(),
                    1 if card.quote_verified else 0,
                    card.interpretation_review_status.value,
                    card.reviewed_by,
                    card.reviewed_at.isoformat() if card.reviewed_at else None,
                ),
            )

    def update_human_review(
        self,
        card_id: str,
        status: HumanReviewStatus,
        reviewer: str,
    ) -> Optional[ProofCard]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM proof_cards WHERE id = ?", (card_id,)
            ).fetchone()
            if not row:
                return None
            card = ProofCard.model_validate_json(row["payload_json"])
            card.interpretation_review_status = status
            card.reviewed_by = reviewer
            card.reviewed_at = datetime.utcnow()
            conn.execute(
                """
                UPDATE proof_cards
                SET payload_json = ?, interpretation_review_status = ?, reviewed_by = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (
                    card.model_dump_json(),
                    status.value,
                    reviewer,
                    card.reviewed_at.isoformat(),
                    card_id,
                ),
            )
            return card

    def save_analysis_run(
        self,
        run_id: str,
        username: str,
        product_name: str,
        as_of_date: date,
        demo_mode: bool,
        payload: dict,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO analysis_runs
                (id, created_at, username, product_name, as_of_date, demo_mode, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    datetime.utcnow().isoformat(),
                    username,
                    product_name,
                    as_of_date.isoformat(),
                    1 if demo_mode else 0,
                    json.dumps(payload, default=str),
                ),
            )
