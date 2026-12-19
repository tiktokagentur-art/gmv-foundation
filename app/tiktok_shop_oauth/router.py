"""FastAPI boundary for the TikTok Shop OAuth callback."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

import app.config as config
from app.tiktok_shop_oauth.adapter import TikTokShopApiAdapter
from app.tiktok_shop_oauth.log_safety import install_oauth_query_log_filter
from app.tiktok_shop_oauth.service import OAuthCallbackError, OAuthCallbackService
from app.tiktok_shop_oauth.state import InMemoryOAuthStateStore
from app.tiktok_shop_oauth.tokens import InMemoryOAuthTokenStore

router = APIRouter(prefix="/auth/tiktok-shop", tags=["tiktok-shop-oauth"])

install_oauth_query_log_filter()

_state_store = InMemoryOAuthStateStore()
_token_store = InMemoryOAuthTokenStore()


def get_state_store() -> InMemoryOAuthStateStore:
    """Return the state port used by the authorization initiator and callback."""
    return _state_store


def get_token_store() -> InMemoryOAuthTokenStore:
    """Return the replaceable non-persistent token port."""
    return _token_store


def get_oauth_service() -> OAuthCallbackService | None:
    try:
        settings = config.tiktok_shop_oauth_settings()
    except config.ConfigurationError:
        return None
    return OAuthCallbackService(
        state_store=get_state_store(),
        token_store=get_token_store(),
        provider=TikTokShopApiAdapter(
            app_key=settings.app_key,
            app_secret=settings.app_secret,
        ),
    )


@router.get("/callback", response_model=None)
def oauth_callback(
    service: Annotated[OAuthCallbackService | None, Depends(get_oauth_service)],
    state: Annotated[str | None, Query()] = None,
    code: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
) -> JSONResponse:
    """Consume state once, exchange the code, and store tokens server-side."""
    # App creation replaces root handlers, so repeat the idempotent install here.
    install_oauth_query_log_filter()
    if service is None:
        return _error("oauth_not_configured", 503)
    try:
        result = service.complete(
            state=state,
            authorization_code=code,
            provider_error=error,
        )
    except OAuthCallbackError as exc:
        return _error(exc.code, exc.status_code)
    return JSONResponse(
        status_code=200,
        content={"status": "connected", "connection_id": result.connection_id},
    )


def _error(code: str, status_code: int) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": code})
