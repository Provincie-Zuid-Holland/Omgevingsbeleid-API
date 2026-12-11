import uuid

import httpx2
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tables.publications import PublicationEnvironmentStateTable, PublicationEnvironmentTable


def _payload(**overrides) -> dict:
    payload = {
        "title": "Nieuwe omgeving",
        "code": "NEW",
        "description": "Nieuwe omgeving voor tests",
        "province_id": "pv28",
        "authority_id": "00000000000000000000",
        "submitter_id": "00000000000000000000",
        "frbr_country": "nl",
        "frbr_language": "nld",
        "has_state": False,
        "can_validate": True,
        "can_publicate": True,
    }
    payload.update(overrides)
    return payload


async def test_creates_an_environment_and_it_is_persisted_in_db(beheerder: httpx2.AsyncClient, session: AsyncSession):
    payload: dict = _payload()
    response = await beheerder.post("/publication-environments", json=payload)

    assert response.status_code == 200, response.text
    row: PublicationEnvironmentTable | None = await session.get(
        PublicationEnvironmentTable, uuid.UUID(response.json()["id"])
    )
    assert row is not None
    for key, value in payload.items():
        assert getattr(row, key) == value, key
    assert row.is_active is True
    assert row.is_locked is False
    assert row.active_state_id is None


async def test_creates_an_environment_with_state_gets_an_active_initial_state(
    beheerder: httpx2.AsyncClient, session: AsyncSession
):
    response = await beheerder.post("/publication-environments", json=_payload(has_state=True))

    assert response.status_code == 200, response.text
    row: PublicationEnvironmentTable | None = await session.get(
        PublicationEnvironmentTable, uuid.UUID(response.json()["id"])
    )
    assert row is not None
    assert row.active_state_id is not None
    state: PublicationEnvironmentStateTable | None = await session.get(
        PublicationEnvironmentStateTable, row.active_state_id
    )
    assert state is not None
    assert state.environment_id == row.id
    assert state.is_activated is True
    assert state.adjust_on_id is None


@pytest.mark.parametrize(
    "overrides",
    [
        {"code": "X" * 33},
        {"code": ""},
        {"code": None},
        {"title": "ab"},
    ],
)
async def test_create_environment_rejects_invalid_input(beheerder: httpx2.AsyncClient, overrides: dict):
    response = await beheerder.post("/publication-environments", json=_payload(**overrides))

    assert response.status_code == 422, response.text


async def test_create_environment_requires_code(beheerder: httpx2.AsyncClient):
    payload: dict = _payload()
    del payload["code"]
    response = await beheerder.post("/publication-environments", json=payload)

    assert response.status_code == 422, response.text
