"""TikTok Shop OAuth settings are explicit and secret-safe."""

from __future__ import annotations

import pytest
from pydantic import SecretStr

import app.config as config


def test_oauth_settings_require_secret_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("TIKTOK_SHOP_APP_KEY", "fictional-app-key")
    monkeypatch.delenv("TIKTOK_SHOP_APP_SECRET", raising=False)

    with pytest.raises(config.ConfigurationError, match="TIKTOK_SHOP_APP_SECRET"):
        config.tiktok_shop_oauth_settings()


def test_oauth_settings_use_https_callback_default_and_hide_secret(monkeypatch) -> None:
    secret = "fictional-client-secret-for-tests-only"
    monkeypatch.setenv("TIKTOK_SHOP_APP_KEY", "fictional-app-key")
    monkeypatch.setenv("TIKTOK_SHOP_APP_SECRET", secret)
    monkeypatch.delenv("TIKTOK_SHOP_REDIRECT_URI", raising=False)

    settings = config.tiktok_shop_oauth_settings()

    assert settings.redirect_uri == config.TIKTOK_SHOP_REDIRECT_URI_DEFAULT
    assert isinstance(settings.app_secret, SecretStr)
    assert settings.app_secret.get_secret_value() == secret
    assert secret not in repr(settings)

@pytest.mark.parametrize(
    "redirect_uri",
    (
        "http://api.example.invalid/callback",
        "https://user:password@api.example.invalid/callback",
        "https://api.example.invalid/callback?token=value",
        "https://api.example.invalid/callback#fragment",
    ),
)
def test_oauth_settings_reject_unsafe_redirect_uri(monkeypatch, redirect_uri: str) -> None:
    monkeypatch.setenv("TIKTOK_SHOP_APP_KEY", "fictional-app-key")
    monkeypatch.setenv("TIKTOK_SHOP_APP_SECRET", "fictional-secret")
    monkeypatch.setenv("TIKTOK_SHOP_REDIRECT_URI", redirect_uri)

    with pytest.raises(config.ConfigurationError, match="must be an HTTPS URL"):
        config.tiktok_shop_oauth_settings()


def test_oauth_settings_repr_is_secret_safe() -> None:
    secret = "fictional-client-secret-for-tests-only"
    settings = config.TikTokShopOAuthSettings(
        app_key="fictional-app-key",
        app_secret=SecretStr(secret),
        redirect_uri="https://api.example.invalid/callback",
    )

    assert secret not in str(settings)
    assert secret not in repr(settings)
