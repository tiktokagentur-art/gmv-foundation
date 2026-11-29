"""Server-side workload scopes for Portal routes.

Grants are held in process memory and set by the issuer of a test or
operational key. A live key without a grant has no Portal scopes.
``portal.admin`` is not a stand-in for read or write.
"""

from __future__ import annotations

import threading
from collections.abc import Iterable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException

from app.auth import require_workload_credential
from app.credentials import WorkloadSubject

PORTAL_SCOPES = frozenset({"portal.read", "portal.write", "portal.admin"})

_lock = threading.Lock()
_grants: dict[UUID, frozenset[str]] = {}


def grant_scopes(identity_id: UUID, scopes: Iterable[str]) -> None:
    """Replace the Portal scopes of one identity. Unknown names are rejected."""
    granted = frozenset(scopes)
    unknown = granted - PORTAL_SCOPES
    if unknown:
        raise ValueError("unknown portal scope")
    with _lock:
        _grants[identity_id] = granted


def clear_scopes() -> None:
    with _lock:
        _grants.clear()


def scopes_for(identity_id: UUID) -> frozenset[str]:
    with _lock:
        return _grants.get(identity_id, frozenset())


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
