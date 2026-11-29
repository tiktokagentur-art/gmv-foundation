"""Server-side workload scopes for Portal routes.

Scopes live in ``portal_workload_scopes``, one row per ``credentials.identity_id``
and scope (ADR-0008, docs/IDENTITY_MODEL.md). An identity without a row has no
scope and every Portal route answers 403. This module only reads. Nothing here,
in a migration or in a seed grants a scope to a real key; an operator grants
scopes out of band. ``portal.admin`` does not stand in for read or write.
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.auth import require_workload_credential
from app.config import database_url
from app.credentials import WorkloadSubject
from app.db import open_session, portal_workload_scopes

logger = logging.getLogger(__name__)

PORTAL_SCOPES = frozenset({"portal.read", "portal.write", "portal.admin"})


def scopes_for(identity_id: uuid.UUID) -> frozenset[str]:
    """Return the granted Portal scopes. A store failure is a 500, never a grant."""
    url = database_url()
    if url is None:
        raise HTTPException(status_code=500)
    try:
        with open_session(url) as session:
            rows = session.execute(
                select(portal_workload_scopes.c.scope).where(
                    portal_workload_scopes.c.identity_id == identity_id
                )
            ).scalars()
            return frozenset(rows) & PORTAL_SCOPES
    except SQLAlchemyError as exc:
        error_type = type(exc).__name__
        logger.error("portal scope lookup failed", extra={"error_type": error_type})
        raise HTTPException(status_code=500) from None


def require_scope(scope: str):
    """Authenticate the caller and require exactly this documented scope."""
    if scope not in PORTAL_SCOPES:
        raise ValueError("unknown portal scope")

    def dependency(
        subject: Annotated[WorkloadSubject, Depends(require_workload_credential)],
    ) -> WorkloadSubject:
        if scope not in scopes_for(subject.identity_id):
            raise HTTPException(status_code=403)
        return subject

    return dependency
