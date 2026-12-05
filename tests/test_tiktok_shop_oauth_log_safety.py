"""OAuth credentials never survive into URL-bearing log records."""

from __future__ import annotations

import logging

from app.tiktok_shop_oauth.log_safety import OAuthQueryLogFilter, redact_oauth_query


def test_redacts_sensitive_oauth_query_values() -> None:
    url = (
        "https://api.example.invalid/callback?state=fictional-state"
        "&code=fictional-code&safe=value"
    )

    rendered = redact_oauth_query(url)

    assert "fictional-state" not in rendered
    assert "fictional-code" not in rendered
    assert "safe=value" in rendered


def test_log_filter_redacts_message_arguments() -> None:
    record = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='GET %s HTTP/1.1',
        args=("/callback?state=fictional-state&code=fictional-code",),
        exc_info=None,
    )

    OAuthQueryLogFilter().filter(record)
    rendered = record.getMessage()

    assert "fictional-state" not in rendered
    assert "fictional-code" not in rendered
    assert "[REDACTED]" in rendered
