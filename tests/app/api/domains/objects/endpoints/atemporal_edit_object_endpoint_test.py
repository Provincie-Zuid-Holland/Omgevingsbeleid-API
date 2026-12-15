import uuid

import httpx2
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.tables.objects import ObjectsTable
from tests.conftest import Context
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


async def _get_object(session: AsyncSession, object_type: str, object_id: int) -> ObjectsTable:
    object_result = await session.scalar(
        select(ObjectsTable)
        .options(selectinload(ObjectsTable.object_statics))
        .filter(ObjectsTable.code == f"{object_type}-{object_id}")
    )
    assert object_result
    return object_result


async def test_edits_atemporal_object(beheerder: httpx2.AsyncClient, ctx: Context):
    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))
    ambtenaar_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "ambtenaar"))
    response = await beheerder.post(
        "/verplicht-programma/1",
        json={
            "title": "Edit verplicht programma - title",
            "description": "Edit verplicht programma - description",
            "object_statics": {
                "owner_1_id": str(beheerder_uuid),
                "owner_2_id": str(ambtenaar_uuid),
            },
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["message"] == "OK"

    verplicht_programma = await _get_object(ctx.session, "verplicht_programma", 1)
    assert verplicht_programma.title == "Edit verplicht programma - title"
    assert verplicht_programma.description == "Edit verplicht programma - description"
    assert verplicht_programma.modified_by_id == beheerder_uuid
    assert verplicht_programma.object_statics.cached_title == "Edit verplicht programma - title"


async def test_edits_atemporal_object_object_not_existing(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await beheerder.post("/verplicht-programma/9999", json={})

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Object not found"


async def test_edits_atemporal_object_no_updates(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await beheerder.post("/verplicht-programma/1", json={})

    assert response.status_code == 400, response.text
    assert response.json()["detail"] == "Nothing to update"
