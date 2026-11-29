"""Guard the T5 staging proof document against secrets and missing sections."""

from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs/portal/staging-nachweis.md"

FORBIDDEN = (
    "gmv_wk_",
    "postgresql://",
    "postgresql+psycopg://",
    "DATABASE_URL=",
    "-----BEGIN",
    "/workspace/",
    "/home/box/",
    "PGPASSWORD",
)

REQUIRED = (
    "6a27bc9e4b40cc1ef7ca39a64b47dbc8f42adc27",
    "401",
    "403",
    "kampagne",
    "interesse",
    "musteranfrage",
    "entscheidung",
    "videolink",
    "feedback",
    "keine Dauerlast",
    "Production-Deploy",
    "Europe/Berlin",
)


def test_staging_nachweis_exists_and_stays_clean() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert text.startswith("# Portal T5 · Staging-Nachweis Kernablauf\n")
    lowered = text.lower()
    for needle in FORBIDDEN:
        assert needle.lower() not in lowered, f"forbidden marker present: {needle}"
    for snippet in REQUIRED:
        assert snippet in text, f"missing required snippet: {snippet}"
    assert "nicht ausgeführt" in text
