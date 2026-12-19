"""OAuth callback orchestration with no provider-specific control-plane logic."""

from __future__ import annotations

from dataclasses import dataclass

from app.tiktok_shop_oauth.ports import (
    CommerceProviderAdapter,
    OAuthStateStore,
    OAuthTokenStore,
)


class OAuthCallbackError(RuntimeError):
    """Expected callback rejection safe to map to a generic HTTP response."""

    def __init__(self, code: str, status_code: int) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True)
class CallbackResult:
    connection_id: str


class OAuthCallbackService:
    def __init__(
        self,
        *,
        state_store: OAuthStateStore,
        token_store: OAuthTokenStore,
        provider: CommerceProviderAdapter,
    ) -> None:
        self._state_store = state_store
        self._token_store = token_store
        self._provider = provider

    def complete(
        self,
        *,
        state: str | None,
        authorization_code: str | None,
        provider_error: str | None,
    ) -> CallbackResult:
        if state is None:
            raise OAuthCallbackError("invalid_oauth_state", 401)
        context = self._state_store.consume(state)
        if context is None:
            raise OAuthCallbackError("invalid_oauth_state", 401)
        if provider_error is not None or not authorization_code:
            raise OAuthCallbackError("authorization_not_completed", 400)
        try:
            tokens = self._provider.exchange_authorization_code(authorization_code)
        except Exception:
            raise OAuthCallbackError("provider_exchange_failed", 502) from None
        try:
            self._token_store.save(context.connection_id, tokens)
        except Exception:
            raise OAuthCallbackError("token_storage_failed", 503) from None
        return CallbackResult(connection_id=context.connection_id)
