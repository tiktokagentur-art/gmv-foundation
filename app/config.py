"""Process configuration.

Values come from the environment only. This module does not read dotenv files.
``DATABASE_URL`` is kept as a pydantic ``SecretStr``. ``str`` and ``repr`` do not
reveal it. Call ``get_secret_value()`` only when opening a connection.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import urlsplit

from pydantic import SecretStr

DATABASE_URL_ENV = "DATABASE_URL"
TIKTOK_SHOP_APP_KEY_ENV = "TIKTOK_SHOP_APP_KEY"
TIKTOK_SHOP_APP_SECRET_ENV = "TIKTOK_SHOP_APP_SECRET"
TIKTOK_SHOP_REDIRECT_URI_ENV = "TIKTOK_SHOP_REDIRECT_URI"
TIKTOK_SHOP_REDIRECT_URI_DEFAULT = "https://api.gmvgang.de/auth/tiktok-shop/callback"


class ConfigurationError(RuntimeError):
    """A required process setting is missing or unsafe."""


@dataclass(frozen=True)
class TikTokShopOAuthSettings:
    """OAuth settings; rendering the object never exposes the client secret."""

    app_key: str
    app_secret: SecretStr
    redirect_uri: str

    def __repr__(self) -> str:
        return (
            "TikTokShopOAuthSettings("
            f"app_key={self.app_key!r}, app_secret={self.app_secret!r}, "
            f"redirect_uri={self.redirect_uri!r})"
        )


class Settings:
    """Process settings. The database URL stays masked in ``str`` and ``repr``."""

    def __init__(self, database_url: SecretStr | None) -> None:
        self.database_url = database_url

    def __repr__(self) -> str:
        return f"Settings(database_url={self.database_url!r})"

    def __str__(self) -> str:
        return repr(self)


def get_settings() -> Settings:
    """Read settings from the process environment. No cache and no dotenv file."""
    raw = os.environ.get(DATABASE_URL_ENV)
    if raw is None:
        return Settings(None)
    value = raw.strip()
    if not value:
        return Settings(None)
    return Settings(SecretStr(value))


def database_url() -> SecretStr | None:
    """Return the configured URL, still wrapped, or ``None`` when unset."""
    return get_settings().database_url


def tiktok_shop_oauth_settings() -> TikTokShopOAuthSettings:
    """Read required TikTok Shop OAuth settings without a dotenv fallback.

    The callback is fail-closed when either application credential is absent.
    Only an HTTPS redirect without userinfo, query, or fragment is accepted.
    """
    app_key = _required_environment_value(TIKTOK_SHOP_APP_KEY_ENV)
    app_secret = SecretStr(_required_environment_value(TIKTOK_SHOP_APP_SECRET_ENV))
    redirect_uri = os.environ.get(
        TIKTOK_SHOP_REDIRECT_URI_ENV,
        TIKTOK_SHOP_REDIRECT_URI_DEFAULT,
    ).strip()
    parsed = urlsplit(redirect_uri)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ConfigurationError(
            f"{TIKTOK_SHOP_REDIRECT_URI_ENV} must be an HTTPS URL without "
            "userinfo, query, or fragment"
        )
    return TikTokShopOAuthSettings(
        app_key=app_key,
        app_secret=app_secret,
        redirect_uri=redirect_uri,
    )


def _required_environment_value(name: str) -> str:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        raise ConfigurationError(f"required environment variable {name} is not configured")
    return raw.strip()
