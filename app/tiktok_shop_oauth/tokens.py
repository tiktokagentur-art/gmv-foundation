"""Non-persistent token storage used until a protected store is authorized."""

from __future__ import annotations

import threading

from app.tiktok_shop_oauth.models import OAuthTokenSet


class InMemoryOAuthTokenStore:
    """Process-local, connection-separated token store.

    This intentionally does not claim persistence. The port allows replacement by a
    protected tenant-aware store without changing the callback or provider adapter.
    """

    def __init__(self) -> None:
        self._tokens: dict[str, OAuthTokenSet] = {}
        self._lock = threading.Lock()

    def save(self, connection_id: str, tokens: OAuthTokenSet) -> None:
        if not connection_id.strip():
            raise ValueError("connection_id must not be blank")
        with self._lock:
            self._tokens[connection_id] = tokens

    def get(self, connection_id: str) -> OAuthTokenSet | None:
        with self._lock:
            return self._tokens.get(connection_id)
