"""Tests for the explicit, manual Portal idempotency cleanup command."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.portal_idempotency_cleanup import cleanup_records


@pytest.fixture
def cleanup_session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE portal_idempotency_keys "
                "(id TEXT PRIMARY KEY, created_at DATETIME NOT NULL)"
            )
        )
    with Session(engine) as session:
        yield session
    engine.dispose()


def _insert(session: Session, record_id: str, created_at: datetime) -> None:
    session.execute(
        text(
            "INSERT INTO portal_idempotency_keys (id, created_at) "
            "VALUES (:id, :created_at)"
        ),
        {
            "id": record_id,
            "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S.%f"),
        },
    )
    session.commit()


def _count(session: Session) -> int:
    return session.execute(
        text("SELECT count(*) FROM portal_idempotency_keys")
    ).scalar_one()


def test_cleanup_defaults_to_dry_run_and_keeps_all_rows(cleanup_session: Session) -> None:
    now = datetime(2026, 12, 14, tzinfo=UTC)
    _insert(cleanup_session, "old", now - timedelta(days=8))
    _insert(cleanup_session, "boundary", now - timedelta(days=7))
    _insert(cleanup_session, "recent", now - timedelta(days=1))

    result = cleanup_records(
        cleanup_session,
        retention_days=7,
        now=now,
    )

    assert result.candidates == 1
    assert result.deleted == 0
    assert _count(cleanup_session) == 3


def test_apply_deletes_only_rows_strictly_older_than_cutoff(
    cleanup_session: Session,
) -> None:
    now = datetime(2026, 12, 14, tzinfo=UTC)
    _insert(cleanup_session, "old", now - timedelta(days=8))
    _insert(cleanup_session, "boundary", now - timedelta(days=7))
    _insert(cleanup_session, "recent", now - timedelta(days=1))

    result = cleanup_records(
        cleanup_session,
        retention_days=7,
        apply=True,
        now=now,
    )

    assert result.candidates == 1
    assert result.deleted == 1
    assert _count(cleanup_session) == 2


@pytest.mark.parametrize("retention_days", [0, -1, True, 1.5])
def test_cleanup_rejects_invalid_retention_window(
    cleanup_session: Session,
    retention_days: int,
) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        cleanup_records(cleanup_session, retention_days=retention_days)


def test_cleanup_requires_timezone_aware_clock(cleanup_session: Session) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        cleanup_records(
            cleanup_session,
            retention_days=7,
            now=datetime(2026, 12, 14),
        )
