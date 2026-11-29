"""Fictional directory data for the local portal acceptance tests."""

import uuid

from sqlalchemy import insert
from sqlalchemy.engine import Engine

from app.db import portal_creators, portal_sellers


def seed_testidentities(engine: Engine) -> dict[str, dict]:
    shared = {
        "region": "Fiktive Testregion Nord",
        "data_source": "Fiktiver lokaler Testbestand",
        "legal_basis": "platzhalter-bis-datenschutzpruefung",
        "status": "fiktiv",
    }
    seller = {
        **shared,
        "id": uuid.uuid4(),
        "role": "seller",
        "label": "Nordlicht Haushalt (fiktiv)",
    }
    creator = {**shared, "id": uuid.uuid4(), "role": "creator", "label": "Creator Pilot (fiktiv)"}
    with engine.begin() as connection:
        connection.execute(insert(portal_sellers), seller)
        connection.execute(insert(portal_creators), creator)
    return {"sellers": seller, "creators": creator}
