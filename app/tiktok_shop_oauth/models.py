"""Provider-neutral OAuth value objects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from pydantic import SecretStr


@dataclass(frozen=True)
class AuthorizationContext:
    """Server-owned mapping carried indirectly by an opaque OAuth state."""

    connection_id: str
    expires_at: datetime


@dataclass(frozen=True)
class OAuthTokenSet:
    """OAuth credentials with secret-bearing fields masked by construction."""

    access_token: SecretStr
    refresh_token: SecretStr
    access_token_expires_at: datetime
    refresh_token_expires_at: datetime
    provider_subject: str
    user_type: int
    granted_scopes: tuple[str, ...]
