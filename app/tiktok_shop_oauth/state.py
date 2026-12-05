"""Opaque, single-use OAuth state management."""

from __future__ import annotations

import hashlib
import secrets
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from app.tiktok_shop_oauth.models import AuthorizationContext


class InMemoryOAuthStateStore:
    """Process-local state store for the non-persistent staging foundation.

    Plaintext state values are returned once and never retained. The stored SHA-256
    digest is sufficient because every state contains 256 bits of randomness.
    """

    def __init__(
        self,
        *,
        ttl: timedelta = timedelta(minutes=10),
        now: Callable[[], datetime] | None = None,
    ) -> None:
        if ttl <= timedelta(0):
            raise ValueError("OAuth state TTL must be positive")
        self._ttl = ttl
        self._now = now or (lambda: datetime.now(UTC))
        self._states: dict[bytes, AuthorizationContext] = {}
        self._lock = threading.Lock()

    def issue(self, connection_id: str) -> str:
        if not connection_id.strip():
            raise ValueError("connection_id must not be blank")
        state = secrets.token_urlsafe(32)
        context = AuthorizationContext(
            connection_id=connection_id,
            expires_at=self._now() + self._ttl,
        )
        with self._lock:
            self._states[self._digest(state)] = context
            self._purge_expired_locked()
        return state

    def consume(self, state: str) -> AuthorizationContext | None:
        if not state:
            return None
        with self._lock:
            context = self._states.pop(self._digest(state), None)
        if context is None or context.expires_at <= self._now():
            return None
        return context

    def _purge_expired_locked(self) -> None:
        now = self._now()
        expired = [digest for digest, value in self._states.items() if value.expires_at <= now]
        for digest in expired:
            self._states.pop(digest, None)

    @staticmethod
    def _digest(state: str) -> bytes:
        return hashlib.sha256(state.encode("utf-8")).digest()
