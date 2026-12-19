"""Remove OAuth credentials from access-log query strings."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from typing import Any

_OAUTH_QUERY_VALUE = re.compile(
    r"(?i)([?&](?:code|state|auth_code|access_token|refresh_token|app_secret)=)[^&\s\"]*"
)
_FILTER_MARKER = "_gmv_oauth_query_filter"


class OAuthQueryLogFilter(logging.Filter):
    """Redact sensitive OAuth query values before a record is formatted."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_oauth_query(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(_redact_argument(value) for value in record.args)
        elif isinstance(record.args, Mapping):
            record.args = {key: _redact_argument(value) for key, value in record.args.items()}
        return True


def install_oauth_query_log_filter() -> None:
    """Install once on loggers known to emit complete request URLs."""
    root = logging.getLogger()
    for handler in root.handlers:
        if any(getattr(item, _FILTER_MARKER, False) for item in handler.filters):
            continue
        item = OAuthQueryLogFilter()
        setattr(item, _FILTER_MARKER, True)
        handler.addFilter(item)
    for name in ("uvicorn.access", "httpx", "httpx2"):
        logger = logging.getLogger(name)
        if any(getattr(item, _FILTER_MARKER, False) for item in logger.filters):
            continue
        item = OAuthQueryLogFilter()
        setattr(item, _FILTER_MARKER, True)
        logger.addFilter(item)


def redact_oauth_query(value: str) -> str:
    return _OAUTH_QUERY_VALUE.sub(r"\1[REDACTED]", value)


def _redact_argument(value: Any) -> Any:
    if isinstance(value, str):
        return redact_oauth_query(value)
    rendered = str(value)
    redacted = redact_oauth_query(rendered)
    if redacted != rendered:
        return redacted
    return value
