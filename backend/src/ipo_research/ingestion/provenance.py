"""Raw artifact caching, SHA-256 provenance tracking, and source manifest export."""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from ipo_research.config import HTTP_HEADERS, MANIFESTS_DIR, RAW_DATA_DIR
from ipo_research.db.models import DataSource


def sha256_bytes(data: bytes) -> str:
    """Compute hex SHA-256 digest for raw payload bytes."""
    return hashlib.sha256(data).hexdigest()


def fetch_and_cache(
    url: str,
    rel_path: str,
    extra_headers: dict[str, str] | None = None,
    timeout: int = 20,
    retries: int = 3,
    force: bool = False,
) -> tuple[Path, bytes, str, datetime]:
    """Download URL to raw cache if absent (or forced) and return (path, bytes, sha256, ts)."""
    dest = RAW_DATA_DIR / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        raw = dest.read_bytes()
        ts = datetime.fromtimestamp(dest.stat().st_mtime, tz=timezone.utc)
        return dest, raw, sha256_bytes(raw), ts

    headers = dict(HTTP_HEADERS)
    if extra_headers:
        headers.update(extra_headers)

    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            dest.write_bytes(raw)
            ts = datetime.now(timezone.utc)
            return dest, raw, sha256_bytes(raw), ts
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise
            last_err = exc
        except Exception as exc:  # noqa: BLE001
            last_err = exc
        time.sleep(0.8 * (attempt + 1))
    assert last_err is not None
    raise last_err


def upsert_data_source(
    db: Session,
    *,
    source_code: str,
    source_name: str,
    provider: str,
    source_url: str,
    retrieval_timestamp: datetime,
    observation_date: str | None = None,
    data_period: str | None = None,
    original_filename: str | None = None,
    sha256_checksum: str | None = None,
    validation_status: str = "verified",
    license_notes: str | None = None,
) -> DataSource:
    """Insert or update a DataSource provenance entry."""
    existing = db.query(DataSource).filter_by(source_code=source_code).one_or_none()
    if existing is None:
        existing = DataSource(
            source_code=source_code,
            source_name=source_name,
            provider=provider,
            source_url=source_url,
            retrieval_timestamp=retrieval_timestamp,
        )
        db.add(existing)
    existing.source_name = source_name
    existing.provider = provider
    existing.source_url = source_url
    existing.retrieval_timestamp = retrieval_timestamp
    existing.observation_date = observation_date
    existing.data_period = data_period
    existing.original_filename = original_filename
    existing.sha256_checksum = sha256_checksum
    existing.validation_status = validation_status
    existing.license_notes = license_notes
    db.flush()
    return existing


def export_source_manifest(db: Session, out_path: Path | None = None) -> Path:
    """Write data/manifests/source_manifest.json from registered DataSource rows."""
    target = out_path or (MANIFESTS_DIR / "source_manifest.json")
    rows = db.query(DataSource).order_by(DataSource.source_code).all()
    payload = [
        {
            "source_code": r.source_code,
            "source_name": r.source_name,
            "provider": r.provider,
            "source_url": r.source_url,
            "retrieval_timestamp": r.retrieval_timestamp.isoformat(),
            "observation_date": r.observation_date,
            "data_period": r.data_period,
            "original_filename": r.original_filename,
            "sha256_checksum": r.sha256_checksum,
            "processing_version": r.processing_version,
            "validation_status": r.validation_status,
            "license_notes": r.license_notes,
        }
        for r in rows
    ]
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target
