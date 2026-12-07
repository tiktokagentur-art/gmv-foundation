"""T4 static portal skeleton under /portal, without touching /v1 or liveness."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import PORTAL_CSP, create_app

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
_KEPT = "123e4567-e89b-12d3-a456-426614174000"
EXTERNAL = re.compile(
    r"""(?:src|href)\s*=\s*["'](?:https?:)?//""",
    re.IGNORECASE,
)
FORBIDDEN = (
    "gmv_wk_",
    "gtag(",
    "googletagmanager",
    "analytics",
    "facebook.net",
    "doubleclick",
)
EMAIL = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)


def test_portal_serves_seller_view_first_with_empty_states() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/portal/", headers={"X-Request-ID": _KEPT})
    assert response.status_code == 200
    assert response.headers.get_list("x-request-id") == [_KEPT]
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "<script" not in body.lower()
    assert EXTERNAL.search(body) is None
    for word in FORBIDDEN:
        assert word not in body.lower()
    assert EMAIL.search(body) is None
    assert "Händler-Sicht" in body
    assert 'aria-current="page">Händler</a>' in body
    assert body.index("Händler") < body.index("Creator")
    assert "Keine Kampagnen vorhanden" in body
    assert "nicht beispielhaft gefüllt" in body
    assert "fiktiv" in body.lower()


def test_portal_serves_separate_creator_view() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/portal/creators/", headers={"X-Request-ID": _KEPT})
    assert response.status_code == 200
    body = response.text
    assert "Creator-Sicht" in body
    assert 'aria-current="page">Creator</a>' in body
    assert "Keine Interessen vorhanden" in body
    assert "<script" not in body.lower()
    assert EXTERNAL.search(body) is None


def test_portal_assets_are_local_and_api_is_unchanged() -> None:
    with TestClient(create_app()) as client:
        css = client.get("/portal/styles.css")
        health = client.get("/health")
        api = client.get("/v1/portal/creators", headers={"X-Request-ID": _KEPT})
    assert css.status_code == 200
    assert "text/css" in css.headers["content-type"]
    assert "//" not in css.text.replace("://", "")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert api.status_code == 401
    assert api.json()["error"]["code"] == "unauthorized"


def test_web_tree_has_no_external_or_secret_files() -> None:
    assert (WEB / "index.html").is_file()
    assert (WEB / "creators" / "index.html").is_file()
    assert (WEB / "styles.css").is_file()
    for path in WEB.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        assert "<script" not in text.lower()
        assert EXTERNAL.search(text) is None
        lower = text.lower()
        for word in ("gmv_wk_", "password", "secret", "api_key"):
            assert word not in lower


def test_portal_responses_set_isolation_headers() -> None:
    with TestClient(create_app()) as client:
        pages = [
            client.get("/portal/", headers={"X-Request-ID": _KEPT}),
            client.get("/portal/creators/", headers={"X-Request-ID": _KEPT}),
            client.get("/portal/styles.css", headers={"X-Request-ID": _KEPT}),
        ]
        health = client.get("/health")
        api = client.get("/v1/portal/creators", headers={"X-Request-ID": _KEPT})
    for response in pages:
        assert response.status_code == 200
        assert response.headers["content-security-policy"] == PORTAL_CSP
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
    assert "content-security-policy" not in health.headers
    assert "x-frame-options" not in health.headers
    assert "content-security-policy" not in api.headers
    assert "x-frame-options" not in api.headers
