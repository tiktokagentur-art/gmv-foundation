"""Unit tests for state, token storage, and the TikTok Shop adapter."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import SecretStr

from app.tiktok_shop_oauth.adapter import (
    REFRESH_ENDPOINT,
    TOKEN_ENDPOINT,
    ProviderExchangeError,
    TikTokShopApiAdapter,
)
from app.tiktok_shop_oauth.models import OAuthTokenSet
from app.tiktok_shop_oauth.state import InMemoryOAuthStateStore
from app.tiktok_shop_oauth.tokens import InMemoryOAuthTokenStore

NOW = datetime(2030, 1, 1, tzinfo=UTC)


class RecordingTransport:
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.calls: list[tuple[str, dict[str, str], float]] = []

    def get_json(self, url, parameters, *, timeout):
        self.calls.append((url, dict(parameters), timeout))
        return self.response


def token_response() -> dict[str, Any]:
    return {
        "code": 0,
        "message": "Success",
        "data": {
            "access_token": "fictional-access-token",
            "refresh_token": "fictional-refresh-token",
            "access_token_expire_in": 2_000_000_000,
            "refresh_token_expire_in": 2_100_000_000,
            "open_id": "fictional-provider-subject",
            "user_type": 0,
            "granted_scopes": ["seller.authorization.info"],
        },
    }


def test_state_is_opaque_single_use_and_not_stored_in_plaintext() -> None:
    store = InMemoryOAuthStateStore(now=lambda: NOW)

    state = store.issue("sandbox-shop-a")
    context = store.consume(state)

    assert len(state) >= 43
    assert state not in repr(store._states)
    assert context is not None
    assert context.connection_id == "sandbox-shop-a"
    assert store.consume(state) is None
    assert store.consume("different-state") is None


def test_expired_state_is_rejected() -> None:
    clock = [NOW]
    store = InMemoryOAuthStateStore(ttl=timedelta(seconds=30), now=lambda: clock[0])
    state = store.issue("sandbox-shop-a")

    clock[0] += timedelta(seconds=30)

    assert store.consume(state) is None


def test_token_store_separates_connections() -> None:
    store = InMemoryOAuthTokenStore()
    first = parsed_tokens("first")
    second = parsed_tokens("second")

    store.save("sandbox-shop-a", first)
    store.save("sandbox-shop-b", second)

    assert store.get("sandbox-shop-a") is first
    assert store.get("sandbox-shop-b") is second
    assert store.get("sandbox-shop-c") is None


def test_adapter_exchanges_code_via_official_endpoint() -> None:
    transport = RecordingTransport(token_response())
    adapter = TikTokShopApiAdapter(
        app_key="fictional-app-key",
        app_secret=SecretStr("fictional-app-secret"),
        transport=transport,
    )

    tokens = adapter.exchange_authorization_code("fictional-authorization-code")

    assert transport.calls == [
        (
            TOKEN_ENDPOINT,
            {
                "app_key": "fictional-app-key",
                "app_secret": "fictional-app-secret",
                "auth_code": "fictional-authorization-code",
                "grant_type": "authorized_code",
            },
            10.0,
        )
    ]
    assert tokens.provider_subject == "fictional-provider-subject"
    assert tokens.user_type == 0
    assert tokens.granted_scopes == ("seller.authorization.info",)
    assert "fictional-access-token" not in repr(tokens)


def test_adapter_refreshes_via_official_endpoint() -> None:
    transport = RecordingTransport(token_response())
    adapter = TikTokShopApiAdapter(
        app_key="fictional-app-key",
        app_secret=SecretStr("fictional-app-secret"),
        transport=transport,
    )

    adapter.refresh_access_token(SecretStr("fictional-refresh-token"))

    assert transport.calls[0][0] == REFRESH_ENDPOINT
    assert transport.calls[0][1]["grant_type"] == "refresh_token"
    assert transport.calls[0][1]["refresh_token"] == "fictional-refresh-token"


@pytest.mark.parametrize(
    "response",
    (
        {"code": 36004004, "message": "Invalid auth code"},
        {"code": 0, "data": {}},
        {"code": 0, "data": {"access_token": "fictional"}},
    ),
)
def test_adapter_rejects_provider_errors_without_exposing_payload(response) -> None:
    transport = RecordingTransport(response)
    adapter = TikTokShopApiAdapter(
        app_key="fictional-app-key",
        app_secret=SecretStr("fictional-app-secret"),
        transport=transport,
    )

    with pytest.raises(ProviderExchangeError) as caught:
        adapter.exchange_authorization_code("fictional-authorization-code")

    assert "fictional-authorization-code" not in str(caught.value)
    assert "fictional-app-secret" not in str(caught.value)


def parsed_tokens(label: str) -> OAuthTokenSet:
    return OAuthTokenSet(
        access_token=SecretStr(f"fictional-{label}-access"),
        refresh_token=SecretStr(f"fictional-{label}-refresh"),
        access_token_expires_at=NOW + timedelta(hours=1),
        refresh_token_expires_at=NOW + timedelta(days=30),
        provider_subject=f"fictional-{label}-subject",
        user_type=0,
        granted_scopes=(),
    )
