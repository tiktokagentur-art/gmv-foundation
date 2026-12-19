"""Replaceable ports used by the callback service."""

from __future__ import annotations

from typing import Protocol

from pydantic import SecretStr

from app.tiktok_shop_oauth.models import AuthorizationContext, OAuthTokenSet


class OAuthStateStore(Protocol):
    """One-time OAuth state storage owned by the application boundary."""

    def issue(self, connection_id: str) -> str: ...

    def consume(self, state: str) -> AuthorizationContext | None: ...


class OAuthTokenStore(Protocol):
    """Tenant/connection-separated storage for provider credentials."""

    def save(self, connection_id: str, tokens: OAuthTokenSet) -> None: ...

    def get(self, connection_id: str) -> OAuthTokenSet | None: ...


class CommerceProviderAdapter(Protocol):
    """Provider-neutral authorization operations used by the control plane."""

    def exchange_authorization_code(self, authorization_code: str) -> OAuthTokenSet: ...

    def refresh_access_token(self, refresh_token: SecretStr) -> OAuthTokenSet: ...
