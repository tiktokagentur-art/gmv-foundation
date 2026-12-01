"""HTTP integration tests for the TikTok Shop OAuth callback."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app
from app.tiktok_shop_oauth.models import OAuthTokenSet
from app.tiktok_shop_oauth.router import get_oauth_service
from app.tiktok_shop_oauth.service import OAuthCallbackService
from app.tiktok_shop_oauth.state import InMemoryOAuthStateStore
from app.tiktok_shop_oauth.tokens import InMemoryOAuthTokenStore

NOW = datetime(2030, 1, 1, tzinfo=UTC)


class FakeProvider:
    def __init__(self, *, failure: Exception | None = None) -> None:
        self.failure = failure
        self.codes: list[str] = []
        self.tokens = OAuthTokenSet(
            access_token=SecretStr("fictional-access-token"),
            refresh_token=SecretStr("fictional-refresh-token"),
            access_token_expires_at=NOW + timedelta(hours=1),
            refresh_token_expires_at=NOW + timedelta(days=30),
            provider_subject="fictional-provider-subject",
            user_type=0,
            granted_scopes=("seller.authorization.info",),
        )

    def exchange_authorization_code(self, authorization_code: str) -> OAuthTokenSet:
        self.codes.append(authorization_code)
        if self.failure is not None:
            raise self.failure
        return self.tokens

    def refresh_access_token(self, refresh_token: SecretStr) -> OAuthTokenSet:
        return self.tokens


@pytest.fixture
def oauth_fixture():
    state_store = InMemoryOAuthStateStore(now=lambda: NOW)
    token_store = InMemoryOAuthTokenStore()
    provider = FakeProvider()
    service = OAuthCallbackService(
        state_store=state_store,
        token_store=token_store,
        provider=provider,
    )
    application = create_app()
    application.dependency_overrides[get_oauth_service] = lambda: service
    with TestClient(application) as client:
        yield client, state_store, token_store, provider


def test_callback_consumes_state_and_stores_tokens(oauth_fixture, capsys) -> None:
    client, state_store, token_store, provider = oauth_fixture
    state = state_store.issue("sandbox-shop-a")

    response = client.get(
        "/auth/tiktok-shop/callback",
        params={"state": state, "code": "fictional-authorization-code"},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "connected", "connection_id": "sandbox-shop-a"}
    assert provider.codes == ["fictional-authorization-code"]
    assert token_store.get("sandbox-shop-a") is provider.tokens
    assert state not in response.text
    assert "fictional-authorization-code" not in response.text
    assert "fictional-access-token" not in response.text
    captured = capsys.readouterr()
    assert state not in captured.err
    assert "fictional-authorization-code" not in captured.err


@pytest.mark.parametrize("params", ({}, {"state": "wrong"}, {"code": "fictional-code"}))
def test_callback_rejects_missing_or_mismatched_state(oauth_fixture, params) -> None:
    client, _state_store, token_store, provider = oauth_fixture

    response = client.get("/auth/tiktok-shop/callback", params=params)

    assert response.status_code == 401
    assert response.json() == {"error": "invalid_oauth_state"}
    assert provider.codes == []
    assert token_store.get("sandbox-shop-a") is None


def test_callback_rejects_replayed_state(oauth_fixture) -> None:
    client, state_store, _token_store, provider = oauth_fixture
    state = state_store.issue("sandbox-shop-a")
    params = {"state": state, "code": "fictional-authorization-code"}

    assert client.get("/auth/tiktok-shop/callback", params=params).status_code == 200
    replay = client.get("/auth/tiktok-shop/callback", params=params)

    assert replay.status_code == 401
    assert replay.json() == {"error": "invalid_oauth_state"}
    assert provider.codes == ["fictional-authorization-code"]


def test_callback_rejects_expired_state() -> None:
    clock = [NOW]
    state_store = InMemoryOAuthStateStore(
        ttl=timedelta(seconds=30),
        now=lambda: clock[0],
    )
    provider = FakeProvider()
    service = OAuthCallbackService(
        state_store=state_store,
        token_store=InMemoryOAuthTokenStore(),
        provider=provider,
    )
    application = create_app()
    application.dependency_overrides[get_oauth_service] = lambda: service
    state = state_store.issue("sandbox-shop-a")
    clock[0] += timedelta(seconds=30)

    with TestClient(application) as client:
        response = client.get(
            "/auth/tiktok-shop/callback",
            params={"state": state, "code": "fictional-authorization-code"},
        )

    assert response.status_code == 401
    assert response.json() == {"error": "invalid_oauth_state"}
    assert provider.codes == []


def test_callback_consumes_state_on_provider_denial(oauth_fixture) -> None:
    client, state_store, _token_store, provider = oauth_fixture
    state = state_store.issue("sandbox-shop-a")

    denied = client.get(
        "/auth/tiktok-shop/callback",
        params={"state": state, "error": "fictional-user-denied"},
    )
    replay = client.get(
        "/auth/tiktok-shop/callback",
        params={"state": state, "code": "fictional-authorization-code"},
    )

    assert denied.status_code == 400
    assert denied.json() == {"error": "authorization_not_completed"}
    assert replay.status_code == 401
    assert provider.codes == []


def test_callback_returns_generic_provider_failure(oauth_fixture) -> None:
    client, state_store, token_store, provider = oauth_fixture
    provider.failure = RuntimeError("fictional-sensitive-provider-detail")
    state = state_store.issue("sandbox-shop-a")

    response = client.get(
        "/auth/tiktok-shop/callback",
        params={"state": state, "code": "fictional-authorization-code"},
    )

    assert response.status_code == 502
    assert response.json() == {"error": "provider_exchange_failed"}
    assert "fictional-sensitive-provider-detail" not in response.text
    assert token_store.get("sandbox-shop-a") is None


def test_callback_fails_closed_when_credentials_are_unset(monkeypatch) -> None:
    monkeypatch.delenv("TIKTOK_SHOP_APP_KEY", raising=False)
    monkeypatch.delenv("TIKTOK_SHOP_APP_SECRET", raising=False)
    application = create_app()

    with TestClient(application) as client:
        response = client.get(
            "/auth/tiktok-shop/callback",
            params={"state": "fictional-state", "code": "fictional-code"},
        )

    assert response.status_code == 503
    assert response.json() == {"error": "oauth_not_configured"}
