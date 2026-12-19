"""Manual, explicitly bounded cleanup for expired Portal idempotency records.

This command never runs automatically. A retention window must be supplied for
each invocation, and deletion requires the explicit --apply flag.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.orm import Session

from app.config import database_url
from app.db import open_session


@dataclass(frozen=True)
class CleanupResult:
    cutoff: datetime
    candidates: int
    deleted: int


def cleanup_records(
    session: Session,
    *,
    retention_days: int,
    apply: bool = False,
    now: datetime | None = None,
) -> CleanupResult:
    """Count eligible records, deleting only when explicitly requested.

    The caller must choose the retention window. No implicit default is used.
    Rows exactly on the cutoff are retained; only older rows are eligible.
    """
    if type(retention_days) is not int or retention_days < 1:
        raise ValueError("retention_days must be a positive integer")

    current = now or datetime.now(UTC)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("now must be timezone-aware")

    cutoff = current - timedelta(days=retention_days)
    cutoff_parameter = bindparam("cutoff", type_=DateTime(timezone=True))
    select_statement = text(
        "SELECT count(*) FROM portal_idempotency_keys "
        "WHERE created_at < :cutoff"
    ).bindparams(cutoff_parameter)
    candidates = session.execute(
        select_statement,
        {"cutoff": cutoff},
    ).scalar_one()

    deleted = 0
    if apply:
        delete_statement = text(
            "DELETE FROM portal_idempotency_keys "
            "WHERE created_at < :cutoff"
        ).bindparams(bindparam("cutoff", type_=DateTime(timezone=True)))
        result = session.execute(
            delete_statement,
            {"cutoff": cutoff},
        )
        deleted = result.rowcount or 0
        session.commit()

    return CleanupResult(cutoff=cutoff, candidates=int(candidates), deleted=deleted)


def _positive_integer(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Manually inspect or remove old Portal idempotency records."
    )
    parser.add_argument(
        "--retention-days",
        type=_positive_integer,
        required=True,
        help="Explicit retention window in whole days; there is no default.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Delete eligible rows. Without this flag the command is read-only.",
    )
    args = parser.parse_args(argv)

    url = database_url()
    if url is None:
        parser.error("DATABASE_URL is not configured")

    with open_session(url) as session:
        result = cleanup_records(
            session,
            retention_days=args.retention_days,
            apply=args.apply,
        )

    mode = "apply" if args.apply else "dry-run"
    print(
        f"mode={mode} retention_days={args.retention_days} "
        f"cutoff={result.cutoff.isoformat()} "
        f"candidates={result.candidates} deleted={result.deleted}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
