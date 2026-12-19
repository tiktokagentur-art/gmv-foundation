"""TikTok Shop implementation of the provider-neutral OAuth adapter."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import SecretStr

from app.tiktok_shop_oauth.models import OAuthTokenSet

TOKEN_ENDPOINT = "https://auth.tiktok-shops.com/api/v2/token/get"
REFRESH_ENDPOINT = "https://auth.tiktok-shops.com/api/v2/token/refresh"


class ProviderExchangeError(RuntimeError):
    """A provider request failed without exposing its sensitive payload."""


class JsonHttpTransport(Protocol):
    def get_json(
        self,
        url: str,
        parameters: Mapping[str, str],
        *,
        timeout: float,
    ) -> Mapping[str, Any]: ...


class UrllibJsonHttpTransport:
    """Small standard-library transport; exception text is never propagated."""

    def get_json(
        self,
        url: str,
        parameters: Mapping[str, str],
        *,
        timeout: float,
    ) -> Mapping[str, Any]:
        request = Request(
            f"{url}?{urlencode(parameters)}",
            headers={"Accept": "application/json"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=timeout) as response:  # noqa: S310
                raw = response.read()
            payload = json.loads(raw)
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError):
            # HTTPError/URLError can embed the full query URL, including app_secret.
            raise ProviderExchangeError("TikTok Shop token request failed") from None
        if not isinstance(payload, Mapping):
            raise ProviderExchangeError("TikTok Shop returned an invalid token response")
        return payload


class TikTokShopApiAdapter:
    """Official TikTok Shop token and refresh endpoints behind a neutral port."""

    def __init__(
        self,
        *,
        app_key: str,
        app_secret: SecretStr,
        transport: JsonHttpTransport | None = None,
        timeout: float = 10.0,
    ) -> None:
        if not app_key.strip() or not app_secret.get_secret_value().strip():
            raise ValueError("TikTok Shop application credentials must not be blank")
        if timeout <= 0:
            raise ValueError("provider timeout must be positive")
        self._app_key = app_key
        self._app_secret = app_secret
        self._transport = transport or UrllibJsonHttpTransport()
        self._timeout = timeout

    def exchange_authorization_code(self, authorization_code: str) -> OAuthTokenSet:
        if not authorization_code:
            raise ProviderExchangeError("authorization code is missing")
        return self._request_tokens(
            TOKEN_ENDPOINT,
            auth_code=authorization_code,
            grant_type="authorized_code",
        )

    def refresh_access_token(self, refresh_token: SecretStr) -> OAuthTokenSet:
        value = refresh_token.get_secret_value()
        if not value:
            raise ProviderExchangeError("refresh token is missing")
        return self._request_tokens(
            REFRESH_ENDPOINT,
            refresh_token=value,
            grant_type="refresh_token",
        )

    def _request_tokens(self, endpoint: str, **flow_parameters: str) -> OAuthTokenSet:
        parameters = {
            "app_key": self._app_key,
            "app_secret": self._app_secret.get_secret_value(),
            **flow_parameters,
        }
        payload = self._transport.get_json(endpoint, parameters, timeout=self._timeout)
        return _parse_token_response(payload)


def _parse_token_response(payload: Mapping[str, Any]) -> OAuthTokenSet:
    if payload.get("code") != 0:
        raise ProviderExchangeError("TikTok Shop rejected the token request")
    data = payload.get("data")
    if not isinstance(data, Mapping):
        raise ProviderExchangeError("TikTok Shop returned an invalid token response")
    try:
        access_token = _required_string(data, "access_token")
        refresh_token = _required_string(data, "refresh_token")
        provider_subject = _required_string(data, "open_id")
        user_type = data["user_type"]
        if not isinstance(user_type, int) or isinstance(user_type, bool):
            raise TypeError
        access_expiry = _expiry(data, "access_token_expire_in")
        refresh_expiry = _expiry(data, "refresh_token_expire_in")
        scopes = _scopes(data.get("granted_scopes", ()))
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        raise ProviderExchangeError("TikTok Shop returned an invalid token response") from exc
    return OAuthTokenSet(
        access_token=SecretStr(access_token),
        refresh_token=SecretStr(refresh_token),
        access_token_expires_at=access_expiry,
        refresh_token_expires_at=refresh_expiry,
        provider_subject=provider_subject,
        user_type=user_type,
        granted_scopes=scopes,
    )


def _required_string(data: Mapping[str, Any], name: str) -> str:
    value = data[name]
    if not isinstance(value, str) or not value:
        raise TypeError
    return value


def _expiry(data: Mapping[str, Any], name: str) -> datetime:
    value = data[name]
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise TypeError
    return datetime.fromtimestamp(value, UTC)


def _scopes(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TypeError
    return tuple(value)
