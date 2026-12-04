"""Official corpus loader and secure user upload handler (PyMuPDF + SHA-256)."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Optional
from uuid import uuid4

from lexforge.auth.audit import AuditLogger
from lexforge.models.db import Database
from lexforge.models.domain import DocumentSection, LegalDocument, TemporalStatus

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    return re.sub(r"[^A-Za-z0-9._-]", "_", base)


def _extract_section_blocks(raw_text: str) -> dict[str, str]:
    """Parse `[Section Ref]` blocks from curated corpus text."""
    pattern = re.compile(r"^\[(.+?)\]\s*$", re.MULTILINE)
    matches = list(pattern.finditer(raw_text))
    blocks: dict[str, str] = {}
    for idx, m in enumerate(matches):
        ref = m.group(1).strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_text)
        blocks[ref] = raw_text[start:end].strip()
    return blocks


def load_corpus_from_manifest(corpus_dir: Path, db: Database) -> int:
    """Load official legal texts and commencement metadata from manifests.json."""
    manifest_path = corpus_dir / "manifests.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Corpus manifest not found: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    loaded_count = 0

    for item in manifest.get("documents", []):
        file_path = corpus_dir / item["file"]
        raw_bytes = file_path.read_bytes()
        raw_text = raw_bytes.decode("utf-8")

        doc = LegalDocument(
            id=item["id"],
            jurisdiction=item["jurisdiction"],
            title=item["title"],
            version=item["version"],
            official_url=item["official_url"],
            sha256=_sha256_bytes(raw_bytes),
            raw_text=raw_text,
        )
        db.save_document(doc)
        loaded_count += 1

        blocks = _extract_section_blocks(raw_text)
        for sec_meta in item.get("sections", []):
            ref = sec_meta["section_ref"]
            sec_text = blocks.get(ref, "")
            eff_raw = sec_meta.get("effective_date")
            sec = DocumentSection(
                id=f"{doc.id}::{ref}",
                document_id=doc.id,
                jurisdiction=doc.jurisdiction,
                section_ref=ref,
                title=sec_meta.get("title", ""),
                text=sec_text,
                effective_date=date.fromisoformat(eff_raw) if eff_raw else None,
                status=TemporalStatus(sec_meta.get("status", "unknown")),
                commencement_source_url=sec_meta.get("commencement_source_url", ""),
                commencement_note=sec_meta.get("commencement_note", ""),
            )
            db.save_section(sec)

    return loaded_count


def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from PDF bytes using PyMuPDF (fitz)."""
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise RuntimeError(
            "PyMuPDF (pymupdf) is required to parse PDF uploads."
        ) from exc

    doc = fitz.open(stream=file_bytes, filetype="pdf")
    pages = [page.get_text("text") for page in doc]
    doc.close()
    return "\n".join(pages).strip()


def ingest_uploaded_file(
    filename: str,
    file_bytes: bytes,
    jurisdiction: str,
    title: str,
    version: str,
    official_url: str,
    uploads_dir: Path,
    db: Database,
    audit: AuditLogger,
    username: str,
    role: str,
    max_mb: int = 10,
) -> LegalDocument:
    """Validate, store, and index a user-uploaded legal document."""
    safe_name = _sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        audit.log(username, role, "UPLOAD_REJECTED", details=f"Disallowed extension: {ext}")
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}")

    if len(file_bytes) > max_mb * 1024 * 1024:
        audit.log(username, role, "UPLOAD_REJECTED", details=f"File exceeds {max_mb} MB limit")
        raise ValueError(f"File exceeds maximum allowed size of {max_mb} MB.")

    if not file_bytes:
        audit.log(username, role, "UPLOAD_REJECTED", details="Empty file")
        raise ValueError("Uploaded file is empty.")

    if ext == ".pdf":
        raw_text = extract_pdf_text(file_bytes)
    else:
        raw_text = file_bytes.decode("utf-8", errors="replace").strip()

    if len(raw_text) < 20:
        audit.log(username, role, "UPLOAD_REJECTED", details="Extracted text too short")
        raise ValueError("Uploaded document contains no extractable text.")

    uploads_dir.mkdir(parents=True, exist_ok=True)
    dest = uploads_dir / f"{uuid4().hex[:8]}_{safe_name}"
    dest.write_bytes(file_bytes)

    doc = LegalDocument(
        id=f"upload-{uuid4().hex[:12]}",
        jurisdiction=jurisdiction.upper(),
        title=title.strip() or safe_name,
        version=version.strip() or "User Uploaded",
        official_url=official_url.strip() or f"file://{dest.name}",
        sha256=_sha256_bytes(file_bytes),
        raw_text=raw_text,
    )
    db.save_document(doc)

    # Store as a single searchable section if no bracketed sections exist
    sec = DocumentSection(
        id=f"{doc.id}::full",
        document_id=doc.id,
        jurisdiction=doc.jurisdiction,
        section_ref="Uploaded Document",
        title=doc.title,
        text=raw_text[:8000],
        effective_date=None,
        status=TemporalStatus.UNKNOWN,
        commencement_note="Uploaded by user; commencement date unverified.",
    )
    db.save_section(sec)
    audit.log(username, role, "DOCUMENT_UPLOADED", target_id=doc.id, details=safe_name)
    return doc
